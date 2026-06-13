import csv
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.db.models import Q
from django.http import HttpResponse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import Category, Expense
from .serializers import (
    CategorySerializer,
    ExpenseSerializer,
    RegisterSerializer,
)
from .services import budgets, currency


@api_view(["GET"])
@permission_classes([AllowAny])
def api_root(request):
    """Public index of available endpoints (so the base URL isn't a bare 404)."""
    build = request.build_absolute_uri
    return Response(
        {
            "auth": {
                "register": build("/api/auth/register/"),
                "login": build("/api/auth/login/"),
            },
            "categories": build("/api/categories/"),
            "expenses": build("/api/expenses/"),
            "expense_summary": build("/api/expenses/summary/"),
            "expense_export": build("/api/expenses/export/"),
            "note": "All endpoints except auth require 'Authorization: Token <key>'.",
        }
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def register(request):
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = serializer.save()
    token, _ = Token.objects.get_or_create(user=user)
    return Response(
        {"token": token.key, "user": serializer.data},
        status=status.HTTP_201_CREATED,
    )


class LoginView(ObtainAuthToken):
    """POST {username, password} -> {token, user_id, username}."""

    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {"token": token.key, "user_id": user.pk, "username": user.username}
        )


@api_view(["GET", "POST"])
def category_list(request):
    if request.method == "GET":
        categories = Category.objects.filter(owner=request.user)
        serializer = CategorySerializer(categories, many=True)
        return Response(serializer.data)

    serializer = CategorySerializer(data=request.data, context={"request": request})
    serializer.is_valid(raise_exception=True)
    serializer.save(owner=request.user)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(["GET", "PUT", "PATCH", "DELETE"])
def category_detail(request, pk):
    try:
        category = Category.objects.get(pk=pk, owner=request.user)
    except Category.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)

    if request.method == "GET":
        return Response(CategorySerializer(category).data)

    if request.method in ("PUT", "PATCH"):
        serializer = CategorySerializer(
            category,
            data=request.data,
            partial=(request.method == "PATCH"),
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    category.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


ALLOWED_ORDERING = {"date", "-date", "amount", "-amount", "title", "-title"}


def _csv_safe(value) -> str:
    """Neutralise spreadsheet formula injection in exported CSV cells."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@"):
        return "'" + text
    return text


def _filtered_expenses(request):
    """Build the owner-scoped expense queryset from query params.

    Shared by the list and CSV export endpoints. Raises ``ValidationError``
    (HTTP 400) on malformed parameters.
    """
    expenses = Expense.objects.filter(owner=request.user).select_related("category")
    params = request.query_params

    start_date = params.get("start_date")
    end_date = params.get("end_date")
    if start_date:
        expenses = expenses.filter(date__gte=start_date)
    if end_date:
        expenses = expenses.filter(date__lte=end_date)

    search = params.get("search")
    if search:
        expenses = expenses.filter(
            Q(title__icontains=search) | Q(notes__icontains=search)
        )

    category = params.get("category")
    if category:
        if not category.isdigit():
            raise ValidationError({"category": "Must be a category id (integer)."})
        expenses = expenses.filter(category_id=int(category))

    currency_code = params.get("currency")
    if currency_code:
        expenses = expenses.filter(currency=currency_code.upper())

    for bound, lookup in (("min_amount", "amount__gte"), ("max_amount", "amount__lte")):
        raw = params.get(bound)
        if raw:
            try:
                value = Decimal(raw)
            except (InvalidOperation, TypeError):
                raise ValidationError({bound: "Must be a valid number."})
            expenses = expenses.filter(**{lookup: value})

    ordering = params.get("ordering")
    if ordering:
        if ordering not in ALLOWED_ORDERING:
            raise ValidationError(
                {"ordering": f"Allowed values: {sorted(ALLOWED_ORDERING)}"}
            )
        expenses = expenses.order_by(ordering)
    else:
        expenses = expenses.order_by("-date")

    return expenses


@api_view(["GET", "POST"])
def expense_list(request):
    if request.method == "GET":
        expenses = _filtered_expenses(request)
        serializer = ExpenseSerializer(expenses, many=True)
        return Response(serializer.data)

    serializer = ExpenseSerializer(data=request.data, context={"request": request})
    serializer.is_valid(raise_exception=True)
    expense = serializer.save(owner=request.user)
    budgets.schedule_budget_check(expense.id)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(["GET"])
def expense_export(request):
    """Export the user's (optionally filtered) expenses as a CSV download."""
    expenses = _filtered_expenses(request)

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="expenses.csv"'

    writer = csv.writer(response)
    writer.writerow(
        ["id", "title", "amount", "currency", "category", "date", "notes"]
    )
    for exp in expenses:
        writer.writerow(
            [
                exp.id,
                _csv_safe(exp.title),
                exp.amount,
                exp.currency,
                _csv_safe(exp.category.name),
                exp.date.isoformat(),
                _csv_safe(exp.notes),
            ]
        )
    return response


@api_view(["GET", "PUT", "PATCH", "DELETE"])
def expense_detail(request, pk):
    try:
        expense = Expense.objects.get(pk=pk, owner=request.user)
    except Expense.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)

    if request.method == "GET":
        serializer = ExpenseSerializer(expense)
        return Response(serializer.data)

    if request.method in ("PUT", "PATCH"):
        serializer = ExpenseSerializer(
            expense,
            data=request.data,
            partial=(request.method == "PATCH"),
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        expense = serializer.save()
        budgets.schedule_budget_check(expense.id)
        return Response(serializer.data)

    expense.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET"])
def expense_summary(request):
    """Total spent per category, converted to BASE_CURRENCY."""
    expenses = Expense.objects.filter(owner=request.user).select_related("category")

    try:
        rates = currency.get_rates()
        rates_ok = True
    except currency.RateUnavailable:
        rates = {"base": settings.BASE_CURRENCY, "rates": {}, "as_of": None}
        rates_ok = False

    buckets: dict[str, dict] = {}
    for exp in expenses:
        name = exp.category.name
        bucket = buckets.setdefault(
            name, {"category": name, "total": Decimal("0"), "by_currency": {}}
        )

        if rates_ok:
            try:
                converted, rate = currency.convert(exp.amount, exp.currency, rates)
            except currency.RateUnavailable:
                converted, rate = Decimal(str(exp.amount)), None
        else:
            converted, rate = Decimal(str(exp.amount)), None

        bucket["total"] += converted
        cur = bucket["by_currency"].setdefault(
            exp.currency,
            {
                "currency": exp.currency,
                "original_total": Decimal("0"),
                "converted_total": Decimal("0"),
                "rate": str(rate) if rate is not None else None,
            },
        )
        cur["original_total"] += Decimal(str(exp.amount))
        cur["converted_total"] += converted

    categories = []
    for bucket in sorted(buckets.values(), key=lambda b: b["category"]):
        breakdown = [
            {
                "currency": c["currency"],
                "original_total": f"{c['original_total']:.2f}",
                "converted_total": f"{c['converted_total']:.2f}",
                "rate": c["rate"],
            }
            for c in bucket["by_currency"].values()
        ]
        entry = {
            "category": bucket["category"],
            "total": f"{bucket['total']:.2f}",
            "breakdown": breakdown,
        }
        # Convenience: surface a single rate when the category is single-currency.
        if len(breakdown) == 1:
            entry["rate"] = breakdown[0]["rate"]
        categories.append(entry)

    return Response(
        {
            "base_currency": settings.BASE_CURRENCY,
            "as_of": rates["as_of"],
            "rates_available": rates_ok,
            "categories": categories,
        }
    )
