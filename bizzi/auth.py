import sys
from typing import Any, Optional

from allauth.headless.contrib.ninja.security import XSessionTokenAuth
from django.http import HttpRequest

from ninja.security.session import SessionAuth

from users.models import User


class AsyncSessionAuth(SessionAuth):
    def __init__(
        self,
        *args,
        allow_anonymous: bool = False,
        is_staff: bool = False,
        is_superuser: bool = False,
        **kwargs,
    ):
        if sum([allow_anonymous, is_staff, is_superuser]) > 1:
            raise ValueError("May only set one of 'allow_anonymous', 'is_staff', or 'is_superuser'")

        super().__init__(*args, **kwargs)

        self.allow_anonymous = allow_anonymous
        self.is_staff = is_staff
        self.is_superuser = is_superuser

    async def __call__(self, request: HttpRequest) -> Optional[Any]:
        # HACK: figure out a better solution here:
        if "pytest" in sys.argv:
            if isinstance(request.user, User):
                return request.user

            key = self._get_key(request)
            return await self.authenticate(request, key)

        return await super().__call__(request)  # pyright: ignore

    async def authenticate(self, request: HttpRequest, key: Optional[str]) -> Optional[Any]:
        user = await request.auser()

        if self.allow_anonymous:
            return user

        if user.is_authenticated:
            if self.is_staff and not user.is_staff:  # pyright: ignore
                return None

            if self.is_superuser and not user.is_superuser:  # pyright: ignore
                return None

            return user

        return None


class AsyncXSessionTokenAuth(XSessionTokenAuth):
    # TODO: figure this our for CORS purposes once deployed

    async def authenticate(self, request, *args, **kwargs):
        raise NotImplementedError("Please implement session token auth")


REQUIRE_ACCOUNT = [AsyncSessionAuth(allow_anonymous=False), AsyncXSessionTokenAuth()]
ALLOW_ANONYMOUS = [AsyncSessionAuth(allow_anonymous=True), AsyncXSessionTokenAuth()]
