from typing import Literal

from allauth.headless.contrib.ninja.security import x_session_token_auth
from django.conf import settings
from django.db.models import Q, QuerySet
from ninja import ModelSchema, Path as _Path, Router, Schema
from ninja.errors import HttpError
from ninja.pagination import paginate
from ninja.security import django_auth
from pydantic import UUID4

from ebiz.api import profiles
from ebiz.models import ProfileLink


Path = _Path(...)  # pyright: ignore

router = Router(tags=["Profile Links"])

AUTH = [django_auth, x_session_token_auth]


class ProfileLinkReadSchema(ModelSchema):
    class Meta:
        model = ProfileLink
        fields = ["uuid", "name", "url", "order"]


class ProfileLinkWriteSchema(ModelSchema):
    class Meta:
        model = ProfileLink
        fields = ["name", "url", "order"]


class ProfileLinkPatchSchema(ModelSchema):
    class Meta:
        model = ProfileLink
        fields = ["name", "url", "order"]
        fields_optional = fields


class ProfileLinkNotFound404Schema(Schema):
    detail: Literal["Profile link not found"]


class ProfileNotFound404Schema(Schema):
    detail: Literal["Profile not found"]


class ProfileMaxLinksError403Schema(Schema):
    detail: Literal[f"Max links allowed: {settings.BIZZI_FREE_MAX_PROFILE_LINKS}"]


async def get_queryset(request, slug: str) -> QuerySet[ProfileLink]:
    user = await request.auser()

    q = Q()

    if request.method.lower() == "get":
        q &= Q(profile__public=True)

    if user.is_authenticated:
        q |= Q(profile__user=user)

    if q:
        return ProfileLink.objects.filter(q, profile__slug=slug)

    return ProfileLink.objects.none()


async def get_object(request, slug: str, link_uuid: UUID4):
    queryset = await get_queryset(request, slug)

    try:
        return await queryset.aget(uuid=link_uuid)
    except ProfileLink.DoesNotExist:
        raise HttpError(404, "Profile link not found")


@router.get("/", response=list[ProfileLinkReadSchema])
@paginate()
async def get_profile_links(request, slug: str = Path):
    return await get_queryset(request, slug=slug)


@router.post(
    "/",
    response={
        201: ProfileLinkReadSchema,
        403: ProfileMaxLinksError403Schema,
        404: ProfileNotFound404Schema,
    },
    auth=AUTH,
)
async def create_profile_link(request, data: ProfileLinkWriteSchema, slug: str = Path):
    profile = await profiles.get_object(request, slug=slug)

    num_links = await ProfileLink.objects.filter(profile=profile).acount()
    if num_links >= settings.BIZZI_FREE_MAX_PROFILE_LINKS:
        raise HttpError(403, f"Max links allowed: {settings.BIZZI_FREE_MAX_PROFILE_LINKS}")

    return 201, await ProfileLink.objects.acreate(profile=profile, **data.dict())


@router.delete("/{link_uuid}/", response={204: None, 404: ProfileLinkNotFound404Schema}, auth=AUTH)
async def delete_profile_link(request, slug: str = Path, link_uuid: UUID4 = Path):
    profile_link = await get_object(request, slug, link_uuid)
    await profile_link.adelete()
    return 204, None


@router.patch(
    "/{link_uuid}/",
    response={200: ProfileLinkReadSchema, 404: ProfileLinkNotFound404Schema},
    auth=AUTH,
)
async def patch_profile_link(
    request, data: ProfileLinkPatchSchema, slug: str = Path, link_uuid: UUID4 = Path
):
    profile_link = await get_object(request, slug, link_uuid)

    for field, value in data.dict(exclude_unset=True).items():
        setattr(profile_link, field, value)

    await profile_link.asave()
    return profile_link
