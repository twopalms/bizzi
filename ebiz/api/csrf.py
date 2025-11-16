from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
from ninja import Router

from bizzi.auth import ALLOW_ANONYMOUS

router = Router(tags=["CSRF"])


@router.post("/csrf", auth=ALLOW_ANONYMOUS)
@ensure_csrf_cookie
@csrf_exempt
def get_csrf_token(request):
    return HttpResponse()
