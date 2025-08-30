import pytest

from ebiz.models import Contact, Card
from users.models import User


async def test_create_contact(client, card):
    data = {
        "card__uuid": card.uuid,
        "name": "Potential Customer",
        "email": "newguy@twopalms.io",
        "phone": "+13048675309",
        "job_title": "Propane Purchaser",
        "company": "Mega Lo Mart",
        "message": "Hello, please read my message!",
    }

    resp = await client.post("/contacts/", json=data)

    assert resp.status_code == 204
    assert resp.content == b""

    assert await Contact.objects.acount() == 1

    obj = await Contact.objects.select_related("card").afirst()

    if obj is not None:
        assert obj.company == "Mega Lo Mart"
        assert obj.created_at is not None
        assert obj.deleted_at is None
        assert obj.email == "newguy@twopalms.io"
        assert isinstance(obj.pk, int)
        assert obj.job_title == "Propane Purchaser"
        assert obj.message == "Hello, please read my message!"
        assert obj.name == "Potential Customer"
        assert str(obj.phone) == "+13048675309"
        assert obj.card == card
        assert obj.updated_at is not None
        assert obj.uuid is not None


async def test_create_contact_private_card(client, card):
    card.public = False
    await card.asave()

    data = {
        "card__uuid": card.uuid,
        "name": "Potential Customer",
        "email": "newguy@twopalms.io",
        "phone": "+13048675309",
        "job_title": "Propane Purchaser",
        "company": "Mega Lo Mart",
        "message": "Hello, please read my message!",
    }

    resp = await client.post("/contacts/", json=data)

    assert resp.status_code == 404
    assert await Contact.objects.acount() == 0


async def test_list_contacts(client, contact, card, user):
    resp = await client.get(f"/contacts/?card__uuid={card.uuid}", user=user)

    assert resp.status_code == 200
    assert resp.json() == {
        "count": 1,
        "items": [
            {
                "company": "Mega Lo Mart",
                "created_at": contact.created_at.isoformat(timespec="milliseconds").replace(
                    "+00:00", "Z"
                ),
                "email": "newguy@twopalms.io",
                "job_title": "Propane Purchaser",
                "message": "Hello, please read my message!",
                "name": "Potential Customer",
                "phone_fmt": "(304) 867-5309",
                "phone_raw": "tel:+1-304-867-5309",
                "updated_at": contact.updated_at.isoformat(timespec="milliseconds").replace(
                    "+00:00", "Z"
                ),
                "uuid": str(resp.data["items"][0]["uuid"]),
            }
        ],
    }


async def test_list_contacts_access(client, user):
    # create another user, and make sure that the fixture user cannot see their contacts!
    other_user = await User.objects.acreate_user(email="fiona@twopalms.io", password="pw")  # pyright: ignore

    other_card = await Card.objects.acreate(user=other_user, slug="princess-fiona", public=True)

    await Contact.objects.acreate(
        card=other_card,
        name="Potential Customer",
        email="newguy@twopalms.io",
        phone="+13048675309",
        job_title="Propane Purchaser",
        company="Mega Lo Mart",
        message="Hello, please read my message!",
    )

    resp = await client.get("/contacts/", user=user)
    assert resp.json() == {"count": 0, "items": []}


async def test_retrieve_contact(client, contact, user):
    resp = await client.get(f"/contacts/{contact.uuid}/", user=user)

    assert resp.status_code == 200
    assert resp.json() == {
        "company": "Mega Lo Mart",
        "created_at": contact.created_at.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "email": "newguy@twopalms.io",
        "job_title": "Propane Purchaser",
        "message": "Hello, please read my message!",
        "name": "Potential Customer",
        "phone_fmt": "(304) 867-5309",
        "phone_raw": "tel:+1-304-867-5309",
        "updated_at": contact.updated_at.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "uuid": str(resp.data["uuid"]),
    }


async def test_contact_auth(client, contact):
    resp = await client.get("/contacts/")
    assert resp.status_code == 401

    resp = await client.get(f"/contacts/{contact.uuid}/")
    assert resp.status_code == 401


@pytest.mark.parametrize(
    "value,exists",
    (
        ("potential", True),
        ("I don't exist", False),
        ("newguy", True),
        ("farquad", False),
        ("304", True),
        ("123", False),
        ("propane", True),
        ("dammit bobby", False),
        ("mega lo", True),
        ("walmart", False),
        ("hello", True),
        ("goodbye", False),
    ),
)
async def test_filter_contacts(client, user, contact, value, exists):
    resp = await client.get(f"/contacts/?search={value}", user=user)
    assert resp.status_code == 200
    assert resp.json()["count"] == int(exists)
