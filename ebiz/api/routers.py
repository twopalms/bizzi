from ninja import NinjaAPI, Redoc

from ebiz.api.cards import router as cards_router
from ebiz.api.card_links import router as card_links_router
from ebiz.api.contacts import router as contacts_router
from ebiz.api.csrf import router as csrf_router

cards_router.add_router("{card_uuid}/links/", card_links_router)

api = NinjaAPI(docs=Redoc(), docs_url="/docs/", csrf=True)
api.add_router("cards/", cards_router)
api.add_router("contacts/", contacts_router)
api.add_router("", csrf_router)
