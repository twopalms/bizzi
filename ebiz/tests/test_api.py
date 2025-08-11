from importlib import resources

from django.core.files.images import ImageFile
from ninja.testing import TestAsyncClient
from phonenumber_field.modelfields import PhoneNumber
import pytest
import pytest_asyncio

from ebiz.models import Profile, ProfileLink
from ebiz.api import router
from users.models import User


@pytest.fixture(autouse=True)
def enable_db_access(db):
    """
    Prevent having to use pytest.mark.django_db on all of our tests
    """
    pass


@pytest.fixture
def client():
    return TestAsyncClient(router)


@pytest_asyncio.fixture
async def user(transactional_db) -> User:
    return await User.objects.acreate_user(email="test@twopalms.io", password="pw")  # pyright: ignore


@pytest_asyncio.fixture
async def profile(user, transactional_db) -> Profile:
    shrek_img = resources.files("ebiz.tests.fixtures").joinpath("shrek.webp")

    with shrek_img.open("rb") as f:
        shrek_picture = ImageFile(f, name="shrek.webp")

        p = await Profile.objects.acreate(
            user=user,
            slug="shrek-and-donkey",
            public=True,
            bio="This is my swamp",
            email="shrek.donkey@farquaad.com",
            company="Farquaad Industries",
            name="Shrek & Donkey",
            job_title="Swamp Ogre",
            phone=PhoneNumber.from_string("+13048675309"),
            website="https://www.dreamworks.com/movies/shrek",
            picture=shrek_picture,
        )

    return p


@pytest_asyncio.fixture
async def profile_with_links(profile, transactional_db) -> Profile:
    l1 = ProfileLink(
        profile=profile,
        name="Wikipedia",
        url="https://en.wikipedia.org/wiki/Swamp",
        order=1,
    )
    l2 = ProfileLink(
        profile=profile,
        name="Wikipedia (other)",
        url="https://en.wikipedia.org/wiki/Dragon",
        order=2,
    )

    await ProfileLink.objects.abulk_create([l1, l2])
    return profile


async def test_retrieve_profile(client, profile):
    resp = await client.get(f"/{profile.slug}")

    assert resp.status_code == 200
    assert resp.json() == {
        "bio": "This is my swamp",
        "company": "Farquaad Industries",
        "created_at": profile.created_at.isoformat(timespec="milliseconds").replace(
            "+00:00", "Z"
        ),
        "email": "shrek.donkey@farquaad.com",
        "job_title": "Swamp Ogre",
        "links": [],
        "location": None,
        "name": "Shrek & Donkey",
        "phone_fmt": "(304) 867-5309",
        "phone_raw": "tel:+1-304-867-5309",
        "picture": f"/{profile.picture.name}",
        "updated_at": profile.updated_at.isoformat(timespec="milliseconds").replace(
            "+00:00", "Z"
        ),
    }


async def test_retrieve_profile_with_links(client, profile_with_links):
    resp = await client.get(f"/{profile_with_links.slug}")

    assert resp.status_code == 200
    assert resp.json() == {
        "bio": "This is my swamp",
        "company": "Farquaad Industries",
        "created_at": profile_with_links.created_at.isoformat(
            timespec="milliseconds"
        ).replace("+00:00", "Z"),
        "email": "shrek.donkey@farquaad.com",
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
        "updated_at": profile_with_links.updated_at.isoformat(
            timespec="milliseconds"
        ).replace("+00:00", "Z"),
    }
