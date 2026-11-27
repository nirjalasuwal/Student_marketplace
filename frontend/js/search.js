(function () {
    const { escapeHtml, showAlert } = window.MarketplaceLayout;

    function renderSearch(query, products) {
        const headingEl = document.getElementById("search-heading");
        const subtitleEl = document.getElementById("search-subtitle");
        const resultsEl = document.getElementById("search-results");
        if (!headingEl || !subtitleEl || !resultsEl) return;

        if (query) {
            headingEl.textContent = "Search Results";
            subtitleEl.textContent = `Results for "${query}"`;
        } else {
            headingEl.textContent = "Search Products";
            subtitleEl.textContent = "Search for products by name or category.";
        }

        if (!products || products.length === 0) {
            resultsEl.innerHTML = `
                <div class="empty-products">
                    <h2>No products found</h2>
                    <p>${
                        query
                            ? `No products match "${escapeHtml(query)}".`
                            : "Enter a product name or category to search."
                    }</p>
                </div>
            `;
            return;
        }

        const cardsHtml = products
            .map((item) => {
                const name = escapeHtml(item.name);
                const category = escapeHtml(item.category);
                const loc = escapeHtml(item.location);
                const imgHtml = item.image_url
                    ? `<img src="${escapeHtml(item.image_url)}" alt="${name}">`
                    : "";
                return `
                    <a href="buy.html?id=${encodeURIComponent(item.id)}" class="product-card-link">
                        <div class="product-card">
                            <div class="product-image">${imgHtml}</div>
                            <div class="product-info">
                                <div class="product-category">${category}</div>
                                <h3>${name}</h3>
                                <div class="product-location">📍 ${loc}</div>
                                <div class="product-bottom">
                                    <span class="price">Rs. ${escapeHtml(item.price)}</span>
                                    <span class="buy-btn">BUY</span>
                                </div>
                            </div>
                        </div>
                    </a>
                `;
            })
            .join("");

        resultsEl.innerHTML = `<div class="products">${cardsHtml}</div>`;
    }

    async function init() {
        const params = new URLSearchParams(window.location.search);
        const q = (params.get("q") || "").trim();

        try {
            const data = await window.apiClient.get(
                `/api/products/search/?q=${encodeURIComponent(q)}`
            );
            renderSearch(data.query, data.products);
        } catch (err) {
            if (err && err.status !== 0) {
                showAlert(err.message || "Search failed.", "error");
            }
        }
    }

    init();
})();
