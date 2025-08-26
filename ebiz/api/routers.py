from ninja import NinjaAPI, Redoc

from ebiz.api.contacts import router as contacts_router
from ebiz.api.csrf import router as csrf_router
from ebiz.api.profiles import router as profiles_router
from ebiz.api.profile_links import router as profile_links_router

profiles_router.add_router("{slug}/links/", profile_links_router)

api = NinjaAPI(docs=Redoc(), docs_url="/docs/", csrf=True)
api.add_router("profiles/", profiles_router)
api.add_router("contacts/", contacts_router)
api.add_router("", csrf_router)
