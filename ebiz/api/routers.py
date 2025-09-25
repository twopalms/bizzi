from ninja import NinjaAPI, Redoc

from bizzi.auth import REQUIRE_ACCOUNT
from ebiz.api.cards import router as cards_router
from ebiz.api.card_links import router as card_links_router
from ebiz.api.contacts import router as contacts_router
from ebiz.api.csrf import router as csrf_router

cards_router.add_router("{card_uuid}/links/", card_links_router)

# NOTE: By default all endpoints require a user account. Endpoints that explicitly allow anonymous
#       requests must be defined as needed using ALLOW_ANONYMOUS
api = NinjaAPI(docs=Redoc(), docs_url="/docs/", csrf=True, auth=REQUIRE_ACCOUNT)
api.add_router("cards/", cards_router)
api.add_router("contacts/", contacts_router)
api.add_router("", csrf_router)
