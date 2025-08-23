from typing import Literal, Optional, Union

from allauth.headless.contrib.ninja.security import x_session_token_auth
from django.db.models import Q, QuerySet
from ninja import Field, FilterSchema, ModelSchema, Router, Schema
from ninja.errors import HttpError
from ninja.pagination import paginate
from ninja.params import Query
from ninja.security import django_auth
from ninja_extra.ordering import ordering, Ordering
from pydantic import UUID4
from pydantic_extra_types.phone_numbers import PhoneNumber

from ebiz.models import Profile


router = Router(tags=["Profiles"])

# TODO: move `await request.user` calls to middleware or base class somewhere

AUTH = [django_auth, x_session_token_auth]


class ProfileReadSchema(ModelSchema):
    phone_fmt: str
    phone_raw: PhoneNumber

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
            "slug",
        ]


class ProfileWriteSchema(ModelSchema):
    slug: Optional[str] = None

    class Meta:
        model = Profile
        fields = [
            "company",
            "name",
            "public",
            "job_title",
            "email",
            "phone",
            "location",
            "website",
            "picture",
            "bio",
        ]


class Profile404Schema(Schema):
    detail: Literal["Profile not found"]


class SlugExists400Schema(Schema):
    detail: Literal["Slug is already in use"]


class ProfileFilterSchema(FilterSchema):
    user__uuid: Optional[UUID4] = Field(None, alias="user_id")


async def get_queryset(request) -> QuerySet[Profile]:
    user = await request.auser()

    q = Q()

    if request.method.lower() == "get":
        q &= Q(public=True)

    if user.is_authenticated:
        q |= Q(user=user)

    return Profile.objects.filter(q)


async def get_object(request, **kwargs):
    profiles = await get_queryset(request)

    try:
        return await profiles.aget(**kwargs)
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
    return 201, await Profile.objects.acreate(user=user, **data.dict())


@router.delete("/{slug}/", response={204: None}, auth=AUTH)
async def delete_profile(request, slug: str):
    profile = await get_object(request, slug=slug)
    await profile.adelete()


@router.patch("/{slug}/", response={200: ProfileReadSchema, 400: SlugExists400Schema}, auth=AUTH)
async def patch_profile(request, slug: str, data: ProfileWriteSchema):
    await check_slug(data.slug)
    profile = await get_object(request, slug=slug)

    for field, value in data.dict(exclude_unset=True).items():
        setattr(profile, field, value)

    await profile.asave()
    return profile
