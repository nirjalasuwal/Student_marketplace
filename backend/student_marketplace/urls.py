"""
URL configuration for student_marketplace project.
"""
from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

urlpatterns = [
    path("", include("App.urls")),
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
]

# Serve uploaded media files locally and on Render (when backed by local/persistent disk)
urlpatterns += [
    re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
]
