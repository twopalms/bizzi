from django.contrib.auth.models import AnonymousUser
from django.db.models import Q, QuerySet
from ninja import ModelSchema, Path, Router
from ninja.pagination import paginate

from ebiz.models import ProfileLink

# from ebiz.api.profiles import router
from users.models import User


router = Router(tags=["Profile Links"])


class ProfileLinkSchema(ModelSchema):
    class Meta:
        model = ProfileLink
        fields = ["name", "url", "order"]


def get_queryset(user: User | AnonymousUser, slug: str) -> QuerySet[ProfileLink]:
    q = Q(profile__public=True)

    if user.is_authenticated:
        q |= Q(profile__user=user)

    return ProfileLink.objects.filter(q, profile__slug=slug)


@router.get("/", response=list[ProfileLinkSchema])
@paginate()
async def get_profile_links(request, slug: str = Path(...)):
    return get_queryset(await request.auser(), slug=slug)
