(function () {
    const { authPromise, escapeHtml, showAlert } = window.MarketplaceLayout;

    function buildPaymentSection(detail, auth) {
        if (detail.is_own_product) {
            return `<div class="buy-status-notice own-product">This is your own product listing.</div>`;
        }
        if (detail.is_sold) {
            return `<div class="buy-status-notice sold-item">This item has already been purchased.</div>`;
        }
        if (!detail.seller_has_paypal) {
            return `<div class="buy-status-notice warning">The seller has not connected their PayPal account yet. Checkout is currently unavailable.</div>`;
        }
        if (!auth || !auth.authenticated) {
            const nextUrl = encodeURIComponent(`/buy.html?id=${detail.product.id}`);
            return `
                <a href="login.html?next=${nextUrl}" class="paypal-btn login-paypal-btn">
                    <span>Log in to pay with</span>
                    <strong>PayPal</strong>
                </a>
            `;
        }
        return `
            <button type="button" id="paypal-checkout-btn" class="paypal-btn">
                <span>Pay with</span>
                <strong>PayPal</strong>
            </button>
        `;
    }

    function renderProduct(detail, auth) {
        const container = document.getElementById("purchase-container");
        if (!container) return;

        const p = detail.product;
        document.title = `Buy ${p.name} - Student Marketplace`;

        const imageHtml = p.image_url
            ? `<img src="${escapeHtml(p.image_url)}" alt="${escapeHtml(p.name)}">`
            : `<div class="no-image">No Image Available</div>`;

        const verifiedBadge = p.seller_paypal_verified
            ? `<span class="seller-paypal-verified">✓ PayPal Verified</span>`
            : "";

        container.innerHTML = `
            <div class="product-details">
                <div class="product-image">${imageHtml}</div>
                <div class="details-content">
                    <p class="product-category">${escapeHtml(p.category)}</p>
                    <h2>${escapeHtml(p.name)}</h2>
                    <div class="location">📍 ${escapeHtml(p.location)}</div>
                    <div class="description">
                        <h3>Description</h3>
                        <p>${escapeHtml(p.desc)}</p>
                    </div>
                    <div class="seller-info">
                        <h3>Seller</h3>
                        <p>${escapeHtml(p.seller_username)} ${verifiedBadge}</p>
                    </div>
                </div>
            </div>

            <div class="bill-card">
                <h2>Order Summary</h2>
                <div class="bill-product">
                    <span>${escapeHtml(p.name)}</span>
                    <span>Rs. ${escapeHtml(p.price)}</span>
                </div>
                <div class="bill-line">
                    <span>Product price</span>
                    <span>Rs. ${escapeHtml(p.price)}</span>
                </div>
                <div class="bill-line">
                    <span>Delivery</span>
                    <span>Rs. 0</span>
                </div>
                <div class="bill-divider"></div>
                <div class="bill-total">
                    <span>Total</span>
                    <strong>Rs. ${escapeHtml(p.price)}</strong>
                </div>

                <div class="payment-section">
                    <p class="payment-label">Secure payment</p>
                    ${buildPaymentSection(detail, auth)}
                </div>

                <p class="secure-text">
                    🔒 Your payment is securely processed through PayPal.
                </p>
            </div>
        `;

        const checkoutBtn = document.getElementById("paypal-checkout-btn");
        if (checkoutBtn) {
            checkoutBtn.addEventListener("click", async function () {
                checkoutBtn.disabled = true;
                try {
                    const res = await window.apiClient.post(
                        `/api/paypal/orders/${encodeURIComponent(p.id)}/create/`
                    );
                    if (res && res.approve_url) {
                        window.location.href = res.approve_url;
                    } else {
                        showAlert("PayPal approval link not found.", "error");
                        checkoutBtn.disabled = false;
                    }
                } catch (err) {
                    showAlert(err.message || "Unable to initialize PayPal checkout.", "error");
                    checkoutBtn.disabled = false;
                }
            });
        }
    }

    async function init() {
        const params = new URLSearchParams(window.location.search);
        const productId = params.get("id");
        if (!productId) {
            showAlert("No product specified.", "error");
            return;
        }

        try {
            const [auth, detail] = await Promise.all([
                authPromise,
                window.apiClient.get(`/api/products/${encodeURIComponent(productId)}/`),
            ]);
            renderProduct(detail, auth);
        } catch (err) {
            if (err && err.status !== 0) {
                showAlert(err.message || "Product not found.", "error");
            }
        }
    }

    init();
})();
