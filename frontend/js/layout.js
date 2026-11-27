(function () {
    const FLASH_KEY = "marketplace_flash_alert";

    function escapeHtml(value) {
        if (value === null || value === undefined) return "";
        return String(value)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#39;");
    }

    function showAlert(message, type = "info") {
        const container = document.getElementById("global-alerts");
        if (!container || !message) return;

        const alertEl = document.createElement("div");
        const normalizedType = type === "danger" ? "error" : type;
        alertEl.className = `alert alert-${normalizedType}`;
        alertEl.textContent = message;
        container.appendChild(alertEl);
    }

    function setFlashAlert(message, type = "info") {
        sessionStorage.setItem(FLASH_KEY, JSON.stringify({ message, type }));
    }

    function consumeAlerts() {
        const params = new URLSearchParams(window.location.search);
        const alertMsg = params.get("alert_msg");
        const alertType = params.get("alert_type") || "info";

        if (alertMsg) {
            showAlert(alertMsg, alertType);
            params.delete("alert_msg");
            params.delete("alert_type");
            const remaining = params.toString();
            const cleanUrl =
                window.location.pathname + (remaining ? `?${remaining}` : "") + window.location.hash;
            window.history.replaceState({}, "", cleanUrl);
        }

        const stored = sessionStorage.getItem(FLASH_KEY);
        if (stored) {
            sessionStorage.removeItem(FLASH_KEY);
            try {
                const parsed = JSON.parse(stored);
                if (parsed && parsed.message) {
                    showAlert(parsed.message, parsed.type || "info");
                }
            } catch (_) {
                // Ignore malformed flash payload
            }
        }
    }

    function setupSearchBar() {
        const searchForm = document.getElementById("navbar-search-form");
        const searchInput = document.getElementById("navbar-search-input");
        if (!searchForm || !searchInput) return;

        const params = new URLSearchParams(window.location.search);
        const q = params.get("q");
        if (q && window.location.pathname.endsWith("search.html")) {
            searchInput.value = q;
        }

        searchForm.addEventListener("submit", function (event) {
            event.preventDefault();
            const query = searchInput.value.trim();
            window.location.href = `search.html?q=${encodeURIComponent(query)}`;
        });
    }

    function renderNavbarAuth(authData) {
        const nav = document.getElementById("nav-actions");
        if (!nav) return;

        if (authData && authData.authenticated) {
            nav.innerHTML = `
                <a href="sell.html" class="sell-button">Sell</a>
                <a href="profile.html" class="profile-nav-link">Profile</a>
                <button type="button" id="logout-btn" class="login-button" style="border:0;cursor:pointer;">Logout</button>
            `;
            const logoutBtn = document.getElementById("logout-btn");
            if (logoutBtn) {
                logoutBtn.addEventListener("click", async function () {
                    try {
                        await window.apiClient.post("/api/auth/logout/");
                        await window.apiClient.refreshCsrf();
                    } catch (_) {
                        // Proceed to home even if session already expired
                    }
                    window.location.href = "index.html";
                });
            }
        } else {
            nav.innerHTML = `
                <a href="login.html?next=${encodeURIComponent("/sell.html")}" class="sell-button">Sell</a>
                <a href="login.html" class="login-button">Login</a>
            `;
        }
    }

    async function loadAuthState() {
        try {
            const authData = await window.apiClient.get("/api/auth/me/");
            renderNavbarAuth(authData);
            return authData;
        } catch (err) {
            renderNavbarAuth({ authenticated: false, user: null });
            if (err && err.status === 0) {
                showAlert(err.message, "error");
            }
            return { authenticated: false, user: null };
        }
    }

    consumeAlerts();
    setupSearchBar();
    const authPromise = loadAuthState();

    window.MarketplaceLayout = {
        authPromise,
        showAlert,
        setFlashAlert,
        escapeHtml,
        getSafeNextPath(nextParam, fallback = "index.html") {
            if (!nextParam) return fallback;
            if (nextParam.startsWith("/") && !nextParam.startsWith("//")) {
                return nextParam.slice(1) || fallback;
            }
            return fallback;
        },
    };
})();
