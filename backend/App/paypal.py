import requests

from django.conf import settings


PAYPAL_BASE_URL = (
    "https://api-m.sandbox.paypal.com"
    if settings.PAYPAL_MODE == "sandbox"
    else "https://api-m.paypal.com"
)


def get_paypal_access_token():
    url = f"{PAYPAL_BASE_URL}/v1/oauth2/token"

    response = requests.post(
        url,
        auth=(
            settings.PAYPAL_CLIENT_ID,
            settings.PAYPAL_CLIENT_SECRET,
        ),
        headers={
            "Accept": "application/json",
            "Accept-Language": "en_US",
        },
        data={
            "grant_type": "client_credentials"
        },
        timeout=30,
    )

    response.raise_for_status()

    data = response.json()

    return data["access_token"]
def create_partner_referral(return_url):
    access_token = get_paypal_access_token()

    url = f"{PAYPAL_BASE_URL}/v2/customer/partner-referrals"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {access_token}",
    }

    data = {
        "operations": [
            {
                "operation": "API_INTEGRATION",
                "api_integration_preference": {
                    "rest_api_integration": {
                        "integration_method": "PAYPAL",
                        "integration_type": "THIRD_PARTY",
                        "third_party_details": {
                            "features": [
                                "PAYMENT",
                                "REFUND"
                            ]
                        }
                    }
                }
            }
        ],
        "products": [
            "EXPRESS_CHECKOUT"
        ],
        "legal_consents": [
            {
                "type": "SHARE_DATA_CONSENT",
                "granted": True
            }
        ],
        "partner_config_override": {
            "return_url": return_url
        }
    }

    response = requests.post(
        url,
        headers=headers,
        json=data,
        timeout=30
    )

    print(response.status_code)
    print(response.text)

    response.raise_for_status()

    return response.json()


def convert_npr_to_usd(npr_amount):
    rate = getattr(settings, "PAYPAL_NPR_TO_USD_RATE", 0.0075)
    usd_val = round(float(npr_amount) * rate, 2)
    return max(0.01, usd_val)


def create_paypal_order(npr_amount, seller_merchant_id, return_url, cancel_url, description="Student Marketplace Purchase", idempotency_key=None):
    access_token = get_paypal_access_token()
    url = f"{PAYPAL_BASE_URL}/v2/checkout/orders"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {access_token}",
    }
    if idempotency_key:
        headers["PayPal-Request-Id"] = str(idempotency_key)

    usd_amount = convert_npr_to_usd(npr_amount)
    currency = getattr(settings, "PAYPAL_CURRENCY", "USD")

    data = {
        "intent": "CAPTURE",
        "purchase_units": [
            {
                "amount": {
                    "currency_code": currency,
                    "value": f"{usd_amount:.2f}",
                },
                "payee": {
                    "merchant_id": seller_merchant_id,
                },
                "payment_instruction": {
                    "disbursement_mode": "INSTANT",
                },
                "description": description[:127] if description else "Student Marketplace Purchase",
            }
        ],

        "application_context": {
            "return_url": return_url,
            "cancel_url": cancel_url,
            "brand_name": "Student Marketplace",
            "user_action": "PAY_NOW",
        },
    }

    response = requests.post(
        url,
        headers=headers,
        json=data,
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def capture_paypal_order(paypal_order_id, idempotency_key=None):
    access_token = get_paypal_access_token()
    url = f"{PAYPAL_BASE_URL}/v2/checkout/orders/{paypal_order_id}/capture"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {access_token}",
    }
    if idempotency_key:
        headers["PayPal-Request-Id"] = str(idempotency_key)

    response = requests.post(
        url,
        headers=headers,
        json={},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()