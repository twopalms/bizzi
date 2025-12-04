import pytest
from asgiref.sync import sync_to_async

from ebiz.models import Card
from users.models import User


async def test_retrieve_card(client, card):
    resp = await client.get(f"/cards/{card.uuid}/")

    assert resp.status_code == 200
    assert resp.json() == {
        "bio": "This is my swamp",
        "color": "#aaaaaa",
        "company": "Farquaad Industries",
        "created_at": card.created_at.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "email": "shrek.donkey@twopalms.io",
        "job_title": "Swamp Ogre",
        "links": [],
        "location": None,
        "name": "Shrek & Donkey",
        "phone": "+13048675309",
        "picture": f"/{card.picture.name}",
        "picture_cropped": f"/{card.picture_cropped.name}",
        "public": True,
        "slug": "shrek-and-donkey",
        "updated_at": card.updated_at.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "uuid": str(card.uuid),
        "website": "https://www.dreamworks.com/movies/shrek",
    }


async def test_list_cards(client, card):
    resp = await client.get("/cards/")

    assert resp.status_code == 200
    assert resp.json() == {
        "items": [
            {
                "bio": "This is my swamp",
                "color": "#aaaaaa",
                "company": "Farquaad Industries",
                "created_at": card.created_at.isoformat(timespec="milliseconds").replace(
                    "+00:00", "Z"
                ),
                "email": "shrek.donkey@twopalms.io",
                "job_title": "Swamp Ogre",
                "links": [],
                "location": None,
                "name": "Shrek & Donkey",
                "phone": "+13048675309",
                "picture": f"/{card.picture.name}",
                "picture_cropped": f"/{card.picture_cropped.name}",
                "public": True,
                "slug": "shrek-and-donkey",
                "updated_at": card.updated_at.isoformat(timespec="milliseconds").replace(
                    "+00:00", "Z"
                ),
                "uuid": str(card.uuid),
                "website": "https://www.dreamworks.com/movies/shrek",
            }
        ],
        "count": 1,
    }


async def test_list_cards_only_public(client, card, private_card):
    assert private_card.public is False

    resp = await client.get("/cards/")

    assert resp.status_code == 200
    assert resp.json() == {
        "items": [
            {
                "bio": "This is my swamp",
                "color": "#aaaaaa",
                "company": "Farquaad Industries",
                "created_at": card.created_at.isoformat(timespec="milliseconds").replace(
                    "+00:00", "Z"
                ),
                "email": "shrek.donkey@twopalms.io",
                "job_title": "Swamp Ogre",
                "links": [],
                "location": None,
                "name": "Shrek & Donkey",
                "phone": "+13048675309",
                "picture": f"/{card.picture.name}",
                "picture_cropped": f"/{card.picture_cropped.name}",
                "public": True,
                "slug": "shrek-and-donkey",
                "updated_at": card.updated_at.isoformat(timespec="milliseconds").replace(
                    "+00:00", "Z"
                ),
                "uuid": str(card.uuid),
                "website": "https://www.dreamworks.com/movies/shrek",
            }
        ],
        "count": 1,
    }


async def test_list_cards_get_private_public_as_user(client, user, card, private_card):
    assert private_card.public is False
    resp = await client.get("/cards/", user=user)

    assert resp.status_code == 200
    data = resp.json()

    assert data["count"] == 2
    assert sum([x["public"] for x in data["items"]]) == 1


async def test_list_cards_empty(client):
    resp = await client.get("/cards/")

    assert resp.status_code == 200
    assert resp.json() == {"items": [], "count": 0}


async def test_create_card_anonymous(client):
    resp = await client.post("/cards/")

    assert resp.status_code == 401
    assert resp.json() == {"detail": "Unauthorized"}


