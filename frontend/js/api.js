(function () {
    class ApiError extends Error {
        constructor(message, status, data) {
            super(message);
            this.name = "ApiError";
            this.status = status;
            this.data = data;
        }
    }

    let csrfTokenCache = null;

    function getBaseUrl() {
        const base = window.APP_CONFIG?.API_BASE_URL || "";
        if (!base) {
            throw new ApiError(
                "Backend API URL is not configured. Set BACKEND_API_URL in Vercel or js/env.js.",
                0,
                null
            );
        }
        return base;
    }

    async function ensureCsrfToken() {
        if (csrfTokenCache) {
            return csrfTokenCache;
        }
        const res = await fetch(`${getBaseUrl()}/api/auth/csrf/`, {
            method: "GET",
            credentials: "include",
        });
        if (!res.ok) {
            throw new ApiError("Failed to initialize CSRF token.", res.status, null);
        }
        const data = await res.json();
        csrfTokenCache = data.csrfToken;
        return csrfTokenCache;
    }

    async function request(path, options = {}) {
        const method = (options.method || "GET").toUpperCase();
        const headers = new Headers(options.headers || {});
        const isFormData = options.body instanceof FormData;

        if (!isFormData && options.body && !headers.has("Content-Type")) {
            headers.set("Content-Type", "application/json");
        }

        if (!["GET", "HEAD", "OPTIONS", "TRACE"].includes(method)) {
            const token = await ensureCsrfToken();
            if (token) {
                headers.set("X-CSRFToken", token);
            }
        }

        const response = await fetch(`${getBaseUrl()}${path}`, {
            method,
            headers,
            body:
                options.body && !isFormData && typeof options.body !== "string"
                    ? JSON.stringify(options.body)
                    : options.body,
            credentials: "include",
        });

        let data = null;
        const contentType = response.headers.get("content-type") || "";
        if (contentType.includes("application/json")) {
            data = await response.json();
        }

        if (!response.ok) {
            const message =
                (data && (data.error || data.detail || data.message)) ||
                `Request failed with status ${response.status}`;
            throw new ApiError(message, response.status, data);
        }

        return data;
    }

    window.apiClient = {
        ApiError,
        get: (path) => request(path, { method: "GET" }),
        post: (path, body) => request(path, { method: "POST", body }),
        refreshCsrf: async () => {
            csrfTokenCache = null;
            return ensureCsrfToken();
        },
    };
})();
