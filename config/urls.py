from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from django.views.static import serve

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("pages.urls", namespace="pages")),
    path("appeals/", include("appeals.urls", namespace="appeals")),
]

# Local-only media URLs. Applicant uploads require an authenticated admin.
if settings.DEBUG:
    urlpatterns += [
        path("media/appeals/<path:path>", admin.site.admin_view(serve),
             {"document_root": settings.MEDIA_ROOT / "appeals"}),
        path("media/directions/<path:path>", serve,
             {"document_root": settings.MEDIA_ROOT / "directions"}),
        path("media/docs/<path:path>", serve,
             {"document_root": settings.MEDIA_ROOT / "docs"}),
    ]
