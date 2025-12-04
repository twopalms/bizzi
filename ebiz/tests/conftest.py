from importlib import resources
from typing import Generator

from ninja import UploadedFile
import pytest
import pytest_asyncio
from django.core.files.images import ImageFile
from phonenumber_field.modelfields import PhoneNumber

from bizzi.testing import BizziTestAsyncClient
from ebiz.api.routers import api
from ebiz.models import Card, CardLink, Contact
from users.models import User


@pytest.fixture(autouse=True)
def enable_db_access(transactional_db):
    """
    Prevent having to use pytest.mark.django_db on all of our tests
    """
    pass


@pytest.fixture(scope="session")
def client():
    return BizziTestAsyncClient(api)


@pytest_asyncio.fixture
async def user() -> User:
    return await User.objects.acreate_user(email="test@twopalms.io", password="pw")  # pyright: ignore


@pytest.fixture(scope="session")
def image() -> Generator[ImageFile]:
    # @pytest.fixture
    # def image() -> Generator[ImageFile]:
    shrek_img = resources.files("ebiz.tests.fixtures").joinpath("shrek.webp")
    f = shrek_img.open("rb")

    yield ImageFile(f, name="shrek.webp")

    f.close()


@pytest.fixture(scope="session")
def image_as_upload() -> Generator[UploadedFile]:
    shrek_img = resources.files("ebiz.tests.fixtures").joinpath("shrek.webp")
    f = shrek_img.open("rb")

    yield UploadedFile(f, name="shrek.webp")

    f.close()


@pytest_asyncio.fixture
async def card(user, image) -> Card:
    return await Card.objects.acreate(
        user=user,
        slug="shrek-and-donkey",
        public=True,
        bio="This is my swamp",
        email="shrek.donkey@twopalms.io",
        company="Farquaad Industries",
        name="Shrek & Donkey",
        job_title="Swamp Ogre",
        phone=PhoneNumber.from_string("+13048675309"),
        website="https://www.dreamworks.com/movies/shrek",
        picture=image,
        picture_cropped=image,
    )


@pytest_asyncio.fixture
async def card_with_links(card) -> Card:
    l1 = CardLink(
        card=card,
        name="Wikipedia",
        url="https://en.wikipedia.org/wiki/Swamp",
        order=1,
    )
    l2 = CardLink(
        card=card,
        name="Wikipedia (other)",
        url="https://en.wikipedia.org/wiki/Dragon",
        order=2,
    )

    await CardLink.objects.abulk_create([l1, l2])
    return card


@pytest_asyncio.fixture
async def private_card(user) -> Card:
    return await Card.objects.acreate(
        user=user,
        slug="private-card",
        public=False,
        bio="This is private",
        email="private@test.com",
        company="Private Co",
        name="Private User",
        job_title="Secret Agent",
        phone=PhoneNumber.from_string("+13048675309"),
        website="https://example.com",
    )


@pytest.fixture
async def contact(card, user):
    assert card.user == user

    return await Contact.objects.acreate(
        card=card,
        name="Potential Customer",
        email="newguy@twopalms.io",
        phone="+13048675309",
        job_title="Propane Purchaser",
        company="Mega Lo Mart",
        message="Hello, please read my message!",
    )
