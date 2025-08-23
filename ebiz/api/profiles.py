from typing import Literal, Optional

from allauth.headless.contrib.ninja.security import x_session_token_auth
from django.contrib.auth.models import AnonymousUser
from django.db.models import Q, QuerySet
from ninja import Field, FilterSchema, ModelSchema, Router, Schema
from ninja.pagination import paginate
from ninja.params import Query
from ninja.security import django_auth
from ninja_extra.ordering import ordering, Ordering
from pydantic import UUID4
from pydantic_extra_types.phone_numbers import PhoneNumber

from ebiz.models import Profile
from users.models import User


router = Router(tags=["Profiles"])

# TODO: move `await request.user` calls to middleware or base class somewhere


class ProfileSchema(ModelSchema):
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


def get_queryset(user: User | AnonymousUser) -> QuerySet[Profile]:
    q = Q(public=True)

    if user.is_authenticated:
        q |= Q(user=user)

    return Profile.objects.filter(q)


async def get_object(request, **kwargs):
    profiles = get_queryset(await request.auser())

    try:
        return await profiles.aget(**kwargs)
    except Profile.DoesNotExist:
        return 404, Profile404Schema(error="Profile not found")


@router.get("/{slug}/", response={200: ProfileSchema, 404: Profile404Schema})
async def get_profile(request, slug: str):
    return await get_object(request, slug=slug)


@router.get("/", response=list[ProfileSchema])
@paginate
@ordering(Ordering, ordering_fields=["created_at", "updated_at", "name"])
async def list_profiles(request, filters: ProfileFilterSchema = Query(...), **kwargs):
    profiles = get_queryset(await request.auser())
    profiles = filters.filter(profiles)
    return profiles


@router.post("/", response={201: ProfileSchema}, auth=[django_auth, x_session_token_auth])
async def create_profile(request, profile: CreateProfileSchema):
    user = await request.auser()
    return await Profile.objects.acreate(user=user, **profile.dict())


# TODO: add patch / delete endpoint
