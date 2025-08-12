from typing import Literal, Optional
from django.db.models import Prefetch
from ninja import FilterSchema, ModelSchema, Router, Schema

from ninja.pagination import paginate
from ninja.params import Query
from ninja_extra.ordering import ordering, Ordering
from pydantic_extra_types.phone_numbers import PhoneNumber

from ebiz.models import Profile, ProfileLink


router = Router(tags=["Profiles"])


class ProfileLinkSchema(ModelSchema):
    class Meta:
        model = ProfileLink
        fields = ["name", "url"]


class ProfileSchema(ModelSchema):
    links: list[ProfileLinkSchema] = []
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


class Profile404Schema(Schema):
    error: Literal["Profile not found"]


class ProfileFilterSchema(FilterSchema):
    state_fips: Optional[str] = None
    county_fips: Optional[str] = None
    full_fips: Optional[str] = None
    state_abbrev: Optional[str] = None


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


@router.get("/{slug}", response={200: ProfileSchema, 404: Profile404Schema})
async def get_profile(request, slug: str):
    links_prefetch = Prefetch("links", ProfileLink.objects.order_by("order"))
    profiles = Profile.objects.filter(public=True).prefetch_related(links_prefetch)

    try:
        return await profiles.aget(slug=slug)
    except Profile.DoesNotExist:
        return 404, Profile404Schema(error="Profile not found")
