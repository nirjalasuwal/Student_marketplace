import json
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.db import connection, transaction
from django.db.models import Q
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .models import Category, Order, PayPalAccount, Payment, product
from .paypal import (
    create_partner_referral,
    create_paypal_order as create_paypal_order_api,
)


def _parse_json_body(request):
    """Parse JSON request body, falling back to POST form data if non-JSON."""
    if request.content_type and "application/json" in request.content_type:
        if not request.body:
            return {}
        try:
            return json.loads(request.body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None
    return request.POST


def _serialize_product(request, item):
    image_url = None
    if item.image:
        try:
            image_url = request.build_absolute_uri(item.image.url)
        except Exception:
            image_url = None

    return {
        "id": item.id,
        "name": item.name,
        "category": item.category.name if item.category else "Uncategorized",
        "category_id": item.category_id,
        "location": item.location,
        "desc": item.desc,
        "price": item.price,
        "image_url": image_url,
        "seller_username": item.seller.username if item.seller else "Student Seller",
        "seller_paypal_verified": bool(item.seller_paypal_merchant_id),
        "is_sold": item.is_sold,
    }


def _get_user_paypal_info(user):
    if not user or not user.is_authenticated:
        return False, None
    try:
        paypal_account = user.paypal_account
        is_connected = bool(
            paypal_account.is_connected and paypal_account.paypal_merchant_id
        )
        return is_connected, paypal_account.paypal_merchant_id
    except PayPalAccount.DoesNotExist:
        return False, None


def _serialize_order(request, order, is_sale=False):
    prod = order.product
    image_url = None
    if prod and prod.image:
        try:
            image_url = request.build_absolute_uri(prod.image.url)
        except Exception:
            image_url = None

    try:
        payment_status = order.payment.status
    except Exception:
        payment_status = "Pending"

    return {
        "id": order.id,
        "product": {
            "id": prod.id,
            "name": prod.name,
            "category": prod.category.name if prod.category else None,
            "image_url": image_url,
        },
        "counterparty_username": order.buyer.username if is_sale else order.seller.username,
        "amount": order.amount,
        "order_date": order.order_date.strftime("%b %d, %Y"),
        "status": order.status,
        "payment_status": payment_status,
    }


@require_GET
def health_check(request):
    """Verify application and PostgreSQL database connectivity."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        return JsonResponse({"status": "ok", "database": "connected"})
    except Exception as exc:
        return JsonResponse(
            {"status": "error", "database": "disconnected", "detail": str(exc)},
            status=500,
        )


@require_GET
@ensure_csrf_cookie
def csrf_token_view(request):
    """Ensure CSRF cookie is set and return token for cross-origin SPA requests."""
    return JsonResponse({"csrfToken": get_token(request)})


@require_GET
def auth_me_view(request):
    """Return current authenticated user state and PayPal connection status."""
    if not request.user.is_authenticated:
        return JsonResponse({"authenticated": False, "user": None})

    paypal_connected, merchant_id = _get_user_paypal_info(request.user)
    return JsonResponse(
        {
            "authenticated": True,
            "user": {
                "id": request.user.id,
                "username": request.user.username,
                "email": request.user.email,
                "paypal_connected": paypal_connected,
                "paypal_merchant_id": merchant_id,
            },
        }
    )


@require_POST
def api_login_view(request):
    """Authenticate a user using Django session cookies."""
    data = _parse_json_body(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)

    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    remember = bool(data.get("remember"))

    if not username or not password:
        return JsonResponse(
            {"error": "Username and password are required."}, status=400
        )

    user = authenticate(request, username=username, password=password)
    if user is None:
        return JsonResponse({"error": "Invalid credentials"}, status=401)

    login(request, user)
    if remember:
        request.session.set_expiry(60 * 60 * 24 * 30)
    else:
        request.session.set_expiry(0)

    paypal_connected, merchant_id = _get_user_paypal_info(user)
    return JsonResponse(
        {
            "message": "Logged in successfully.",
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "paypal_connected": paypal_connected,
                "paypal_merchant_id": merchant_id,
            },
        }
    )


@require_POST
def api_signup_view(request):
    """Register a new user preserving existing accounts/views.py validation."""
    data = _parse_json_body(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)

    username = (data.get("username") or data.get("Username") or "").strip()
    email = (data.get("email") or "").strip()
    password1 = data.get("password1") or ""
    password2 = data.get("password2") or ""

    if not username or not email or not password1 or not password2:
        return JsonResponse({"error": "All fields are required."}, status=400)

    if password1 != password2:
        return JsonResponse({"error": "Password not matching"}, status=400)

    if User.objects.filter(username=username).exists():
        return JsonResponse({"error": "Username already exists"}, status=400)

    if User.objects.filter(email=email).exists():
        return JsonResponse({"error": "Email already exists"}, status=400)

    user = User.objects.create_user(
        username=username,
        password=password1,
        email=email,
    )

    return JsonResponse(
        {
            "message": "Account created successfully. Please log in.",
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
            },
        },
        status=201,
    )


@require_POST
def api_logout_view(request):
    """Log out the current user and clear session."""
    logout(request)
    return JsonResponse({"message": "Logged out successfully."})


@require_GET
def api_categories_view(request):
    """Return all product categories ordered alphabetically."""
    categories = [
        {"id": c.id, "name": c.name}
        for c in Category.objects.all().order_by("name")
    ]
    return JsonResponse({"categories": categories})


@require_GET
def api_products_view(request):
    """Return unsold products, optionally filtered or grouped by category."""
    selected_category = request.GET.get("category")
    grouped = request.GET.get("grouped") in ("1", "true", "yes")

    base_qs = product.objects.exclude(orders__status="Completed").select_related(
        "category", "seller"
    )

    if selected_category:
        selected_clean = selected_category.strip()
        category_fixes = {
            "electronices": "electronics",
            "electonics": "electronics",
            "electronic": "electronics",
        }
        normalized = category_fixes.get(
            selected_clean.lower(), selected_clean.lower()
        )
        items = list(
            base_qs.filter(category__name__iexact=normalized).order_by("name")
        )
    elif grouped:
        items = list(base_qs.order_by("category__name", "name"))
    else:
        items = list(base_qs.order_by("-id"))

    serialized = [_serialize_product(request, item) for item in items]

    payload = {
        "products": serialized,
        "selected_category": selected_category,
    }

    if grouped:
        categories_map = {}
        for item_data in serialized:
            cat_name = item_data["category"]
            categories_map.setdefault(cat_name, []).append(item_data)
        payload["categories"] = categories_map

    return JsonResponse(payload)


@require_GET
def api_search_products_view(request):
    """Search unsold products by name or category."""
    query = request.GET.get("q", "").strip()
    if query:
        items = (
            product.objects.exclude(orders__status="Completed")
            .filter(Q(name__icontains=query) | Q(category__name__icontains=query))
            .select_related("category", "seller")
        )
    else:
        items = product.objects.none()

    return JsonResponse(
        {
            "query": query,
            "products": [_serialize_product(request, item) for item in items],
        }
    )


@require_GET
def api_product_detail_view(request, product_id):
    """Return single product details and checkout eligibility flags."""
    item = get_object_or_404(
        product.objects.select_related("category", "seller"),
        id=product_id,
    )
    is_own_product = bool(
        request.user.is_authenticated and item.seller == request.user
    )
    return JsonResponse(
        {
            "product": _serialize_product(request, item),
            "is_own_product": is_own_product,
            "is_sold": item.is_sold,
            "seller_has_paypal": bool(item.seller_paypal_merchant_id),
        }
    )


@require_POST
def api_create_product_view(request):
    """Create a new product listing for an authenticated seller with PayPal connected."""
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Authentication required."}, status=401)

    paypal_connected, _ = _get_user_paypal_info(request.user)
    if not paypal_connected:
        return JsonResponse(
            {
                "error": "You need to connect your PayPal account before you can list products."
            },
            status=403,
        )

    name = (request.POST.get("name") or "").strip()
    category_id = request.POST.get("category")
    location = (request.POST.get("location") or "").strip()
    desc = (request.POST.get("desc") or "").strip()
    price_val = (request.POST.get("price") or "").strip()
    image = request.FILES.get("image")

    if not (name and category_id and location and price_val):
        return JsonResponse(
            {"error": "Please fill in all required fields."}, status=400
        )

    category = get_object_or_404(Category, id=category_id)

    try:
        price = int(price_val)
        if price < 0:
            raise ValueError("Negative price")
    except ValueError:
        return JsonResponse({"error": "Please enter a valid price."}, status=400)

    new_product = product.objects.create(
        seller=request.user,
        name=name,
        category=category,
        location=location,
        desc=desc,
        price=price,
        image=image if image else None,
    )

    return JsonResponse(
        {
            "message": f"Item '{new_product.name}' listed successfully!",
            "product": _serialize_product(request, new_product),
        },
        status=201,
    )


@require_GET
def api_profile_view(request):
    """Return profile info, PayPal status, purchases, and sales for logged-in user."""
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Authentication required."}, status=401)

    paypal_connected, merchant_id = _get_user_paypal_info(request.user)

    my_purchases = (
        Order.objects.filter(buyer=request.user)
        .select_related("product", "product__category", "seller", "payment")
        .order_by("-order_date")
    )
    my_sales = (
        Order.objects.filter(seller=request.user)
        .select_related("product", "product__category", "buyer", "payment")
        .order_by("-order_date")
    )

    return JsonResponse(
        {
            "user": {
                "username": request.user.username,
                "email": request.user.email,
            },
            "paypal_account": {
                "is_connected": paypal_connected,
                "paypal_merchant_id": merchant_id,
            },
            "my_purchases": [
                _serialize_order(request, order, is_sale=False)
                for order in my_purchases
            ],
            "my_sales": [
                _serialize_order(request, sale, is_sale=True)
                for sale in my_sales
            ],
        }
    )


@require_http_methods(["GET", "POST"])
def api_connect_paypal_view(request):
    """Create PayPal Partner Referral onboarding link and return action_url."""
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Authentication required."}, status=401)

    next_path = request.GET.get("next", "/profile.html")
    if not next_path.startswith("/") or next_path.startswith("//"):
        next_path = "/profile.html"

    request.session["paypal_next_url"] = next_path
    request.session["paypal_frontend"] = True

    return_url = request.build_absolute_uri(reverse("paypal_callback"))

    try:
        referral_data = create_partner_referral(return_url)
    except Exception:
        return JsonResponse(
            {"error": "Could not create PayPal onboarding link."}, status=502
        )

    for link in referral_data.get("links", []):
        if link.get("rel") == "action_url":
            return JsonResponse({"action_url": link["href"]})

    return JsonResponse(
        {"error": "Could not create PayPal onboarding link."}, status=502
    )


@require_POST
def api_create_paypal_order_view(request, product_id):
    """Create pending Order & Payment and return PayPal approval URL."""
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Authentication required."}, status=401)

    item = get_object_or_404(
        product.objects.select_related("seller"),
        id=product_id,
    )

    seller = item.seller
    if not seller:
        return JsonResponse(
            {"error": "This product has no registered seller."}, status=400
        )

    if seller == request.user:
        return JsonResponse(
            {"error": "You cannot purchase your own product."}, status=400
        )

    if item.is_sold:
        return JsonResponse(
            {"error": "This item has already been purchased."}, status=400
        )

    seller_paypal = item.get_seller_paypal_account()
    if not seller_paypal or not seller_paypal.paypal_merchant_id:
        return JsonResponse(
            {
                "error": f"The seller ({seller.username}) has not connected their PayPal account yet. Checkout is currently unavailable."
            },
            status=400,
        )

    seller_merchant_id = seller_paypal.paypal_merchant_id

    with transaction.atomic():
        order = Order.objects.filter(
            buyer=request.user,
            product=item,
            status="Pending",
        ).first()

        if not order:
            order = Order.objects.create(
                buyer=request.user,
                seller=seller,
                product=item,
                amount=item.price,
                status="Pending",
            )
        else:
            order.seller = seller
            order.amount = item.price
            order.save()

        payment, _ = Payment.objects.get_or_create(
            order=order,
            defaults={
                "amount": item.price,
                "status": "Pending",
            },
        )
        if payment.status == "Completed":
            return JsonResponse(
                {"error": "This order has already been paid for."}, status=400
            )

        payment.amount = item.price
        payment.save()

    idempotency_key = f"order_{order.id}_{payment.id}"
    return_url = (
        request.build_absolute_uri(reverse("paypal_return"))
        + "?"
        + urlencode({"frontend": "1"})
    )
    cancel_url = (
        request.build_absolute_uri(reverse("paypal_cancel"))
        + "?"
        + urlencode({"frontend": "1"})
    )

    try:
        paypal_data = create_paypal_order_api(
            npr_amount=item.price,
            seller_merchant_id=seller_merchant_id,
            return_url=return_url,
            cancel_url=cancel_url,
            description=f"Order #{order.id} - {item.name}",
            idempotency_key=idempotency_key,
        )
    except Exception:
        return JsonResponse(
            {"error": "Unable to initialize PayPal checkout. Please try again later."},
            status=502,
        )

    paypal_order_id = paypal_data.get("id")
    if not paypal_order_id:
        return JsonResponse(
            {"error": "PayPal order ID could not be generated."}, status=502
        )

    payment.paypal_order_id = paypal_order_id
    payment.save()

    for link in paypal_data.get("links", []):
        if link.get("rel") == "approve":
            return JsonResponse(
                {"approve_url": link["href"], "order_id": order.id}
            )

    return JsonResponse(
        {"error": "PayPal approval link not found."}, status=502
    )
