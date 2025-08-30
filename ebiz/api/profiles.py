from typing import Literal, Optional

from allauth.headless.contrib.ninja.security import x_session_token_auth
from asgiref.sync import sync_to_async
from django.conf import settings
from django.db.models import Q, QuerySet
from ninja import Field, File, FilterSchema, ModelSchema, Router, Schema, UploadedFile
from ninja.errors import HttpError
from ninja.pagination import paginate
from ninja.params import Query
from ninja_extra.ordering import ordering, Ordering
from pydantic import AnyUrl, UUID4, field_validator
from pydantic_extra_types.phone_numbers import PhoneNumber

from bizzi.auth import AsyncSessionAuth
from bizzi.files import convert_to_webp, get_file_size, get_mimetype
from ebiz.models import Profile


# TODO: move `await request.user` calls to middleware or base class somewhere

router = Router(tags=["Profiles"])

AUTH = [AsyncSessionAuth(), x_session_token_auth]


# TODO: consider adding back links here as nested items
class ProfileReadSchema(ModelSchema):
    phone_fmt: str | None
    phone_raw: PhoneNumber | None

    class Meta:
        model = Profile
        fields = [
            "created_at",
            "updated_at",
            "public",
            "company",
            "name",
            "job_title",
            "email",
            "picture",
            "location",
            "bio",
            "website",
            "slug",
        ]


class ProfileWriteSchema(ModelSchema):
    slug: Optional[str] = None
    phone: str | None = None

    class Meta:
        model = Profile
        fields = [
            "company",
            "name",
            "public",
            "job_title",
            "email",
            "location",
            "website",
            "bio",
        ]

    @field_validator("phone")
    @classmethod
    def clean(cls, value: str) -> str:
        return "".join(x for x in value if x.isnumeric() or x == "+")


class PictureUploadResponse(Schema):
    url: AnyUrl | str


class Profile404Schema(Schema):
    detail: Literal["Profile not found"]


class SlugExists400Schema(Schema):
    detail: Literal["Slug is already in use"]


class FileTooLarge413Schema(Schema):
    detail: Literal["File too large. Maximum size is 10MB."]


class InvalidFileType400Schema(Schema):
    detail: Literal["Invalid file type. Only image files are allowed."]


class TooManyProfiles403Schema(Schema):
    detail: Literal[f"Max profiles allowed: {settings.BIZZI_FREE_MAX_PROFILES}"]


class ProfileFilterSchema(FilterSchema):
    user__uuid: Optional[UUID4] = Field(None, alias="user_id")


async def get_queryset(request) -> QuerySet[Profile]:
    user = await request.auser()

    q = Q()

    if request.method.lower() == "get":
        q &= Q(public=True)

    if user.is_authenticated:
        q |= Q(user=user)

    if q:
        return Profile.objects.filter(q)

    return Profile.objects.none()


async def get_object(request, queryset: QuerySet[Profile] | None = None, **kwargs):
    if queryset is None:
        queryset = await get_queryset(request)

    try:
        return await queryset.aget(**kwargs)
    except Profile.DoesNotExist:
        raise HttpError(404, "Profile not found")


async def check_slug(slug: str | None):
    exists = False

    if slug is not None:
        exists = await Profile.objects.filter(slug=slug).aexists()

    if exists:
        raise HttpError(400, "Slug is already in use")


@router.get("/{slug}/", response={200: ProfileReadSchema, 404: Profile404Schema})
async def get_profile(request, slug: str):
    return await get_object(request, slug=slug)


@router.get("/", response=list[ProfileReadSchema])
@paginate
@ordering(Ordering, ordering_fields=["created_at", "updated_at", "name"])
async def list_profiles(request, filters: ProfileFilterSchema = Query(...), **kwargs):
    profiles = await get_queryset(request)
    profiles = filters.filter(profiles)
    return profiles


@router.post("/", response={201: ProfileReadSchema, 400: SlugExists400Schema}, auth=AUTH)
async def create_profile(request, data: ProfileWriteSchema):
    await check_slug(data.slug)
    user = await request.auser()

    num_profiles = await Profile.objects.filter(user=user).acount()
    if num_profiles >= settings.BIZZI_FREE_MAX_PROFILES:
        raise HttpError(403, f"Max profiles allowed: {settings.BIZZI_FREE_MAX_PROFILES}")

    return 201, await Profile.objects.acreate(user=user, **data.dict())


@router.delete("/{slug}/", response={204: None, 404: Profile404Schema}, auth=AUTH)
async def delete_profile(request, slug: str):
    profile = await get_object(request, slug=slug)
    await profile.adelete()
    return 204, None


@router.patch("/{slug}/", response={200: ProfileReadSchema, 400: SlugExists400Schema}, auth=AUTH)
async def patch_profile(request, slug: str, data: ProfileWriteSchema):
    await check_slug(data.slug)
    profile = await get_object(request, slug=slug)

    for field, value in data.dict(exclude_unset=True).items():
        setattr(profile, field, value)

    await profile.asave()
    return profile


@router.put(
    "/{slug}/picture/",
    response={
        201: PictureUploadResponse,
        400: InvalidFileType400Schema,
        413: FileTooLarge413Schema,
    },
    auth=AUTH,
)
async def upload_profile_picture(request, slug: str, file: File[UploadedFile]):
    max_size = 10 * 1024 * 1024  # 10MB in bytes
    try:
        file_size = get_file_size(file, request)
    except ValueError:
        file_size = max_size + 1

    if file_size > max_size:
        raise HttpError(413, "File too large. Maximum size is 10MB.")

    try:
        mimetype = get_mimetype(file)
    except Exception:
        mimetype = ""

    if not mimetype.startswith("image/"):
        raise HttpError(400, "Invalid file type. Only image files are allowed.")

    webp_file = convert_to_webp(file)

    profile = await get_object(request, slug=slug)
    profile.picture = webp_file
    await profile.asave()

    return 201, {"url": profile.picture}


@router.delete("/{slug}/picture/", response={204: None}, auth=AUTH)
async def delete_profile_picture(request, slug: str):
    profile = await get_object(request, slug=slug)
    await sync_to_async(profile.picture.delete)()
