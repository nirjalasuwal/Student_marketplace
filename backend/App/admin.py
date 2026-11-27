from django.contrib import admin
from .models import product, Category, PayPalAccount, Order, Payment

admin.site.register(Category)
admin.site.register(product)
admin.site.register(PayPalAccount)
admin.site.register(Order)
admin.site.register(Payment)