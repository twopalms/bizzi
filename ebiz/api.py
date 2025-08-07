from typing import Literal, Optional
from ninja import FilterSchema, ModelSchema, Router, Schema
from ninja.pagination import paginate
from ninja.params import Query
from ninja_extra.ordering import ordering, Ordering
from pydantic_extra_types.phone_numbers import PhoneNumber

from ebiz.models import Profile


profiles_router = Router(tags=["Profiles"])


class PublicProfileSchema(ModelSchema):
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
        ]


class Profile404Schema(Schema):
    error: Literal["Profile not found"]


class ProfileFilterSchema(FilterSchema):
    state_fips: Optional[str] = None
    county_fips: Optional[str] = None
    full_fips: Optional[str] = None
    state_abbrev: Optional[str] = None


# @router.get("/", response=list[PublicProfileSchema])
# @paginate
# @ordering(
#     Ordering,
#     ordering_fields=[
#         "created_at",
#         "updated_at",
#         "name",
#     ],
# )
# async def list_profiles(request, filters: ProfileFilterSchema = Query(...), **kwargs):
#     profiles = Profile.objects.filter(public=True)
#     profiles = filters.filter(profiles)
#     return profiles


@profiles_router.get("/{slug}", response=PublicProfileSchema)
async def get_profile(request, slug: str):
    profiles = Profile.objects.filter(public=True)

    try:
        profile = await profiles.aget(slug=slug)
        return profile
    except Profile.DoesNotExist:
        return 404, Profile404Schema(error="Profile not found")
