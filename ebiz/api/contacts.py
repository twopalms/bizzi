from typing import Literal, Optional
from uuid import UUID
from django.db.models import QuerySet
from ninja import Field, FilterSchema, ModelSchema, Query, Router, Schema
from ninja.pagination import paginate
from ninja_extra.ordering import ordering, Ordering

from bizzi.auth import ALLOW_ANONYMOUS
from ebiz.api import cards
from ebiz.models import Card, Contact
from users.models import User


router = Router(tags=["Contacts"])


class CreateContactSchema(ModelSchema):
    card__uuid: str

    class Meta:
        model = Contact
        fields = [
            "name",
            "email",
            "phone",
            "job_title",
            "company",
            "message",
        ]


class ReadContactSchema(ModelSchema):
    class Meta:
        model = Contact
        fields = [
            "uuid",
            "name",
            "email",
            "phone",
            "job_title",
            "company",
            "message",
            "created_at",
            "updated_at",
        ]

    @staticmethod
    def resolve_phone(obj) -> str | None:
        if obj.phone:
            return str(obj.phone)


class ContactFilterSchema(FilterSchema):
    card__uuid: Optional[str] = Field(None)

    search: Optional[str] = Field(  # pyright: ignore
        None,
        q=[
            "name__icontains",
            "email__icontains",
            "phone__icontains",
            "job_title__icontains",
            "company__icontains",
            "message__icontains",
        ],
    )


class Contact404Schema(Schema):
    error: Literal["Contact not found"]


def get_queryset(user: User) -> QuerySet[Contact]:
    return Contact.objects.filter(card__user=user)


async def get_object(request, **kwargs):
    contacts = get_queryset(request.auth)

    try:
        return await contacts.aget(**kwargs)
    except Contact.DoesNotExist:
        return 404, Contact404Schema(error="Contact not found")


@router.post("/", response={204: None}, auth=ALLOW_ANONYMOUS)
async def create_contact(request, contact: CreateContactSchema):
    card = await cards.get_object(
        request, Card.objects.filter(public=True), uuid=contact.card__uuid
    )
    properties = contact.dict(exclude=["card__uuid"])
    await Contact.objects.acreate(card=card, **properties)


@router.get("/", response={200: list[ReadContactSchema]})
@paginate
@ordering(
    Ordering,
    ordering_fields=["created_at", "updated_at", "name", "email", "job_title", "company", "phone"],
)
async def list_contacts(request, filters: ContactFilterSchema = Query(...)):
    # TODO: store creation method (ie, form, manual, etc)
    contacts = get_queryset(request.auth)
    contacts = filters.filter(contacts)
    return contacts


@router.get("/{uuid}/", response={200: ReadContactSchema, 404: Contact404Schema})
async def get_contact(request, uuid: UUID):
    return await get_object(request, uuid=uuid)
