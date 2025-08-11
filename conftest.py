import pytest


@pytest.fixture(autouse=True)
def use_dummy_cache_backend(settings):
    settings.STORAGES["default"] = {
        "BACKEND": "django.core.files.storage.InMemoryStorage"
    }

    settings.STORAGES["staticfiles"] = {
        "BACKEND": "django.core.files.storage.InMemoryStorage"
    }
