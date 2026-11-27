(function () {
    const { escapeHtml, showAlert } = window.MarketplaceLayout;

    function renderCategories(categories) {
        const container = document.getElementById("categories-container");
        if (!container) return;

        if (!categories || categories.length === 0) {
            container.innerHTML = "<p>No categories available.</p>";
            return;
        }

        container.innerHTML = categories
            .map((cat) => {
                const name = escapeHtml(cat.name);
                const encoded = encodeURIComponent(cat.name);
                const iconName = encodeURIComponent(cat.name.toLowerCase());
                return `
                    <a href="browse.html?category=${encoded}" class="category-card">
                        <div class="category-icon">
                            <img
                                src="assets/pics/${iconName}.png"
                                alt="${name}"
                                onerror="this.onerror=null;this.src='assets/pics/image.png';"
                            >
                        </div>
                        <h3>${name}</h3>
                        <p>Browse ${name}</p>
                    </a>
                `;
            })
            .join("");
    }

    function renderProducts(products) {
        const container = document.getElementById("products-container");
        if (!container) return;

        if (!products || products.length === 0) {
            container.innerHTML = "<p>No products available right now.</p>";
            return;
        }

        container.innerHTML = products
            .map((item) => {
                const name = escapeHtml(item.name);
                const category = escapeHtml(item.category);
                const imgHtml = item.image_url
                    ? `<img src="${escapeHtml(item.image_url)}" alt="${name}">`
                    : "";
                return `
                    <a href="buy.html?id=${encodeURIComponent(item.id)}" class="product-card-link">
                        <div class="product-card">
                            <div class="product-image">${imgHtml}</div>
                            <div class="product-info">
                                <p class="product-category">${category}</p>
                                <h3>${name}</h3>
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
    }

    async function init() {
        try {
            const [catRes, prodRes] = await Promise.all([
                window.apiClient.get("/api/categories/"),
                window.apiClient.get("/api/products/"),
            ]);
            renderCategories(catRes.categories);
            renderProducts(prodRes.products);
        } catch (err) {
            if (err && err.status !== 0) {
                showAlert(err.message || "Failed to load marketplace data.", "error");
            }
        }
    }

    init();
})();
