(function () {
    const { escapeHtml, showAlert } = window.MarketplaceLayout;

    function renderOrdersTable(orders, counterpartyHeader) {
        const rowsHtml = orders
            .map((order) => {
                const prod = order.product;
                const thumbHtml = prod.image_url
                    ? `<img src="${escapeHtml(prod.image_url)}" alt="${escapeHtml(prod.name)}" class="table-thumb">`
                    : `<div class="table-thumb no-img">📦</div>`;
                const catHtml = prod.category
                    ? `<span class="product-sub">${escapeHtml(prod.category)}</span>`
                    : "";
                const orderStatusLower = escapeHtml((order.status || "Pending").toLowerCase());
                const paymentStatus = order.payment_status || "Pending";
                const paymentStatusLower = escapeHtml(paymentStatus.toLowerCase());

                return `
                    <tr>
                        <td class="col-product">
                            <div class="product-cell">
                                ${thumbHtml}
                                <div>
                                    <a href="buy.html?id=${encodeURIComponent(prod.id)}" class="product-title-link">
                                        <strong>${escapeHtml(prod.name)}</strong>
                                    </a>
                                    ${catHtml}
                                </div>
                            </div>
                        </td>
                        <td>${escapeHtml(order.counterparty_username)}</td>
                        <td><strong class="price-text">Rs. ${escapeHtml(order.amount)}</strong></td>
                        <td>${escapeHtml(order.order_date)}</td>
                        <td>
                            <span class="status-pill status-${orderStatusLower}">
                                ${escapeHtml(order.status)}
                            </span>
                        </td>
                        <td>
                            <span class="status-pill status-${paymentStatusLower}">
                                ${escapeHtml(paymentStatus)}
                            </span>
                        </td>
                    </tr>
                `;
            })
            .join("");

        return `
            <div class="orders-table-wrapper">
                <table class="orders-table">
                    <thead>
                        <tr>
                            <th>Product</th>
                            <th>${escapeHtml(counterpartyHeader)}</th>
                            <th>Price</th>
                            <th>Order Date</th>
                            <th>Order Status</th>
                            <th>Payment Status</th>
                        </tr>
                    </thead>
                    <tbody>${rowsHtml}</tbody>
                </table>
            </div>
        `;
    }

    function renderProfile(data) {
        const avatarEl = document.getElementById("profile-avatar");
        const usernameEl = document.getElementById("profile-username");
        const emailEl = document.getElementById("profile-email");
        const paypalWrap = document.getElementById("paypal-badge-wrap");

        const username = data.user.username || "";
        if (avatarEl) avatarEl.textContent = username ? username[0].toUpperCase() : "";
        if (usernameEl) usernameEl.textContent = username;
        if (emailEl) {
            if (data.user.email) {
                emailEl.textContent = data.user.email;
                emailEl.style.display = "block";
            } else {
                emailEl.style.display = "none";
            }
        }

        if (paypalWrap) {
            if (data.paypal_account && data.paypal_account.is_connected && data.paypal_account.paypal_merchant_id) {
                paypalWrap.innerHTML = `
                    <span class="status-badge connected">
                        <span class="badge-dot">✓</span> PayPal Connected
                    </span>
                    <span class="merchant-id-note">Merchant ID: ${escapeHtml(data.paypal_account.paypal_merchant_id)}</span>
                `;
            } else {
                paypalWrap.innerHTML = `
                    <span class="status-badge not-connected">PayPal Not Connected</span>
                    <button type="button" id="connect-paypal-profile-btn" class="btn-connect-paypal" style="border:0;cursor:pointer;">
                        Connect PayPal
                    </button>
                `;
                const btn = document.getElementById("connect-paypal-profile-btn");
                if (btn) {
                    btn.addEventListener("click", async function () {
                        btn.disabled = true;
                        try {
                            const res = await window.apiClient.get(
                                "/api/paypal/connect/?next=/profile.html"
                            );
                            if (res && res.action_url) {
                                window.location.href = res.action_url;
                            } else {
                                showAlert("Could not create PayPal onboarding link.", "error");
                                btn.disabled = false;
                            }
                        } catch (err) {
                            showAlert(err.message || "Could not create PayPal onboarding link.", "error");
                            btn.disabled = false;
                        }
                    });
                }
            }
        }

        const purchasesCount = document.getElementById("purchases-count");
        const purchasesContent = document.getElementById("purchases-content");
        const purchases = data.my_purchases || [];
        if (purchasesCount) purchasesCount.textContent = `${purchases.length} orders`;
        if (purchasesContent) {
            purchasesContent.innerHTML =
                purchases.length > 0
                    ? renderOrdersTable(purchases, "Seller")
                    : `
                        <div class="empty-history-card">
                            <p>You haven't purchased any items yet.</p>
                            <a href="browse.html" class="action-link">Browse Marketplace →</a>
                        </div>
                    `;
        }

        const salesCount = document.getElementById("sales-count");
        const salesContent = document.getElementById("sales-content");
        const sales = data.my_sales || [];
        if (salesCount) salesCount.textContent = `${sales.length} sales`;
        if (salesContent) {
            salesContent.innerHTML =
                sales.length > 0
                    ? renderOrdersTable(sales, "Buyer")
                    : `
                        <div class="empty-history-card">
                            <p>You haven't made any sales yet.</p>
                            <a href="sell.html" class="action-link">List an Item for Sale →</a>
                        </div>
                    `;
        }
    }

    async function init() {
        try {
            const data = await window.apiClient.get("/api/profile/");
            renderProfile(data);
        } catch (err) {
            if (err && err.status === 401) {
                window.location.href = `login.html?next=${encodeURIComponent("/profile.html")}`;
                return;
            }
            if (err && err.status !== 0) {
                showAlert(err.message || "Failed to load profile.", "error");
            }
        }
    }

    init();
})();
