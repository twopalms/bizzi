from ninja import ModelSchema, Path, Router

from ebiz.api import profiles
from ebiz.models import Contact


router = Router(tags=["Contacts"])


class CreateContactSchema(ModelSchema):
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


@router.post("/", response=dict)
async def create_contact(request, contact: CreateContactSchema, slug: str = Path(...)):
    profile = await profiles.get_object(request, slug=slug)
    obj = await Contact.objects.acreate(profile=profile, **contact.dict())
    # TODO: make this response better
    return {"status": "created"}
