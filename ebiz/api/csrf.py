from django.http import JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from ninja import Router

from bizzi.auth import ALLOW_ANONYMOUS

router = Router(tags=["CSRF"])


@router.get("/csrf", auth=ALLOW_ANONYMOUS)
@ensure_csrf_cookie
def get_csrf_token(request):
    return JsonResponse({"details": "CSRF cookie set"})
