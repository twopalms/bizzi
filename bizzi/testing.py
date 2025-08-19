from typing import Any, Dict
from unittest.mock import AsyncMock

from ninja.testing import TestAsyncClient


class BizziTestAsyncClient(TestAsyncClient):
    def _build_request(self, method: str, path: str, data: Dict, request_params: Any):
        request = super()._build_request(method, path, data, request_params)

        if "user" in request_params:
            mock = AsyncMock(return_value=request_params["user"])
        else:
            mock = AsyncMock(return_value=request.user)

        request.auser = mock

        return request