async def test_create_card(client, user):
    data = {
        "company": "Strickland Propane",
        "color": "#aaaaaa",
        "name": "Hank Hill",
        "job_title": "Assistant Manager",
        "email": "hank.hill@twopalms.io",
        "phone": "+13048675309",
        "location": "Arlen, TX",
        "website": "https://spipropane.com/",
        "bio": "I sell propane and propane accessories",
        "links": [
            {"name": "First Link", "url": "https://example.com"},
            {"name": "Second Link", "url": "https://example.com"},
        ],
    }

    resp = await client.post("/cards/", json=data, user=user)
    assert resp.status_code == 201

    card = await Card.objects.aget(slug=resp.data["slug"])

    assert resp.json() == {
        "bio": "I sell propane and propane accessories",
        "color": "#aaaaaa",
        "company": "Strickland Propane",
        "created_at": card.created_at.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "email": "hank.hill@twopalms.io",
        "job_title": "Assistant Manager",
        "links": [
            {"name": "First Link", "url": "https://example.com"},
            {"name": "Second Link", "url": "https://example.com"},
        ],
        "location": "Arlen, TX",
        "name": "Hank Hill",
        "phone": "+13048675309",
        "picture": None,
        "picture_cropped": None,
        "public": False,
        "slug": "hank-hill",
        "updated_at": card.updated_at.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "uuid": str(card.uuid),
        "website": "https://spipropane.com/",
    }


async def test_delete_card(client, user, card: Card):
    assert card.user == user

    resp = await client.delete(f"/cards/{card.uuid}/", user=user)
    assert resp.status_code == 204

    await card.arefresh_from_db()

    # make sure card is only soft-deleted
    assert card.pk is not None
    assert card.deleted is True

    # try to get the card, make sure it 404s
    resp = await client.get(f"/cards/{card.uuid}/", user=user)
    assert resp.status_code == 404


async def test_delete_other_user_card(client, user, card: Card):
    assert card.user == user
    other_user = await User.objects.acreate_user(email="hacker@twopalms.io", password="pw")  # pyright: ignore

    resp = await client.delete(f"/cards/{card.uuid}/", user=other_user)
    assert resp.status_code == 404

    await card.arefresh_from_db()

    # make sure card was not deleted
    assert card.deleted is False

    # try to get the card, make sure it is still retrievablel
    resp = await client.get(f"/cards/{card.uuid}/", user=user)
    assert resp.status_code == 200


async def test_delete_card_anonymous(client, card):
    resp = await client.delete(f"/cards/{card.uuid}/")

    assert resp.status_code == 401
    assert resp.json() == {"detail": "Unauthorized"}


async def test_patch_card(client, user, card):
    data = {
        "color": "#000000",
        "company": "new",
        "name": "new",
        "job_title": "new",
        "email": "new@twopalms.io",
        "phone": "+13048675309",
        "location": "new",
        "website": "https://new.example.com/",
        "bio": "new",
        "public": False,
        "links": [
            {"name": "First Link", "url": "https://example.com"},
            {"name": "Second Link", "url": "https://example.com"},
        ],
    }

    resp = await client.patch(f"/cards/{card.uuid}/", json=data, user=user)

    await card.arefresh_from_db()

    assert resp.status_code == 200
    assert resp.json() == {
        "bio": "new",
        "color": "#000000",
        "company": "new",
        "created_at": card.created_at.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "email": "new@twopalms.io",
        "job_title": "new",
        "links": [
            {"name": "First Link", "url": "https://example.com"},
            {"name": "Second Link", "url": "https://example.com"},
        ],
        "location": "new",
        "name": "new",
        "phone": "+13048675309",
        "picture": f"/{card.picture.name}",
        "picture_cropped": f"/{card.picture_cropped.name}",
        "public": False,
        "slug": "shrek-and-donkey",
        "updated_at": card.updated_at.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "uuid": str(card.uuid),
        "website": "https://new.example.com/",
    }


