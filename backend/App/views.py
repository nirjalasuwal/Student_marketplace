from urllib.parse import urlencode
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth import authenticate, login, logout, models
from django.urls import reverse
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
import requests

from .models import product, Category, PayPalAccount, Order, Payment
from .paypal import (
    create_partner_referral,
    create_paypal_order as create_paypal_order_api,
    capture_paypal_order as capture_paypal_order_api,
)


# Create your views here.
def my_view(request):
    username = request.POST["username"]
    password = request.POST["password"]
    user = authenticate(request, username=username, password=password)
    if user is not None:
        login(request, user)
        print("User is authenticated and logged in.")
        
    else:
        print("Invalid login credentials.")
        # Return an 'invalid login' error message.
        ...
def logout_view(request):
    logout(request)
    return redirect('home')



def home_view(request):
    return render(request, 'index.html')


def login_view(request):
    if request.method == 'POST':
       form=AuthenticationForm(data=request.POST)
       if form.is_valid():
           user=form.get_user()
           login(request,user)
           return redirect('index')

       return render(request, 'login.html')
    else:
        form=AuthenticationForm() 
    return render(request, 'login.html', {'form': form}) 

def signup_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('index')
    else:
        form = UserCreationForm()
    return render(request, 'signup.html', {'form': form})



def index_view(request):
    products = (
        product.objects.exclude(orders__status="Completed")
        .select_related("category")
        .order_by("-id")
    )
    categories = [c.name for c in Category.objects.all().order_by("name")]

    return render(request, "index.html", {
        "products": products,
        "categories": categories,
    })


@login_required
def sell_view(request):
    paypal_connected = False

    try:
        paypal_account = request.user.paypal_account
        if (
            paypal_account.is_connected
            and paypal_account.paypal_merchant_id
        ):
            paypal_connected = True
    except PayPalAccount.DoesNotExist:
        pass

    if request.method == "POST":
        if not paypal_connected:
            messages.error(request, "You need to connect your PayPal account before you can list products.")
            return redirect("sell")

        name = request.POST.get("name", "").strip()
        category_id = request.POST.get("category")
        location = request.POST.get("location", "").strip()
        desc = request.POST.get("desc", "").strip()
        price_val = request.POST.get("price", "").strip()
        image = request.FILES.get("image")

        if not (name and category_id and location and price_val):
            messages.error(request, "Please fill in all required fields.")
            categories = Category.objects.all().order_by("name")
            return render(request, "sell.html", {
                "paypal_connected": paypal_connected,
                "categories": categories,
            })

        category = get_object_or_404(Category, id=category_id)

        try:
            price = int(price_val)
        except ValueError:
            messages.error(request, "Please enter a valid price.")
            categories = Category.objects.all().order_by("name")
            return render(request, "sell.html", {
                "paypal_connected": paypal_connected,
                "categories": categories,
            })

        new_product = product.objects.create(
            seller=request.user,
            name=name,
            category=category,
            location=location,
            desc=desc,
            price=price,
            image=image if image else None,
        )

        messages.success(request, f"Item '{new_product.name}' listed successfully!")
        return redirect("browse_all")

    categories = Category.objects.all().order_by("name")
    return render(
        request,
        "sell.html",
        {
            "paypal_connected": paypal_connected,
            "categories": categories,
        },
    )


def browse_all(request):
    selected_category = request.GET.get('category')

    if selected_category:
        selected_category_clean = selected_category.strip()

        # Category spelling corrections for filtering
        category_fixes = {
            'electronices': 'electronics',
            'electonics': 'electronics',
            'electronic': 'electronics',
        }

        normalized_selected = category_fixes.get(
            selected_category_clean.lower(),
            selected_category_clean.lower()
        )

        products = list(
            product.objects.exclude(orders__status="Completed")
            .filter(category__name__iexact=normalized_selected)
            .select_related('category')
            .order_by('name')
        )
    else:
        products = list(
            product.objects.exclude(orders__status="Completed")
            .select_related('category')
            .order_by('category__name', 'name')
        )

    categories = {}

    for item in products:
        display_category = item.category.name if item.category else "Uncategorized"

        if display_category not in categories:
            categories[display_category] = []

        categories[display_category].append(item)

    return render(request, 'browse.html', {
        'categories': categories,
        'selected_category': selected_category,
    })


def search_products(request):
    query = request.GET.get('q', '').strip()

    if query:
        products = (
            product.objects.exclude(orders__status="Completed")
            .filter(
                Q(name__icontains=query) |
                Q(category__name__icontains=query)
            )
            .select_related('category')
        )
    else:
        products = product.objects.none()

    return render(request, 'search.html', {
        'products': products,
        'query': query
    })

def buy_product(request, product_id):
    item = get_object_or_404(
        product.objects.select_related("category", "seller"),
        id=product_id
    )

    is_own_product = False
    if request.user.is_authenticated and item.seller == request.user:
        is_own_product = True

    is_sold = item.is_sold
    seller_has_paypal = bool(item.seller_paypal_merchant_id)

    return render(request, 'buy.html', {
        'product': item,
        'is_own_product': is_own_product,
        'is_sold': is_sold,
        'seller_has_paypal': seller_has_paypal,
    })


