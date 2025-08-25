import pytest
from asgiref.sync import sync_to_async

from ebiz.models import Profile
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
        "location": None,
        "name": "Shrek & Donkey",
        "phone_fmt": "(304) 867-5309",
        "phone_raw": "tel:+1-304-867-5309",
        "picture": f"/{profile.picture.name}",
        "public": True,
        "slug": "shrek-and-donkey",
        "updated_at": profile.updated_at.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
    }


async def test_list_profiles(client, profile):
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


async def test_delete_profile(client, user, profile: Profile):
    assert profile.user == user

    resp = await client.delete(f"/profiles/{profile.slug}/", user=user)
    assert resp.status_code == 204

    await profile.arefresh_from_db()

    # make sure profile is only soft-deleted
    assert profile.pk is not None
    assert profile.deleted is True

    # try to get the profile, make sure it 404s
    resp = await client.get(f"/profiles/{profile.slug}/", user=user)
    assert resp.status_code == 404


async def test_delete_other_user_profile(client, user, profile: Profile):
    assert profile.user == user
    other_user = await User.objects.acreate_user(email="hacker@twopalms.io", password="pw")  # pyright: ignore

    resp = await client.delete(f"/profiles/{profile.slug}/", user=other_user)
    assert resp.status_code == 404

    await profile.arefresh_from_db()

    # make sure profile was not deleted
    assert profile.deleted is False

    # try to get the profile, make sure it is still retrievablel
    resp = await client.get(f"/profiles/{profile.slug}/", user=user)
    assert resp.status_code == 200


async def test_delete_profile_anonymous(client, profile):
    resp = await client.delete(f"/profiles/{profile.slug}/")

    assert resp.status_code == 401
    assert resp.json() == {"detail": "Unauthorized"}


async def test_patch_profile(client, user, profile):
    data = {
        "company": "new",
        "name": "new",
        "job_title": "new",
        "email": "new@twopalms.io",
        "phone": "+13048675309",
        "location": "new",
        "website": "https://new.example.com/",
        "bio": "new",
        "public": False,
    }

    resp = await client.patch(f"/profiles/{profile.slug}/", json=data, user=user)

    await profile.arefresh_from_db()

    assert resp.status_code == 200
    assert resp.json() == {
        "bio": "new",
        "company": "new",
        "created_at": profile.created_at.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "email": "new@twopalms.io",
        "job_title": "new",
        "location": "new",
        "name": "new",
        "phone_fmt": "(304) 867-5309",
        "phone_raw": "tel:+1-304-867-5309",
        "picture": f"/{profile.picture.name}",
        "public": False,
        "slug": "shrek-and-donkey",
        "updated_at": profile.updated_at.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
    }


@pytest.mark.parametrize(
    "value,expected",
    (
        # NOTE: we need to prevent users from nullifying their slug. If it gets set to null, it should reset to a the default value.
        # this test case is just kind of a safety fallback test
        (None, "shrek-donkey"),
        ("2", "2"),
        ("slug with spaces", "slug-with-spaces"),
        ("!", "profile"),  # make sure invalid URL chars are not allowed
    ),
)
async def test_patch_profile_slug(client, user, profile, value, expected):
    data = {"slug": value}
    resp = await client.patch(f"/profiles/{profile.slug}/", json=data, user=user)

    assert resp.status_code == 200
    assert resp.json()["slug"] == expected


async def test_patch_clashing_profile_slug(client, user, profile):
    slug = "taken-slug"

    other_user = await User.objects.acreate_user(email="other@twopalms.io", password="pw")  # pyright: ignore
    await Profile.objects.acreate(slug=slug, user=other_user)

    data = {"slug": slug}
    resp = await client.patch(f"/profiles/{profile.slug}/", json=data, user=user)

    assert resp.status_code == 400
    assert resp.json() == {"detail": "Slug is already in use"}


async def test_patch_profile_anonymous(client, profile):
    resp = await client.patch(f"/profiles/{profile.slug}/")

    assert resp.status_code == 401
    assert resp.json() == {"detail": "Unauthorized"}


async def test_upload_profile_picture(client, user, image_as_upload, profile):
    # reset profile to have no picture
    await sync_to_async(profile.picture.delete)()

    files = {"file": image_as_upload}

    resp = await client.put(f"/profiles/{profile.slug}/picture/", FILES=files, user=user)

    await profile.arefresh_from_db()

    assert resp.status_code == 201
    assert resp.json() == {"url": f"/{profile.picture.name}"}


async def test_upload_profile_picture_anonymous(client, image_as_upload, profile):
    # reset profile to have no picture
    await sync_to_async(profile.picture.delete)()

    files = {"file": image_as_upload}

    resp = await client.put(f"/profiles/{profile.slug}/picture/", FILES=files)

    assert resp.status_code == 401
    assert resp.json() == {"detail": "Unauthorized"}


async def test_delete_profile_picture(client, user, profile: Profile):
    assert profile.user == user
    assert profile.picture  # make sure profile has a picture initially

    resp = await client.delete(f"/profiles/{profile.slug}/picture/", user=user)
    assert resp.status_code == 204

    await profile.arefresh_from_db()

    # make sure picture is deleted
    assert not profile.picture


async def test_delete_profile_picture_anonymous(client, profile):
    resp = await client.delete(f"/profiles/{profile.slug}/picture/")

    assert resp.status_code == 401
    assert resp.json() == {"detail": "Unauthorized"}


async def test_delete_profile_picture_other_user(client, user, profile: Profile):
    assert profile.user == user
    other_user = await User.objects.acreate_user(email="hacker@twopalms.io", password="pw")  # pyright: ignore

    resp = await client.delete(f"/profiles/{profile.slug}/picture/", user=other_user)
    assert resp.status_code == 404

    await profile.arefresh_from_db()

    # make sure picture was not deleted
    assert profile.picture


async def test_create_profile_quota(client, user, profile):
    resp = await client.post("/profiles/", json={}, user=user)
    assert resp.status_code == 403
    assert resp.json() == {"detail": "Max profiles allowed: 1"}
