from django.db import models
from django.shortcuts import render, redirect
# Create your models here.
from django.contrib.auth import authenticate, login, logout 
from django.contrib.auth.models import User



class PayPalAccount(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="paypal_account"
    )

    paypal_merchant_id = models.CharField(
    max_length=255,
    unique=True,
    null=True,
    blank=True
    )

    paypal_email = models.EmailField(
        blank=True,
        null=True
    )

    is_connected = models.BooleanField(default=False)

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.user.username} - PayPal"

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class product(models.Model):

    seller = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="products",
        null=True,
        blank=True
    )

    name = models.CharField(max_length=100)

    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products"
    )
    
    location = models.CharField(max_length=100)
    image = models.ImageField(upload_to='images/')
    desc = models.TextField()
    price = models.IntegerField()

    def __str__(self):
        return self.name

    @property
    def is_sold(self):
        return self.orders.filter(status="Completed").exists()

    def get_seller_paypal_account(self):
        if not self.seller:
            return None
        try:
            account = self.seller.paypal_account
            if account.is_connected and account.paypal_merchant_id:
                return account
        except Exception:
            pass
        return None

    @property
    def seller_paypal_merchant_id(self):
        account = self.get_seller_paypal_account()
        return account.paypal_merchant_id if account else None


class Order(models.Model):

    buyer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="orders"
    )

    product = models.ForeignKey(
        product,
        on_delete=models.CASCADE,
        related_name="orders"
    )

    seller = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="sales"
    )

    amount = models.IntegerField()

    order_date = models.DateTimeField(
        auto_now_add=True
    )

    status = models.CharField(
        max_length=50,
        default="Pending"
    )

    def __str__(self):
        return f"Order #{self.id} - {self.product.name}"


class Payment(models.Model):

    order = models.OneToOneField(
        Order,
        on_delete=models.CASCADE,
        related_name="payment"
    )

    paypal_order_id = models.CharField(
        max_length=255,
        unique=True,
        null=True,
        blank=True
    )

    paypal_transaction_id = models.CharField(
        max_length=255,
        unique=True,
        null=True,
        blank=True
    )

    amount = models.IntegerField()

    status = models.CharField(
        max_length=50,
        default="Pending"
    )

    payment_date = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"Payment for Order #{self.order.id}"