"""
URL configuration for bizzi project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import include, path
from ebiz.api.routers import api
from bizzi.google import login_by_token

urlpatterns = [
    path("accounts/google/login/token-v2/", login_by_token, name="google_login_by_token_v2"),
    path("accounts/", include("allauth.urls")),
    path("auth/", include("allauth.headless.urls")),
    path("admin/", admin.site.urls),
    path("", api.urls),
]
