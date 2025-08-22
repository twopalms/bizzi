import pytest
from ebiz.models import Contact, Profile
from users.models import User


async def test_retrieve_profile(client, profile):
    resp = await client.get(f"/profiles/{profile.slug}/")

    assert resp.status_code == 200
    assert resp.json() == {
        "bio": "This is my swamp",
        "company": "Farquaad Industries",
        "created_at": profile.created_at.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "email": "shrek.donkey@twopalms.io",
        "job_title": "Swamp Ogre",
        "links": [],
        "location": None,
        "name": "Shrek & Donkey",
        "phone_fmt": "(304) 867-5309",
        "phone_raw": "tel:+1-304-867-5309",
        "picture": f"/{profile.picture.name}",
        "public": True,
        "slug": "shrek-and-donkey",
        "updated_at": profile.updated_at.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
    }


async def test_retrieve_profile_with_links(client, profile_with_links):
    resp = await client.get(f"/profiles/{profile_with_links.slug}/")

    assert resp.status_code == 200
    assert resp.json() == {
        "bio": "This is my swamp",
        "company": "Farquaad Industries",
        "created_at": profile_with_links.created_at.isoformat(timespec="milliseconds").replace(
            "+00:00", "Z"
        ),
        "email": "shrek.donkey@twopalms.io",
        "job_title": "Swamp Ogre",
        "links": [
            {
                "name": "Wikipedia",
                "url": "https://en.wikipedia.org/wiki/Swamp",
            },
            {
                "name": "Wikipedia (other)",
                "url": "https://en.wikipedia.org/wiki/Dragon",
            },
        ],
        "location": None,
        "name": "Shrek & Donkey",
        "phone_fmt": "(304) 867-5309",
        "phone_raw": "tel:+1-304-867-5309",
        "picture": f"/{profile_with_links.picture.name}",
        "public": True,
        "slug": "shrek-and-donkey",
        "updated_at": profile_with_links.updated_at.isoformat(timespec="milliseconds").replace(
            "+00:00", "Z"
        ),
    }


async def test_list_profiles(client, profile_with_links):
    resp = await client.get("/profiles/")

    assert resp.status_code == 200
    assert resp.json() == {
        "items": [
            {
                "bio": "This is my swamp",
                "company": "Farquaad Industries",
                "created_at": profile_with_links.created_at.isoformat(
                    timespec="milliseconds"
                ).replace("+00:00", "Z"),
                "email": "shrek.donkey@twopalms.io",
                "job_title": "Swamp Ogre",
                "links": [
                    {
                        "name": "Wikipedia",
                        "url": "https://en.wikipedia.org/wiki/Swamp",
                    },
                    {
                        "name": "Wikipedia (other)",
                        "url": "https://en.wikipedia.org/wiki/Dragon",
                    },
                ],
                "location": None,
                "name": "Shrek & Donkey",
                "phone_fmt": "(304) 867-5309",
                "phone_raw": "tel:+1-304-867-5309",
                "picture": f"/{profile_with_links.picture.name}",
                "public": True,
                "slug": "shrek-and-donkey",
                "updated_at": profile_with_links.updated_at.isoformat(
                    timespec="milliseconds"
                ).replace("+00:00", "Z"),
            }
        ],
        "count": 1,
    }


async def test_list_profiles_only_public(client, profile, private_profile):
    assert private_profile.public is False

    resp = await client.get("/profiles/")

    assert resp.status_code == 200
    assert resp.json() == {
        "items": [
            {
                "bio": "This is my swamp",
                "company": "Farquaad Industries",
                "created_at": profile.created_at.isoformat(timespec="milliseconds").replace(
                    "+00:00", "Z"
                ),
                "email": "shrek.donkey@twopalms.io",
                "job_title": "Swamp Ogre",
                "links": [],
                "location": None,
                "name": "Shrek & Donkey",
                "phone_fmt": "(304) 867-5309",
                "phone_raw": "tel:+1-304-867-5309",
                "picture": f"/{profile.picture.name}",
                "public": True,
                "slug": "shrek-and-donkey",
                "updated_at": profile.updated_at.isoformat(timespec="milliseconds").replace(
                    "+00:00", "Z"
                ),
            }
        ],
        "count": 1,
    }


async def test_list_profiles_get_private_public_as_user(client, user, profile, private_profile):
    assert private_profile.public is False
    resp = await client.get("/profiles/", user=user)

    assert resp.status_code == 200
    data = resp.json()

    assert data["count"] == 2
    assert sum([x["public"] for x in data["items"]]) == 1


async def test_list_profiles_empty(client):
    resp = await client.get("/profiles/")

    assert resp.status_code == 200
    assert resp.json() == {"items": [], "count": 0}


async def test_create_profile_anonymous(client):
    resp = await client.post("/profiles/")

    assert resp.status_code == 401
    assert resp.json() == {"detail": "Unauthorized"}


async def test_create_profile(client, user):
    data = {
        "company": "Strickland Propane",
        "name": "Hank Hill",
        "job_title": "Assistant Manager",
        "email": "hank.hill@twopalms.io",
        "phone": "+13048675309",
        "location": "Arlen, TX",
        "website": "https://spipropane.com/",
        "bio": "I sell propane and propane accessories",
        # "picture": # TODO
    }

    resp = await client.post("/profiles/", json=data, user=user)
    assert resp.status_code == 201

    profile = await Profile.objects.aget(slug=resp.data["slug"])

    assert resp.json() == {
        "bio": "I sell propane and propane accessories",
        "company": "Strickland Propane",
        "created_at": profile.created_at.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "email": "hank.hill@twopalms.io",
        "job_title": "Assistant Manager",
        "location": "Arlen, TX",
        "name": "Hank Hill",
        "phone_fmt": "(304) 867-5309",
        "phone_raw": "tel:+1-304-867-5309",
        "picture": None,
        "public": False,
        "slug": "hank-hill",
        "updated_at": profile.updated_at.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
    }


async def test_create_contact(client, profile):
    data = {
        "profile__uuid": profile.uuid,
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

    obj = await Contact.objects.select_related("profile").afirst()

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
        assert obj.profile == profile
        assert obj.updated_at is not None
        assert obj.uuid is not None


async def test_list_contacts(client, contact, profile, user):
    resp = await client.get(f"/contacts/?profile__uuid={profile.uuid}", user=user)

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

    other_profile = await Profile.objects.acreate(
        user=other_user, slug="princess-fiona", public=True
    )

    await Contact.objects.acreate(
        profile=other_profile,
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
