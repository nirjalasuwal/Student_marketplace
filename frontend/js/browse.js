(function () {
    const { escapeHtml, showAlert } = window.MarketplaceLayout;

    function renderBrowse(categoriesMap) {
        const container = document.getElementById("browse-content");
        if (!container) return;

        const entries = Object.entries(categoriesMap || {});
        if (entries.length === 0) {
            container.innerHTML = `
                <div class="empty-products">
                    <h2>No products available</h2>
                    <p>There are currently no products listed.</p>
                </div>
            `;
            return;
        }

        container.innerHTML = entries
            .map(([categoryName, items]) => {
                const cardsHtml = items
                    .map((item) => {
                        const name = escapeHtml(item.name);
                        const cat = escapeHtml(item.category);
                        const loc = escapeHtml(item.location);
                        const imgHtml = item.image_url
                            ? `<img src="${escapeHtml(item.image_url)}" alt="${name}">`
                            : "";
                        return `
                            <a href="buy.html?id=${encodeURIComponent(item.id)}" class="product-card-link">
                                <div class="product-card">
                                    <div class="product-image">${imgHtml}</div>
                                    <div class="product-info">
                                        <div class="product-category">${cat}</div>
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

                return `
                    <section class="category-section">
                        <div class="category-header">
                            <h2>${escapeHtml(categoryName)}</h2>
                            <span class="category-count">${items.length} items</span>
                        </div>
                        <div class="products">${cardsHtml}</div>
                    </section>
                `;
            })
            .join("");
    }

    async function init() {
        const params = new URLSearchParams(window.location.search);
        const category = params.get("category");
        const query = category
            ? `/api/products/?grouped=1&category=${encodeURIComponent(category)}`
            : "/api/products/?grouped=1";

        try {
            const data = await window.apiClient.get(query);
            renderBrowse(data.categories);
        } catch (err) {
            if (err && err.status !== 0) {
                showAlert(err.message || "Failed to load products.", "error");
            }
        }
    }

    init();
})();
