from django.urls import path
from . import views
# app_name = 'App'
urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('signup/', views.signup_view, name='signup'),
    path('', views.index_view, name='index'),
    path('sell/', views.sell_view, name='sell'),
    path("paypal/test/", views.paypal_test, name="paypal_test"),
    path(
    'buy/<int:product_id>/',
    views.buy_product,
    name='buy_product'
    ),
    path(
    'search/',
    views.search_products,
    name='search_products'
),
    path(
        "paypal/connect/",
        views.connect_paypal,
        name="connect_paypal"
    ),
    path(
    "paypal/callback/",
    views.paypal_callback,
    name="paypal_callback"
    ),
    path('buy/<int:product_id>/checkout/', views.create_paypal_order, name='create_paypal_order'),
    path('paypal/return/', views.paypal_return, name='paypal_return'),
    path('paypal/cancel/', views.paypal_cancel, name='paypal_cancel'),
    path('profile/', views.profile_view, name='profile'),
    path('browse/', views.browse_all, name='browse_all'),
]