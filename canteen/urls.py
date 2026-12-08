from django.contrib import admin
from django.urls import path, include
from django.views.static import serve
from django.conf import settings
import os

urlpatterns = [
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),
    path("", include("menu.urls")),
]