@pytest.mark.parametrize(
    "value,expected",
    (
        # NOTE: we need to prevent users from nullifying their slug. If it gets set to null, it should reset to a the default value.
        # this test case is just kind of a safety fallback test
        (None, "shrek-donkey"),
        ("2", "2"),
        ("slug with spaces", "slug-with-spaces"),
        ("!", "card"),  # make sure invalid URL chars are not allowed
    ),
)
async def test_patch_card_slug(client, user, card, value, expected):
    data = {"slug": value}
    resp = await client.patch(f"/cards/{card.uuid}/", json=data, user=user)

    assert resp.status_code == 200
    assert resp.json()["slug"] == expected


async def test_patch_clashing_card_slug(client, user, card):
    slug = "taken-slug"

    other_user = await User.objects.acreate_user(email="other@twopalms.io", password="pw")  # pyright: ignore
    await Card.objects.acreate(slug=slug, user=other_user)

    data = {"slug": slug}
    resp = await client.patch(f"/cards/{card.uuid}/", json=data, user=user)

    assert resp.status_code == 400
    assert resp.json() == {"detail": "Public URL is already in use"}


async def test_patch_card_anonymous(client, card):
    resp = await client.patch(f"/cards/{card.uuid}/")

    assert resp.status_code == 401
    assert resp.json() == {"detail": "Unauthorized"}


async def test_upload_card_picture(client, user, image_as_upload, card):
    # reset card to have no picture
    await sync_to_async(card.picture.delete)()

    files = {"file": image_as_upload}

    resp = await client.put(f"/cards/{card.uuid}/picture/", FILES=files, user=user)

    await card.arefresh_from_db()

    assert resp.status_code == 201
    assert resp.json() == {"url": f"/{card.picture.name}"}


async def test_upload_card_picture_anonymous(client, image_as_upload, card):
    # reset card to have no picture
    await sync_to_async(card.picture.delete)()

    files = {"file": image_as_upload}

    resp = await client.put(f"/cards/{card.uuid}/picture/", FILES=files)

    assert resp.status_code == 401
    assert resp.json() == {"detail": "Unauthorized"}


async def test_upload_card_picture_cropped(client, user, image_as_upload, card):
    # reset card to have no picture
    await sync_to_async(card.picture.delete)()

    files = {"file": image_as_upload}

    resp = await client.put(f"/cards/{card.uuid}/picture-cropped/", FILES=files, user=user)

    await card.arefresh_from_db()

    assert resp.status_code == 201
    assert resp.json() == {"url": f"/{card.picture_cropped.name}"}


async def test_upload_card_picture_cropped_anonymous(client, image_as_upload, card):
    # reset card to have no picture
    await sync_to_async(card.picture.delete)()

    files = {"file": image_as_upload}

    resp = await client.put(f"/cards/{card.uuid}/picture-cropped/", FILES=files)

    assert resp.status_code == 401
    assert resp.json() == {"detail": "Unauthorized"}


async def test_delete_card_picture(client, user, card: Card):
    assert card.user == user
    assert card.picture  # make sure card has a picture initially

    resp = await client.delete(f"/cards/{card.uuid}/picture/", user=user)
    assert resp.status_code == 204

    await card.arefresh_from_db()

    # make sure picture is deleted
    assert not card.picture


async def test_delete_card_picture_anonymous(client, card):
    resp = await client.delete(f"/cards/{card.uuid}/picture/")

    assert resp.status_code == 401
    assert resp.json() == {"detail": "Unauthorized"}


async def test_delete_card_picture_other_user(client, user, card: Card):
    assert card.user == user
    other_user = await User.objects.acreate_user(email="hacker@twopalms.io", password="pw")  # pyright: ignore

    resp = await client.delete(f"/cards/{card.uuid}/picture/", user=other_user)
    assert resp.status_code == 404

    await card.arefresh_from_db()

    # make sure picture was not deleted
    assert card.picture


async def test_create_card_quota(client, user, card, settings):
    settings.BIZZI_FREE_MAX_CARDS = 1

    resp = await client.post("/cards/", json={}, user=user)
    assert resp.status_code == 403
    assert resp.json() == {"detail": "Max cards allowed: 1"}
