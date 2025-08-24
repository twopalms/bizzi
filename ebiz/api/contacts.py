from typing import Literal, Optional
from uuid import UUID
from allauth.headless.contrib.ninja.security import x_session_token_auth
from asgiref.sync import sync_to_async
from django.db.models import QuerySet
from ninja import Field, FilterSchema, ModelSchema, Query, Router, Schema
from ninja.pagination import paginate
from ninja.security import django_auth
from ninja_extra.ordering import ordering, Ordering
from pydantic_extra_types.phone_numbers import PhoneNumber

from ebiz.api import profiles
from ebiz.models import Contact, Profile
from users.models import User


router = Router(tags=["Contacts"])


class CreateContactSchema(ModelSchema):
    profile__uuid: str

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


class ContactSchema(ModelSchema):
    phone_fmt: Optional[str] = None
    phone_raw: Optional[PhoneNumber] = None

    class Meta:
        model = Contact
        fields = [
            "uuid",
            "name",
            "email",
            "job_title",
            "company",
            "message",
            "created_at",
            "updated_at",
        ]


class ContactFilterSchema(FilterSchema):
    profile__uuid: Optional[str] = Field(None)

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
    return Contact.objects.filter(profile__user=user)


async def get_object(request, **kwargs):
    contacts = get_queryset(await request.auser())

    try:
        return await contacts.aget(**kwargs)
    except Contact.DoesNotExist:
        return 404, Contact404Schema(error="Contact not found")


@router.post("/", response={204: None})
async def create_contact(request, contact: CreateContactSchema):
    profile = await profiles.get_object(
        request, Profile.objects.filter(public=True), uuid=contact.profile__uuid
    )
    properties = contact.dict(exclude=["profile__uuid"])
    await Contact.objects.acreate(profile=profile, **properties)


@router.get("/", response={200: list[ContactSchema]}, auth=[django_auth, x_session_token_auth])
@paginate
@ordering(Ordering, ordering_fields=["created_at", "updated_at", "name"])
async def list_contacts(request, filters: ContactFilterSchema = Query(...)):
    contacts = get_queryset(await request.auser())
    contacts = filters.filter(contacts)
    return contacts


@router.get(
    "/{uuid}/",
    response={200: ContactSchema, 404: Contact404Schema},
    auth=[django_auth, x_session_token_auth],
)
async def get_contact(request, uuid: UUID, filters: ContactFilterSchema = Query(...)):
    return await get_object(request, uuid=uuid)
