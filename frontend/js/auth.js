(function () {
    const FLASH_KEY = "marketplace_flash_alert";

    function showAuthMessage(message) {
        const container = document.getElementById("auth-messages");
        if (!container) return;
        container.innerHTML = "";
        if (!message) return;
        const h3 = document.createElement("h3");
        h3.textContent = message;
        container.appendChild(h3);
    }

    function consumeAuthFlash() {
        const raw = sessionStorage.getItem(FLASH_KEY);
        if (!raw) return;
        sessionStorage.removeItem(FLASH_KEY);
        try {
            const parsed = JSON.parse(raw);
            if (parsed && parsed.message) {
                showAuthMessage(parsed.message);
            }
        } catch (_) {
            // Ignore
        }
    }

    function getSafeNextPath(nextParam) {
        if (!nextParam) return "index.html";
        if (nextParam.startsWith("/") && !nextParam.startsWith("//")) {
            return nextParam.slice(1) || "index.html";
        }
        return "index.html";
    }

    function setupLoginForm() {
        const form = document.getElementById("login-form");
        if (!form) return;

        consumeAuthFlash();
        const params = new URLSearchParams(window.location.search);
        const nextParam = params.get("next");

        form.addEventListener("submit", async function (event) {
            event.preventDefault();
            showAuthMessage("");

            const username = (document.getElementById("username")?.value || "").trim();
            const password = document.getElementById("password")?.value || "";
            const remember = Boolean(document.getElementById("remember")?.checked);

            try {
                await window.apiClient.post("/api/auth/login/", {
                    username,
                    password,
                    remember,
                });
                await window.apiClient.refreshCsrf();
                window.location.href = getSafeNextPath(nextParam);
            } catch (err) {
                showAuthMessage(err.message || "Invalid credentials");
            }
        });
    }

    function setupSignupForm() {
        const form = document.getElementById("signup-form");
        if (!form) return;

        form.addEventListener("submit", async function (event) {
            event.preventDefault();
            showAuthMessage("");

            const username = (document.getElementById("name")?.value || "").trim();
            const email = (document.getElementById("email")?.value || "").trim();
            const password1 = document.getElementById("password1")?.value || "";
            const password2 = document.getElementById("password2")?.value || "";

            try {
                const res = await window.apiClient.post("/api/auth/signup/", {
                    username,
                    email,
                    password1,
                    password2,
                });
                sessionStorage.setItem(
                    FLASH_KEY,
                    JSON.stringify({
                        message: res.message || "Account created! Please log in.",
                        type: "success",
                    })
                );
                window.location.href = "login.html";
            } catch (err) {
                showAuthMessage(err.message || "Could not create account.");
            }
        });
    }

    setupLoginForm();
    setupSignupForm();
})();
