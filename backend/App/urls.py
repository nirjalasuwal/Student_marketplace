from django.urls import path
from . import api_views, views

urlpatterns = [
    # Existing Django template & PayPal callback routes
    path("login/", views.login_view, name="login"),
    path("signup/", views.signup_view, name="signup"),
    path("", views.index_view, name="index"),
    path("sell/", views.sell_view, name="sell"),
    path("buy/<int:product_id>/", views.buy_product, name="buy_product"),
    path("search/", views.search_products, name="search_products"),
    path("paypal/connect/", views.connect_paypal, name="connect_paypal"),
    path("paypal/callback/", views.paypal_callback, name="paypal_callback"),
    path("buy/<int:product_id>/checkout/", views.create_paypal_order, name="create_paypal_order"),
    path("paypal/return/", views.paypal_return, name="paypal_return"),
    path("paypal/cancel/", views.paypal_cancel, name="paypal_cancel"),
    path("profile/", views.profile_view, name="profile"),
    path("browse/", views.browse_all, name="browse_all"),

    # Decoupled JSON API routes for standalone frontend
    path("api/health/", api_views.health_check, name="api_health"),
    path("api/auth/csrf/", api_views.csrf_token_view, name="api_csrf"),
    path("api/auth/me/", api_views.auth_me_view, name="api_auth_me"),
    path("api/auth/login/", api_views.api_login_view, name="api_login"),
    path("api/auth/signup/", api_views.api_signup_view, name="api_signup"),
    path("api/auth/logout/", api_views.api_logout_view, name="api_logout"),
    path("api/categories/", api_views.api_categories_view, name="api_categories"),
    path("api/products/", api_views.api_products_view, name="api_products"),
    path("api/products/search/", api_views.api_search_products_view, name="api_search_products"),
    path("api/products/create/", api_views.api_create_product_view, name="api_create_product"),
    path("api/products/<int:product_id>/", api_views.api_product_detail_view, name="api_product_detail"),
    path("api/profile/", api_views.api_profile_view, name="api_profile"),
    path("api/paypal/connect/", api_views.api_connect_paypal_view, name="api_connect_paypal"),
    path("api/paypal/orders/<int:product_id>/create/", api_views.api_create_paypal_order_view, name="api_create_paypal_order"),
]
