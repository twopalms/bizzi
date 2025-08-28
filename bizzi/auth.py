from typing import Any, Optional

from django.conf import settings
from django.http import HttpRequest

from ninja.security.apikey import APIKeyCookie


class AsyncSessionAuth(APIKeyCookie):
    "Reusing Django session authentication"

    param_name: str = settings.SESSION_COOKIE_NAME

    async def authenticate(self, request: HttpRequest, key: Optional[str]) -> Optional[Any]:
        user = await request.auser()
        if user.is_authenticated:
            return user

        return None


class AsyncSessionAuthSuperUser(APIKeyCookie):
    "Reusing Django session authentication & verify that the user is a super user"

    param_name: str = settings.SESSION_COOKIE_NAME

    async def authenticate(self, request: HttpRequest, key: Optional[str]) -> Optional[Any]:
        user = await request.auser()
        is_superuser = getattr(user, "is_superuser", None)
        if user.is_authenticated and is_superuser:
            return user

        return None


class AsyncSessionAuthIsStaff(AsyncSessionAuthSuperUser):
    async def authenticate(self, request: HttpRequest, key: Optional[str]) -> Optional[Any]:
        user = await request.auser()
        result = super().authenticate(request, key)
        if result is not None:
            return result
        if user.is_authenticated and getattr(user, "is_staff", None):
            return user

        return None
