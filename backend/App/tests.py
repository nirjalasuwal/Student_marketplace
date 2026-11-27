from unittest.mock import patch
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from App.models import product, Category, PayPalAccount, Order, Payment


class MarketplaceFlowTests(TestCase):
    def setUp(self):
        self.client = Client()

        # Seller 1 (with connected PayPal)
        self.seller = User.objects.create_user(
            username="seller_student",
            password="password123",
            email="seller@example.com"
        )
        self.seller_paypal = PayPalAccount.objects.create(
            user=self.seller,
            paypal_merchant_id="MERCHANT_SELLER_123",
            is_connected=True
        )

        # Seller 2 (without connected PayPal)
        self.unconnected_seller = User.objects.create_user(
            username="unconnected_student",
            password="password123",
            email="unconnected@example.com"
        )

        # Buyer
        self.buyer = User.objects.create_user(
            username="buyer_student",
            password="password123",
            email="buyer@example.com"
        )

        # Category
        self.category = Category.objects.create(name="Books")

        # Product by seller 1
        self.product_a = product.objects.create(
            seller=self.seller,
            name="Data Structures Book",
            category=self.category,
            location="Campus Library",
            desc="Good condition book",
            price=500
        )

        # Product by seller 2 (no PayPal)
        self.product_b = product.objects.create(
            seller=self.unconnected_seller,
            name="Calculator",
            category=self.category,
            location="Engineering Block",
            desc="Working calculator",
            price=300
        )

    # -------------------------------------------------------------
    # 1. SELL PAGE TESTS
    # -------------------------------------------------------------
    def test_sell_page_connected_seller(self):
        """Seller with connected PayPal can see the sell page as connected and list items."""
        self.client.login(username="seller_student", password="password123")
        response = self.client.get(reverse("sell"))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["paypal_connected"])
        self.assertContains(response, "PayPal Connected")
        self.assertContains(response, "List Item")

        # POST product
        post_data = {
            "name": "Physics Textbook",
            "category": self.category.id,
            "location": "Main Hall",
            "desc": "Second edition",
            "price": "450",
        }
        res_post = self.client.post(reverse("sell"), data=post_data)
        self.assertEqual(res_post.status_code, 302)
        self.assertTrue(product.objects.filter(name="Physics Textbook", seller=self.seller).exists())

    def test_sell_page_unconnected_seller(self):
        """Seller without connected PayPal cannot list items and sees Connect PayPal prompt."""
        self.client.login(username="unconnected_student", password="password123")
        response = self.client.get(reverse("sell"))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["paypal_connected"])
        self.assertContains(response, "Connect PayPal")
        self.assertNotContains(response, "List Item")

        # POST attempt blocked
        post_data = {
            "name": "Hacked Item",
            "category": self.category.id,
            "location": "Somewhere",
            "desc": "desc",
            "price": "100",
        }
        res_post = self.client.post(reverse("sell"), data=post_data)
        self.assertEqual(res_post.status_code, 302)
        self.assertFalse(product.objects.filter(name="Hacked Item").exists())

    # -------------------------------------------------------------
    # 2. BUY VALIDATION TESTS
    # -------------------------------------------------------------
    def test_buy_requires_login(self):
        """Anonymous user is redirected to login when trying to checkout."""
        res = self.client.post(reverse("create_paypal_order", args=[self.product_a.id]))
        self.assertEqual(res.status_code, 302)
        self.assertIn("/login/", res.url)

    def test_buyer_cannot_purchase_own_product(self):
        """Seller cannot purchase their own product."""
        self.client.login(username="seller_student", password="password123")
        res = self.client.post(reverse("create_paypal_order", args=[self.product_a.id]))
        self.assertEqual(res.status_code, 302)
        self.assertFalse(Order.objects.filter(product=self.product_a).exists())

    def test_buyer_cannot_purchase_if_seller_lacks_paypal(self):
        """Buyer cannot purchase product if seller does not have PayPal connected."""
        self.client.login(username="buyer_student", password="password123")
        res = self.client.post(reverse("create_paypal_order", args=[self.product_b.id]))
        self.assertEqual(res.status_code, 302)
        self.assertFalse(Order.objects.filter(product=self.product_b).exists())

    # -------------------------------------------------------------
    # 3. CHECKOUT & IDEMPOTENCY TESTS
    # -------------------------------------------------------------
    @patch("App.views.create_paypal_order_api")
    def test_successful_buy_creates_order_and_payment(self, mock_create_order):
        """Buyer clicking Buy creates pending Order and Payment using database price."""
        mock_create_order.return_value = {
            "id": "PAYPAL_ORDER_999",
            "status": "CREATED",
            "links": [
                {"rel": "approve", "href": "https://www.sandbox.paypal.com/checkoutnow?token=PAYPAL_ORDER_999"}
            ]
        }

        self.client.login(username="buyer_student", password="password123")
        res = self.client.post(reverse("create_paypal_order", args=[self.product_a.id]))
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.url, "https://www.sandbox.paypal.com/checkoutnow?token=PAYPAL_ORDER_999")

        # Verify database
        order = Order.objects.get(product=self.product_a, buyer=self.buyer)
        self.assertEqual(order.seller, self.seller)
        self.assertEqual(order.amount, 500)  # Matches database price
        self.assertEqual(order.status, "Pending")

        payment = Payment.objects.get(order=order)
        self.assertEqual(payment.paypal_order_id, "PAYPAL_ORDER_999")
        self.assertEqual(payment.amount, 500)
        self.assertEqual(payment.status, "Pending")

        # Double-click / retry does not duplicate order rows
        res2 = self.client.post(reverse("create_paypal_order", args=[self.product_a.id]))
        self.assertEqual(Order.objects.filter(product=self.product_a, buyer=self.buyer).count(), 1)
        self.assertEqual(Payment.objects.filter(order=order).count(), 1)

    # -------------------------------------------------------------
    # 4. CAPTURE & RETURN TESTS
    # -------------------------------------------------------------
    @patch("App.views.capture_paypal_order_api")
    def test_capture_success(self, mock_capture):
        """Server-side capture marks Payment and Order as Completed and saves transaction ID."""
        mock_capture.return_value = {
            "id": "PAYPAL_ORDER_999",
            "status": "COMPLETED",
            "purchase_units": [
                {
                    "payments": {
                        "captures": [
                            {"id": "CAPTURE_TRANS_123", "status": "COMPLETED"}
                        ]
                    }
                }
            ]
        }

        order = Order.objects.create(
            buyer=self.buyer,
            seller=self.seller,
            product=self.product_a,
            amount=500,
            status="Pending"
        )
        payment = Payment.objects.create(
            order=order,
            paypal_order_id="PAYPAL_ORDER_999",
            amount=500,
            status="Pending"
        )

        self.client.login(username="buyer_student", password="password123")
        res = self.client.get(reverse("paypal_return") + "?token=PAYPAL_ORDER_999")
        self.assertEqual(res.status_code, 302)
        self.assertRedirects(res, reverse("profile"))

        payment.refresh_from_db()
        order.refresh_from_db()

        self.assertEqual(payment.status, "Completed")
        self.assertEqual(payment.paypal_transaction_id, "CAPTURE_TRANS_123")
        self.assertEqual(order.status, "Completed")

    def test_unauthorized_user_cannot_capture(self):
        """Another user cannot capture a payment belonging to the buyer."""
        order = Order.objects.create(
            buyer=self.buyer,
            seller=self.seller,
            product=self.product_a,
            amount=500,
            status="Pending"
        )
        payment = Payment.objects.create(
            order=order,
            paypal_order_id="PAYPAL_ORDER_888",
            amount=500,
            status="Pending"
        )

        # Login as seller_student (not buyer)
        self.client.login(username="seller_student", password="password123")
        res = self.client.get(reverse("paypal_return") + "?token=PAYPAL_ORDER_888")
        self.assertEqual(res.status_code, 302)

        payment.refresh_from_db()
        self.assertEqual(payment.status, "Pending")

    # -------------------------------------------------------------
    # 5. CANCELLATION TESTS
    # -------------------------------------------------------------
    def test_cancellation_ownership_check(self):
        """Buyer cancelling sets status to Cancelled. Other user cannot cancel."""
        order = Order.objects.create(
            buyer=self.buyer,
            seller=self.seller,
            product=self.product_a,
            amount=500,
            status="Pending"
        )
        payment = Payment.objects.create(
            order=order,
            paypal_order_id="PAYPAL_ORDER_777",
            amount=500,
            status="Pending"
        )

        # Other user tries to cancel
        self.client.login(username="unconnected_student", password="password123")
        self.client.get(reverse("paypal_cancel") + "?token=PAYPAL_ORDER_777")
        payment.refresh_from_db()
        self.assertEqual(payment.status, "Pending")

        # Actual buyer cancels
        self.client.login(username="buyer_student", password="password123")
        res = self.client.get(reverse("paypal_cancel") + "?token=PAYPAL_ORDER_777")
        self.assertEqual(res.status_code, 302)
        payment.refresh_from_db()
        order.refresh_from_db()
        self.assertEqual(payment.status, "Cancelled")
        self.assertEqual(order.status, "Cancelled")

    # -------------------------------------------------------------
    # 6. PROFILE SEPARATION TESTS
    # -------------------------------------------------------------
    def test_profile_shows_purchases_and_sales_separately(self):
        """Buyer sees their purchases in My Purchases; Seller sees their sales in My Sales."""
        order = Order.objects.create(
            buyer=self.buyer,
            seller=self.seller,
            product=self.product_a,
            amount=500,
            status="Completed"
        )
        Payment.objects.create(
            order=order,
            paypal_order_id="PAYPAL_ORDER_999",
            paypal_transaction_id="TX123",
            amount=500,
            status="Completed"
        )

        # Buyer profile check
        self.client.login(username="buyer_student", password="password123")
        buyer_res = self.client.get(reverse("profile"))
        self.assertEqual(buyer_res.status_code, 200)
        self.assertEqual(len(buyer_res.context["my_purchases"]), 1)
        self.assertEqual(len(buyer_res.context["my_sales"]), 0)
        self.assertContains(buyer_res, "Data Structures Book")
        self.assertContains(buyer_res, "My Purchases")

        # Seller profile check
        self.client.login(username="seller_student", password="password123")
        seller_res = self.client.get(reverse("profile"))
        self.assertEqual(seller_res.status_code, 200)
        self.assertEqual(len(seller_res.context["my_purchases"]), 0)
        self.assertEqual(len(seller_res.context["my_sales"]), 1)
        self.assertContains(seller_res, "Data Structures Book")
        self.assertContains(seller_res, "My Sales")
        self.assertContains(seller_res, "MERCHANT_SELLER_123")

        # Unrelated user profile check
        self.client.login(username="unconnected_student", password="password123")
        unrelated_res = self.client.get(reverse("profile"))
        self.assertEqual(unrelated_res.status_code, 200)
        self.assertEqual(len(unrelated_res.context["my_purchases"]), 0)
        self.assertEqual(len(unrelated_res.context["my_sales"]), 0)
        self.assertNotContains(unrelated_res, "Data Structures Book")

    # -------------------------------------------------------------
    # 7. SOLD PRODUCT EXCLUSION & PREVENTIONS TESTS
    # -------------------------------------------------------------
    def test_sold_product_exclusion_and_prevention(self):
        """Completed order marks product sold, excludes from browse/index/search, disables buy, but keeps profile history."""
        # Create completed order
        order = Order.objects.create(
            buyer=self.buyer,
            seller=self.seller,
            product=self.product_a,
            amount=500,
            status="Completed"
        )
        Payment.objects.create(
            order=order,
            paypal_order_id="ORDER_SOLD_123",
            paypal_transaction_id="TX_SOLD_123",
            amount=500,
            status="Completed"
        )

        # Check property
        self.assertTrue(self.product_a.is_sold)

        # Excluded from index_view
        res_index = self.client.get(reverse("index"))
        self.assertNotIn(self.product_a, res_index.context["products"])

        # Excluded from browse_all
        res_browse = self.client.get(reverse("browse_all"))
        all_browse_products = []
        for cat, prods in res_browse.context["categories"].items():
            all_browse_products.extend(prods)
        self.assertNotIn(self.product_a, all_browse_products)

        # Excluded from search_products
        res_search = self.client.get(reverse("search_products") + "?q=Data+Structures")
        self.assertNotIn(self.product_a, res_search.context["products"])

        # Buy page shows already purchased notice and no PayPal submit button
        res_buy = self.client.get(reverse("buy_product", args=[self.product_a.id]))
        self.assertTrue(res_buy.context["is_sold"])
        self.assertContains(res_buy, "This item has already been purchased")
        self.assertNotContains(res_buy, 'action="' + reverse("create_paypal_order", args=[self.product_a.id]) + '"')

        # Attempt to checkout is rejected
        self.client.login(username="unconnected_student", password="password123")
        res_checkout = self.client.post(reverse("create_paypal_order", args=[self.product_a.id]))
        self.assertEqual(res_checkout.status_code, 302)
        # Verify no new orders created
        self.assertEqual(Order.objects.filter(product=self.product_a).count(), 1)

        # Still visible in Buyer profile
        self.client.login(username="buyer_student", password="password123")
        res_buyer_prof = self.client.get(reverse("profile"))
        self.assertEqual(len(res_buyer_prof.context["my_purchases"]), 1)
        self.assertEqual(res_buyer_prof.context["my_purchases"][0].product, self.product_a)

        # Still visible in Seller profile
        self.client.login(username="seller_student", password="password123")
        res_seller_prof = self.client.get(reverse("profile"))
        self.assertEqual(len(res_seller_prof.context["my_sales"]), 1)
        self.assertEqual(res_seller_prof.context["my_sales"][0].product, self.product_a)

    # -------------------------------------------------------------
    # 8. SELLER PAYPAL ACCOUNT LINKAGE TESTS
    # -------------------------------------------------------------
    @patch("App.views.create_paypal_order_api")
    def test_product_seller_paypal_payee_relationship(self, mock_create_api):
        """Checkout must strictly use product.seller.paypal_account.paypal_merchant_id as payee."""
        mock_create_api.return_value = {
            "id": "PAYPAL_ORDER_PAYEE_TEST",
            "links": [{"rel": "approve", "href": "https://sandbox.paypal.com/checkout?token=PAYPAL_ORDER_PAYEE_TEST"}]
        }

        # Also connect PayPal for the buyer, so both buyer and seller have PayPal accounts
        PayPalAccount.objects.create(
            user=self.buyer,
            paypal_merchant_id="MERCHANT_BUYER_456",
            is_connected=True
        )

        # 1. Product -> seller -> seller's PayPalAccount -> paypal_merchant_id
        self.assertEqual(self.product_a.seller, self.seller)
        seller_account = self.product_a.get_seller_paypal_account()
        self.assertIsNotNone(seller_account)
        self.assertEqual(seller_account.user, self.seller)
        self.assertEqual(seller_account.paypal_merchant_id, "MERCHANT_SELLER_123")
        self.assertEqual(self.product_a.seller_paypal_merchant_id, "MERCHANT_SELLER_123")

        # 2. Buy page displays PayPal Verified badge for seller
        res_buy = self.client.get(reverse("buy_product", args=[self.product_a.id]))
        self.assertTrue(res_buy.context["seller_has_paypal"])
        self.assertContains(res_buy, "PayPal Verified")

        # 3. Buyer checkout invokes PayPal API with seller's merchant ID as payee, NOT buyer's
        self.client.login(username="buyer_student", password="password123")
        res = self.client.post(reverse("create_paypal_order", args=[self.product_a.id]))
        self.assertEqual(res.status_code, 302)

        mock_create_api.assert_called_once()
        call_kwargs = mock_create_api.call_args[1]
        self.assertEqual(call_kwargs["seller_merchant_id"], "MERCHANT_SELLER_123")
        self.assertNotEqual(call_kwargs["seller_merchant_id"], "MERCHANT_BUYER_456")

        # 4. Verify Order database record retains seller and buyer
        order = Order.objects.get(product=self.product_a, buyer=self.buyer)
        self.assertEqual(order.seller, self.seller)
        self.assertEqual(order.buyer, self.buyer)


class DecoupledApiTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.seller = User.objects.create_user(
            username="api_seller",
            password="password123",
            email="api_seller@example.com",
        )
        PayPalAccount.objects.create(
            user=self.seller,
            paypal_merchant_id="MERCHANT_API_123",
            is_connected=True,
        )
        self.buyer = User.objects.create_user(
            username="api_buyer",
            password="password123",
            email="api_buyer@example.com",
        )
        self.category = Category.objects.create(name="Electronics")
        self.item = product.objects.create(
            seller=self.seller,
            name="Scientific Calculator",
            category=self.category,
            location="Main Campus",
            desc="Like new",
            price=1200,
        )

    def test_health_and_catalog_endpoints(self):
        health = self.client.get(reverse("api_health"))
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["database"], "connected")

        cats = self.client.get(reverse("api_categories"))
        self.assertEqual(cats.status_code, 200)
        self.assertEqual(cats.json()["categories"][0]["name"], "Electronics")

        prods = self.client.get(reverse("api_products") + "?grouped=1&category=electronices")
        self.assertEqual(prods.status_code, 200)
        self.assertIn("Electronics", prods.json()["categories"])

        search = self.client.get(reverse("api_search_products") + "?q=Calculator")
        self.assertEqual(search.status_code, 200)
        self.assertEqual(len(search.json()["products"]), 1)

        detail = self.client.get(reverse("api_product_detail", args=[self.item.id]))
        self.assertEqual(detail.status_code, 200)
        self.assertTrue(detail.json()["seller_has_paypal"])
        self.assertFalse(detail.json()["is_sold"])

    def test_api_auth_signup_login_me_logout(self):
        csrf_res = self.client.get(reverse("api_csrf"))
        self.assertEqual(csrf_res.status_code, 200)
        self.assertTrue(csrf_res.json()["csrfToken"])

        signup_res = self.client.post(
            reverse("api_signup"),
            data='{"username": "newstudent", "email": "new@example.com", "password1": "pass12345", "password2": "pass12345"}',
            content_type="application/json",
        )
        self.assertEqual(signup_res.status_code, 201)

        login_res = self.client.post(
            reverse("api_login"),
            data='{"username": "newstudent", "password": "pass12345"}',
            content_type="application/json",
        )
        self.assertEqual(login_res.status_code, 200)

        me_res = self.client.get(reverse("api_auth_me"))
        self.assertTrue(me_res.json()["authenticated"])
        self.assertEqual(me_res.json()["user"]["username"], "newstudent")

        logout_res = self.client.post(reverse("api_logout"))
        self.assertEqual(logout_res.status_code, 200)
        self.assertFalse(self.client.get(reverse("api_auth_me")).json()["authenticated"])

    def test_api_create_product_and_profile(self):
        # Unauthenticated rejected with 401 JSON
        unauth = self.client.post(reverse("api_create_product"), data={"name": "X"})
        self.assertEqual(unauth.status_code, 401)

        # Buyer without PayPal rejected with 403
        self.client.login(username="api_buyer", password="password123")
        no_paypal = self.client.post(reverse("api_create_product"), data={"name": "X"})
        self.assertEqual(no_paypal.status_code, 403)

        # Connected seller creates product
        self.client.login(username="api_seller", password="password123")
        created = self.client.post(
            reverse("api_create_product"),
            data={
                "name": "USB-C Hub",
                "category": self.category.id,
                "location": "Hostel B",
                "desc": "Works great",
                "price": "800",
            },
        )
        self.assertEqual(created.status_code, 201)
        self.assertTrue(product.objects.filter(name="USB-C Hub", seller=self.seller).exists())

        prof = self.client.get(reverse("api_profile"))
        self.assertEqual(prof.status_code, 200)
        self.assertTrue(prof.json()["paypal_account"]["is_connected"])

    @patch("App.api_views.create_paypal_order_api")
    @patch("App.views.capture_paypal_order_api")
    def test_api_paypal_checkout_and_frontend_return_redirect(self, mock_capture, mock_create):
        mock_create.return_value = {
            "id": "API_PP_ORDER_1",
            "links": [{"rel": "approve", "href": "https://www.sandbox.paypal.com/checkoutnow?token=API_PP_ORDER_1"}],
        }
        mock_capture.return_value = {
            "id": "API_PP_ORDER_1",
            "status": "COMPLETED",
            "purchase_units": [{"payments": {"captures": [{"id": "CAP_API_1", "status": "COMPLETED"}]}}],
        }

        self.client.login(username="api_buyer", password="password123")
        create_res = self.client.post(reverse("api_create_paypal_order", args=[self.item.id]))
        self.assertEqual(create_res.status_code, 200)
        self.assertIn("approve_url", create_res.json())

        ret_res = self.client.get(reverse("paypal_return") + "?frontend=1&token=API_PP_ORDER_1")
        self.assertEqual(ret_res.status_code, 302)
        self.assertIn("/profile.html", ret_res.url)
        self.assertIn("alert_type=success", ret_res.url)

    def test_paypal_test_removed_and_unauthenticated_callback_redirects_frontend(self):
        self.assertEqual(self.client.get("/paypal/test/").status_code, 404)

        ret_unauth = self.client.get(reverse("paypal_return") + "?frontend=1&token=TOK")
        self.assertEqual(ret_unauth.status_code, 302)
        self.assertIn("/login.html", ret_unauth.url)

        cb_unauth = self.client.get(reverse("paypal_callback") + "?merchantIdInPayPal=M1")
        self.assertEqual(cb_unauth.status_code, 302)
        self.assertIn("/login.html", cb_unauth.url)



