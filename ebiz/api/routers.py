from ninja import NinjaAPI, Redoc, Router

from ebiz.api.contacts import router as contacts_router
from ebiz.api.profiles import router as profiles_router
#
# profiles_router.add_router("{slug}/contacts/", contacts_router)

# router = Router()
# router.add_router("profiles/", profiles_router)

api = NinjaAPI(docs=Redoc(), docs_url="/docs/")
api.add_router("profiles/", profiles_router)
api.add_router("contacts/", contacts_router)
