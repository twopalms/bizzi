from typing import Literal, Optional
from django.db.models import Prefetch

# TODO: use this for creating content on website
# from allauth.headless.contrib.ninja.security import x_session_token_auth
from allauth.headless.contrib.ninja.security import x_session_token_auth
from ninja import Field, FilterSchema, ModelSchema, Router, Schema
from ninja.pagination import paginate
from ninja.params import Query
from ninja_extra.ordering import ordering, Ordering
from pydantic import UUID4
from pydantic_extra_types.phone_numbers import PhoneNumber

from ebiz.models import Profile, ProfileLink


router = Router(tags=["Profiles"])


class ProfileLinkSchema(ModelSchema):
    class Meta:
        model = ProfileLink
        fields = ["name", "url"]


class ProfileSchema(ModelSchema):
    # links: list[ProfileLinkSchema] = []
    phone_fmt: str
    phone_raw: PhoneNumber

    class Meta:
        model = Profile
        fields = [
            "created_at",
            "updated_at",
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
            "job_title",
            "email",
            "phone",
            "picture",
            "location",
            "website",
            "picture",
            "bio",
        ]


class Profile404Schema(Schema):
    error: Literal["Profile not found"]


class ProfileFilterSchema(FilterSchema):
    user__uuid: Optional[UUID4] = Field(None, alias="user_id")


@router.get("/", response=list[ProfileSchema])
@paginate
@ordering(
    Ordering,
    ordering_fields=["created_at", "updated_at", "name"],
)
async def list_profiles(request, filters: ProfileFilterSchema = Query(...), **kwargs):
    links_prefetch = Prefetch("links", ProfileLink.objects.order_by("order"))
    profiles = Profile.objects.filter(public=True).prefetch_related(links_prefetch)
    profiles = filters.filter(profiles)
    return profiles


@router.get("/{slug}/", response={200: ProfileSchema, 404: Profile404Schema})
async def get_profile(request, slug: str):
    links_prefetch = Prefetch("links", ProfileLink.objects.order_by("order"))
    profiles = Profile.objects.filter(public=True).prefetch_related(links_prefetch)

    try:
        return await profiles.aget(slug=slug)
    except Profile.DoesNotExist:
        return 404, Profile404Schema(error="Profile not found")


# TODO: enforce AUTH on this endpoint! probably also on the profile list endpoint, but tbd
@router.post("/", response=ProfileSchema, auth=x_session_token_auth)
async def create_profile(request, profile: CreateProfileSchema):
    user = await request.auser()

    profile = await Profile.objects.acreate(
        user=user,
        public=False,
        company=profile.company,
        name=profile.name,
        job_title=profile.job_title,
        email=profile.email,
        phone=profile.phone,
        website=profile.website,
        picture=profile.picture,
        bio=profile.bio,
        location=profile.location,
    )

    # links_prefetch = Prefetch("links", ProfileLink.objects.order_by("order"))
    # profiles = Profile.objects.filter(public=True).prefetch_related(links_prefetch)

    return profile
