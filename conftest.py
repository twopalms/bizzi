import pytest

from bizzi.testing import BizziTestAsyncClient
from ebiz.api import router


@pytest.fixture(autouse=True)
def use_dummy_cache_backend(settings):
    settings.STORAGES["default"] = {"BACKEND": "django.core.files.storage.InMemoryStorage"}
    settings.STORAGES["staticfiles"] = {"BACKEND": "django.core.files.storage.InMemoryStorage"}


@pytest.fixture
def async_client():
    return BizziTestAsyncClient(router)
