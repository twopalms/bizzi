from typing import Literal, Optional
from uuid import UUID

from asgiref.sync import sync_to_async
from django.conf import settings
from django.db.models import Q, QuerySet
from ninja import Field, File, FilterSchema, ModelSchema, Router, Schema, UploadedFile
from ninja.errors import HttpError
from ninja.pagination import paginate
from ninja.params import Query
from ninja_extra.ordering import ordering, Ordering
from pydantic import AnyUrl, UUID4
from pydantic_extra_types.phone_numbers import PhoneNumber

from bizzi.auth import REQUIRE_ACCOUNT, ALLOW_ANONYMOUS
from bizzi.files import convert_to_webp, get_file_size, get_mimetype
from ebiz.models import Card, CardLink


router = Router(tags=["Cards"])


class CardLinkSchema(ModelSchema):
    class Meta:
        model = CardLink
        fields = ["name", "url"]


class CardReadSchema(ModelSchema):
    links: Optional[list[CardLinkSchema]] = []

    class Meta:
        model = Card
        fields = [
            "uuid",
            "created_at",
            "updated_at",
            "public",
            "company",
            "name",
            "job_title",
            "phone",
            "email",
            "picture",
            "picture_cropped",
            "location",
            "bio",
            "website",
            "slug",
            "color",
        ]

    @staticmethod
    def resolve_phone(obj) -> str | None:
        if obj.phone:
            return str(obj.phone)


class CardWriteSchema(ModelSchema):
    slug: Optional[str] = None
    phone: Optional[PhoneNumber] = None
    links: Optional[list[CardLinkSchema]] = None

    class Meta:
        model = Card
        fields = [
            "company",
            "name",
            "public",
            "job_title",
            "email",
            "location",
            "website",
            "bio",
            "color",
        ]


class PictureUploadResponse(Schema):
    url: AnyUrl | str


class Card404Schema(Schema):
    detail: Literal["Card not found"]


class SlugExists400Schema(Schema):
    detail: Literal["Slug is already in use"]


class FileTooLarge413Schema(Schema):
    detail: Literal["File too large. Maximum size is 10MB."]


class InvalidFileType400Schema(Schema):
    detail: Literal["Invalid file type. Only image files are allowed."]


class TooManyCards403Schema(Schema):
    detail: Literal[f"Max cards allowed: {settings.BIZZI_FREE_MAX_CARDS}"]


class CardFilterSchema(FilterSchema):
    user__uuid: Optional[UUID4] = Field(None, alias="user_id")
    slug: Optional[str] = None
    public: Optional[bool] = None

    # TODO: potentially cover more fields with search
    search: Optional[str] = Field(  # pyright: ignore
        None,
        q=["name__icontains", "job_title__icontains", "company__icontains", "location__icontains"],
    )


async def get_queryset(request) -> QuerySet[Card]:
    user = request.auth

    if request.method == "GET":
        if user.is_authenticated:
            q = Q(user=user) | Q(public=True)
        else:
            q = Q(public=True)

    else:
        q = Q(user=user)

    return Card.objects.filter(q).prefetch_related("links")


async def get_object(request, queryset: QuerySet[Card] | None = None, **kwargs):
    if queryset is None:
        queryset = await get_queryset(request)

    try:
        return await queryset.aget(**kwargs)
    except Card.DoesNotExist:
        raise HttpError(404, "Card not found")


async def check_slug(slug: str | None, card: Card | None = None):
    if card is not None and slug == card.slug:  # pyright: ignore
        return None

    exists = False

    if slug is not None:
        exists = await Card.objects.filter(slug=slug).aexists()

    if exists:
        raise HttpError(400, "Public URL is already in use")


async def create_links(card: Card, links: list[dict]):
    to_create = []

    for i, link in enumerate(links):
        link_obj = CardLink(order=i, card=card, **link)
        to_create.append(link_obj)

    await CardLink.objects.abulk_create(to_create)


@router.get(
    "/{UUID:uuid}/", response={200: CardReadSchema, 404: Card404Schema}, auth=ALLOW_ANONYMOUS
)
async def get_card(request, uuid: UUID):
    return await get_object(request, uuid=uuid)


@router.get("/", response=list[CardReadSchema], auth=ALLOW_ANONYMOUS)
@paginate
@ordering(
    Ordering,
    ordering_fields=[
        "created_at",
        "updated_at",
        "name",
        "job_title",
        "company",
        "location",
        "phone",
    ],
)
async def list_cards(request, filters: CardFilterSchema = Query(...), **kwargs):
    cards = await get_queryset(request)
    cards = filters.filter(cards)
    return cards


@router.post("/", response={201: CardReadSchema, 400: SlugExists400Schema})
async def create_card(request, data: CardWriteSchema):
    await check_slug(data.slug)

    num_cards = await Card.objects.filter(user=request.auth).acount()
    if num_cards >= settings.BIZZI_FREE_MAX_CARDS:
        raise HttpError(403, f"Max cards allowed: {settings.BIZZI_FREE_MAX_CARDS}")

    dd = data.dict(exclude_unset=True)
    links = dd.pop("links", [])

    card = await Card.objects.acreate(user=request.auth, **dd)
    await create_links(card, links)

    return 201, await get_object(request, pk=card.pk)


@router.delete("/{UUID:uuid}/", response={204: None, 404: Card404Schema})
async def delete_card(request, uuid: UUID):
    card = await get_object(request, uuid=uuid)
    await card.adelete()
    return 204, None


@router.patch("/{UUID:uuid}/", response={200: CardReadSchema, 400: SlugExists400Schema})
async def patch_card(request, uuid: UUID, data: CardWriteSchema):
    card = await get_object(request, uuid=uuid)
    await check_slug(data.slug, card)

    dd = data.dict(exclude_unset=True)
    links = dd.pop("links", None)

    for field, value in dd.items():
        setattr(card, field, value)

    await card.asave()

    if links is not None:
        await card.links.all().adelete()  # pyright: ignore
        await create_links(card, links)

    return await get_object(request, pk=card.pk)


async def _handle_picture_upload(request, card: Card, file: File[UploadedFile], field: str):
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
    setattr(card, field, webp_file)
    await card.asave()

    return card


@router.put(
    "/{UUID:uuid}/picture/",
    response={
        201: PictureUploadResponse,
        400: InvalidFileType400Schema,
        413: FileTooLarge413Schema,
    },
    auth=REQUIRE_ACCOUNT,
)
async def upload_card_picture(request, uuid: UUID, file: File[UploadedFile]):
    field = "picture"
    card = await get_object(request, uuid=uuid)
    card = await _handle_picture_upload(request, card, file, field)
    return 201, {"url": card.picture}


@router.put(
    "/{UUID:uuid}/picture-cropped/",
    response={
        201: PictureUploadResponse,
        400: InvalidFileType400Schema,
        413: FileTooLarge413Schema,
    },
    auth=REQUIRE_ACCOUNT,
)
async def upload_cropped_card_picture(request, uuid: UUID, file: File[UploadedFile]):
    field = "picture_cropped"
    card = await get_object(request, uuid=uuid)
    card = await _handle_picture_upload(request, card, file, field)
    return 201, {"url": card.picture_cropped}


@router.delete("/{UUID:uuid}/picture/", response={204: None})
async def delete_card_picture(request, uuid: UUID):
    card = await get_object(request, uuid=uuid)
    await sync_to_async(card.picture.delete)()
    await sync_to_async(card.picture_cropped.delete)()
