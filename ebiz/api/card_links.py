from typing import Literal
from uuid import UUID

from allauth.headless.contrib.ninja.security import x_session_token_auth
from django.conf import settings
from django.db.models import Q, QuerySet
from ninja import ModelSchema, Path as _Path, Router, Schema
from ninja.errors import HttpError
from ninja.pagination import paginate
from ninja.security import django_auth
from pydantic import UUID4

from ebiz.api import cards
from ebiz.models import CardLink


Path = _Path(...)  # pyright: ignore

router = Router(tags=["Card Links"])

AUTH = [django_auth, x_session_token_auth]


class CardLinkReadSchema(ModelSchema):
    class Meta:
        model = CardLink
        fields = ["uuid", "name", "url", "order"]


class CardLinkWriteSchema(ModelSchema):
    class Meta:
        model = CardLink
        fields = ["name", "url", "order"]


class CardLinkPatchSchema(ModelSchema):
    class Meta:
        model = CardLink
        fields = ["name", "url", "order"]
        fields_optional = fields


class CardLinkNotFound404Schema(Schema):
    detail: Literal["Card link not found"]


class CardNotFound404Schema(Schema):
    detail: Literal["Card not found"]


class CardMaxLinksError403Schema(Schema):
    detail: Literal[f"Max links allowed: {settings.BIZZI_FREE_MAX_CARD_LINKS}"]


async def get_queryset(request, card_uuid: UUID) -> QuerySet[CardLink]:
    user = await request.auser()

    q = Q()

    if request.method.lower() == "get":
        q &= Q(card__public=True)

    if user.is_authenticated:
        q |= Q(card__user=user)

    if q:
        return CardLink.objects.filter(q, card__uuid=card_uuid)

    return CardLink.objects.none()


async def get_object(request, card_uuid: UUID, link_uuid: UUID4):
    queryset = await get_queryset(request, card_uuid)

    try:
        return await queryset.aget(uuid=link_uuid)
    except CardLink.DoesNotExist:
        raise HttpError(404, "Card link not found")


@router.get("/", response=list[CardLinkReadSchema])
@paginate()
async def list_card_links(request, card_uuid: UUID = Path):
    return await get_queryset(request, card_uuid=card_uuid)


@router.post(
    "/",
    response={
        201: CardLinkReadSchema,
        403: CardMaxLinksError403Schema,
        404: CardNotFound404Schema,
    },
    auth=AUTH,
)
async def create_card_link(request, data: CardLinkWriteSchema, card_uuid: UUID = Path):
    card = await cards.get_object(request, uuid=card_uuid)

    num_links = await CardLink.objects.filter(card=card).acount()
    if num_links >= settings.BIZZI_FREE_MAX_CARD_LINKS:
        raise HttpError(403, f"Max links allowed: {settings.BIZZI_FREE_MAX_CARD_LINKS}")

    return 201, await CardLink.objects.acreate(card=card, **data.dict())


@router.delete("/{link_uuid}/", response={204: None, 404: CardLinkNotFound404Schema}, auth=AUTH)
async def delete_card_link(request, card_uuid: UUID = Path, link_uuid: UUID4 = Path):
    card_link = await get_object(request, card_uuid, link_uuid)
    await card_link.adelete()
    return 204, None


@router.patch(
    "/{link_uuid}/",
    response={200: CardLinkReadSchema, 404: CardLinkNotFound404Schema},
    auth=AUTH,
)
async def patch_card_link(
    request, data: CardLinkPatchSchema, card_uuid: UUID = Path, link_uuid: UUID4 = Path
):
    card_link = await get_object(request, card_uuid, link_uuid)

    for field, value in data.dict(exclude_unset=True).items():
        setattr(card_link, field, value)

    await card_link.asave()
    return card_link
