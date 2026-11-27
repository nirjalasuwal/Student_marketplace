(function () {
    const rawUrl =
        (window.ENV && window.ENV.BACKEND_API_URL) ||
        document.querySelector('meta[name="backend-api-url"]')?.getAttribute("content") ||
        "";

    const normalizedUrl = rawUrl.trim().replace(/\/+$/, "");

    window.APP_CONFIG = {
        API_BASE_URL: normalizedUrl,
    };
})();
