from django.urls import path

from . import views

urlpatterns = [
    path("", views.api_root, name="api-root"),
    path("auth/register/", views.register, name="auth-register"),
    path("auth/login/", views.LoginView.as_view(), name="auth-login"),
    path("categories/", views.category_list, name="category-list"),
    path("categories/<int:pk>/", views.category_detail, name="category-detail"),
    path("expenses/", views.expense_list, name="expense-list"),
    path("expenses/summary/", views.expense_summary, name="expense-summary"),
    path("expenses/export/", views.expense_export, name="expense-export"),
    path("expenses/<int:pk>/", views.expense_detail, name="expense-detail"),
]