@login_required
def create_paypal_order(request, product_id):
    if request.method != "POST":
        return redirect("buy_product", product_id=product_id)

    item = get_object_or_404(
        product.objects.select_related("seller"),
        id=product_id
    )

    # 1. Product -> Seller
    seller = item.seller
    if not seller:
        messages.error(request, "This product has no registered seller.")
        return redirect("buy_product", product_id=item.id)

    # Buyer validation: buyer cannot purchase their own product
    if seller == request.user:
        messages.error(request, "You cannot purchase your own product.")
        return redirect("buy_product", product_id=item.id)

    # Check if already sold
    if item.is_sold:
        messages.error(request, "This item has already been purchased.")
        return redirect("buy_product", product_id=item.id)

    # 2. Seller -> Seller's PayPalAccount
    seller_paypal = item.get_seller_paypal_account()
    if not seller_paypal or not seller_paypal.paypal_merchant_id:
        messages.error(
            request,
            f"The seller ({seller.username}) has not connected their PayPal account yet. Checkout is currently unavailable."
        )
        return redirect("buy_product", product_id=item.id)

    # 3. Seller's PayPalAccount -> paypal_merchant_id
    seller_merchant_id = seller_paypal.paypal_merchant_id

    # Prevent duplicate pending orders for this buyer & product
    with transaction.atomic():
        order = Order.objects.filter(
            buyer=request.user,
            product=item,
            status="Pending"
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
            }
        )
        if payment.status == "Completed":
            messages.info(request, "This order has already been paid for.")
            return redirect("profile")

        payment.amount = item.price
        payment.save()

    # 4. paypal_merchant_id -> PayPal checkout payee
    idempotency_key = f"order_{order.id}_{payment.id}"
    return_url = request.build_absolute_uri(reverse("paypal_return"))
    cancel_url = request.build_absolute_uri(reverse("paypal_cancel"))

    print(
        f"[PayPal Checkout] Product: '{item.name}' (ID #{item.id}) | "
        f"Seller: {seller.username} | "
        f"Payee Merchant ID: {seller_merchant_id} | "
        f"Buyer: {request.user.username}"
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
    except Exception as e:
        messages.error(request, "Unable to initialize PayPal checkout. Please try again later.")
        return redirect("buy_product", product_id=item.id)

    paypal_order_id = paypal_data.get("id")
    if not paypal_order_id:
        messages.error(request, "PayPal order ID could not be generated.")
        return redirect("buy_product", product_id=item.id)

    payment.paypal_order_id = paypal_order_id
    payment.save()

    for link in paypal_data.get("links", []):
        if link.get("rel") == "approve":
            return redirect(link["href"])

    messages.error(request, "PayPal approval link not found.")
    return redirect("buy_product", product_id=item.id)



def _frontend_redirect(path, status=None, message=None, extra=None):
    """Redirect back to the configured decoupled frontend URL with optional alert params."""
    base = settings.FRONTEND_URL.rstrip("/")
    params = {}
    if status:
        params["alert_type"] = status
    if message:
        params["alert_msg"] = message
    if extra:
        params.update(extra)
    query = f"?{urlencode(params)}" if params else ""
    return redirect(f"{base}{path}{query}")


def paypal_return(request):
    is_frontend = request.GET.get("frontend") == "1"
    if not request.user.is_authenticated:
        if is_frontend:
            return _frontend_redirect("/login.html", "error", "Please log in to complete your PayPal checkout.")
        return redirect(f"{reverse('login')}?next={request.get_full_path()}")
    token = request.GET.get("token")
    if not token:
        msg = "PayPal order token missing."
        if is_frontend:
            return _frontend_redirect("/browse.html", "error", msg)
        messages.error(request, msg)
        return redirect("browse_all")

    payment = Payment.objects.select_related(
        "order", "order__buyer", "order__seller", "order__product"
    ).filter(paypal_order_id=token).first()

    if not payment:
        msg = "Payment record not found for this transaction."
        if is_frontend:
            return _frontend_redirect("/browse.html", "error", msg)
        messages.error(request, msg)
        return redirect("browse_all")

    # Verify authenticated buyer owns the Django Payment
    if payment.order.buyer != request.user:
        msg = "You are not authorized to complete this payment."
        if is_frontend:
            return _frontend_redirect("/browse.html", "error", msg)
        messages.error(request, msg)
        return redirect("browse_all")

    # Prevent duplicate captures
    if payment.status == "Completed" and payment.order.status == "Completed":
        msg = "This payment has already been completed."
        if is_frontend:
            return _frontend_redirect("/profile.html", "info", msg)
        messages.info(request, msg)
        return redirect("profile")

    idempotency_key = f"capture_{payment.id}_{token}"
    try:
        capture_data = capture_paypal_order_api(token, idempotency_key=idempotency_key)
    except Exception as e:
        msg = "Failed to capture payment with PayPal. Please try again."
        if is_frontend:
            return _frontend_redirect("/buy.html", "error", msg, {"id": payment.order.product.id})
        messages.error(request, msg)
        return redirect("buy_product", product_id=payment.order.product.id)

    capture_status = capture_data.get("status")
    transaction_id = None
    try:
        captures = capture_data.get("purchase_units", [])[0].get("payments", {}).get("captures", [])
        if captures:
            transaction_id = captures[0].get("id")
            if not capture_status:
                capture_status = captures[0].get("status")
    except (IndexError, AttributeError, KeyError):
        pass

    if capture_status == "COMPLETED" or transaction_id:
        with transaction.atomic():
            payment.status = "Completed"
            payment.paypal_transaction_id = transaction_id or token
            payment.save()
            order = payment.order
            order.status = "Completed"
            order.save()

        msg = f"Payment successful! You have purchased '{order.product.name}'."
        if is_frontend:
            return _frontend_redirect("/profile.html", "success", msg)
        messages.success(request, msg)
        return redirect("profile")
    else:
        payment.status = "Failed"
        payment.save()
        payment.order.status = "Failed"
        payment.order.save()
        msg = "PayPal could not capture the payment."
        if is_frontend:
            return _frontend_redirect("/buy.html", "error", msg, {"id": payment.order.product.id})
        messages.error(request, msg)
        return redirect("buy_product", product_id=payment.order.product.id)


def paypal_cancel(request):
    is_frontend = request.GET.get("frontend") == "1"
    if not request.user.is_authenticated:
        if is_frontend:
            return _frontend_redirect("/login.html", "error", "Please log in to view your order status.")
        return redirect(f"{reverse('login')}?next={request.get_full_path()}")
    token = request.GET.get("token")
    if token:
        payment = Payment.objects.select_related(
            "order", "order__buyer", "order__product"
        ).filter(paypal_order_id=token).first()
        if payment:
            # Verify the payment belongs to the logged-in buyer before changing status
            if payment.order.buyer == request.user and payment.status == "Pending":
                payment.status = "Cancelled"
                payment.save()
                payment.order.status = "Cancelled"
                payment.order.save()
                msg = "Your payment was cancelled."
                if is_frontend:
                    return _frontend_redirect("/buy.html", "info", msg, {"id": payment.order.product.id})
                messages.info(request, msg)
                return redirect("buy_product", product_id=payment.order.product.id)
            elif payment.order.buyer == request.user:
                msg = "Payment cancellation received."
                if is_frontend:
                    return _frontend_redirect("/buy.html", "info", msg, {"id": payment.order.product.id})
                messages.info(request, msg)
                return redirect("buy_product", product_id=payment.order.product.id)

    msg = "Payment was cancelled."
    if is_frontend:
        return _frontend_redirect("/browse.html", "info", msg)
    messages.info(request, msg)
    return redirect("browse_all")


@login_required
def profile_view(request):
    paypal_account = None
    try:
        paypal_account = request.user.paypal_account
    except PayPalAccount.DoesNotExist:
        pass

    my_purchases = Order.objects.filter(
        buyer=request.user
    ).select_related("product", "seller", "payment").order_by("-order_date")

    my_sales = Order.objects.filter(
        seller=request.user
    ).select_related("product", "buyer", "payment").order_by("-order_date")

    return render(request, "profile.html", {
        "paypal_account": paypal_account,
        "my_purchases": my_purchases,
        "my_sales": my_sales,
    })


@login_required
def connect_paypal(request):

    # Where should the user return after onboarding?
    next_url = request.GET.get("next", "/")

    # Save it in the session
    request.session["paypal_next_url"] = next_url

    return_url = request.build_absolute_uri(
        reverse("paypal_callback")
    )

    referral_data = create_partner_referral(return_url)

    for link in referral_data.get("links", []):
        if link.get("rel") == "action_url":
            return redirect(link["href"])

    messages.error(
        request,
        "Could not create PayPal onboarding link."
    )

    return redirect(next_url)
def paypal_callback(request):
    is_frontend = request.session.pop("paypal_frontend", False)
    if not request.user.is_authenticated:
        return _frontend_redirect("/login.html", "error", "Your session expired. Please log in and reconnect PayPal.")
    merchant_id = request.GET.get("merchantIdInPayPal")

    if not merchant_id:
        msg = "PayPal merchant ID was not received."
        next_url = request.session.get("paypal_next_url", "/profile.html" if is_frontend else "/")
        if is_frontend:
            return _frontend_redirect(next_url, "error", msg)
        messages.error(request, msg)
        return redirect(next_url)

    PayPalAccount.objects.update_or_create(
        user=request.user,
        defaults={
            "paypal_merchant_id": merchant_id,
            "is_connected": True,
        }
    )

    msg = "PayPal connected successfully! You can now list your product."
    next_url = request.session.pop(
        "paypal_next_url",
        "/profile.html" if is_frontend else "/"
    )

    if is_frontend:
        return _frontend_redirect(next_url, "success", msg)

    # Success notification
    messages.success(request, msg)

    return redirect(next_url)

