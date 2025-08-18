from typing import Any, Literal, Optional, Self
from django.db.models import Q, Prefetch

# TODO: use this for creating content on website
# from allauth.headless.contrib.ninja.security import x_session_token_auth
from allauth.headless.contrib.ninja.security import x_session_token_auth
from django.utils.functional import SimpleLazyObject
from ninja import Field, FilterSchema, ModelSchema, Router, Schema
from ninja.pagination import paginate
from ninja.params import Query
from ninja.security import django_auth
from ninja_extra.ordering import ordering, Ordering
from pydantic import UUID4
from pydantic_extra_types.phone_numbers import PhoneNumber

from ebiz.models import Profile, ProfileLink


# TODO: move request.user to async if we can test it.

router = Router(tags=["Profiles"])


class ProfileLinkSchema(ModelSchema):
    class Meta:
        model = ProfileLink
        fields = ["name", "url"]


class NewProfileSchema(ModelSchema):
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


class ProfileSchema(NewProfileSchema):
    links: list[ProfileLinkSchema] = []


class CreateProfileSchema(ModelSchema):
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
    error: Literal["Profile not found"]


class ProfileFilterSchema(FilterSchema):
    user__uuid: Optional[UUID4] = Field(None, alias="user_id")


def get_queryset(user: SimpleLazyObject):
    links_prefetch = Prefetch("links", ProfileLink.objects.order_by("order"))

    if user.is_authenticated:
        q = Q(public=True) | Q(user=user)
    else:
        q = Q(public=True)

    return Profile.objects.filter(q).prefetch_related(links_prefetch)


@router.get("/{slug}/", response={200: ProfileSchema, 404: Profile404Schema})
async def get_profile(request, slug: str):
    profiles = get_queryset(request.user)

    try:
        return await profiles.aget(slug=slug)
    except Profile.DoesNotExist:
        return 404, Profile404Schema(error="Profile not found")


@router.get("/", response=list[ProfileSchema])
@paginate
@ordering(
    Ordering,
    ordering_fields=["created_at", "updated_at", "name"],
)
async def list_profiles(request, filters: ProfileFilterSchema = Query(...), **kwargs):
    profiles = get_queryset(request.user)
    profiles = filters.filter(profiles)
    return profiles


@router.post("/", response={201: NewProfileSchema}, auth=[django_auth, x_session_token_auth])
async def create_profile(request, profile: CreateProfileSchema):
    user = request.user
    return await Profile.objects.acreate(user=user, **profile.dict())
