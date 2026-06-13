"""Top-level URL configuration for the Expense Tracker project."""
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("expenses.urls")),
    path("", RedirectView.as_view(url="/api/", permanent=False)),
]
