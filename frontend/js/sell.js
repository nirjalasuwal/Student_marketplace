(function () {
    const { authPromise, escapeHtml, showAlert, setFlashAlert } = window.MarketplaceLayout;

    function setupImagePreview() {
        const imageInput = document.getElementById("item-image");
        const uploadContent = document.getElementById("upload-content");
        const previewContainer = document.getElementById("image-preview-container");
        const imagePreview = document.getElementById("image-preview");
        const removeButton = document.getElementById("remove-image");

        if (!imageInput || !uploadContent || !previewContainer || !imagePreview || !removeButton) {
            return;
        }

        imageInput.addEventListener("change", function () {
            const file = this.files[0];
            if (file) {
                imagePreview.src = URL.createObjectURL(file);
                uploadContent.style.display = "none";
                previewContainer.style.display = "block";
            }
        });

        removeButton.addEventListener("click", function (event) {
            event.preventDefault();
            event.stopPropagation();
            imageInput.value = "";
            imagePreview.src = "";
            previewContainer.style.display = "none";
            uploadContent.style.display = "block";
        });
    }

    async function loadCategories() {
        const select = document.getElementById("item-category");
        if (!select) return;

        const data = await window.apiClient.get("/api/categories/");
        const options = (data.categories || [])
            .map(
                (cat) =>
                    `<option value="${escapeHtml(cat.id)}">${escapeHtml(cat.name)}</option>`
            )
            .join("");

        select.innerHTML =
            `<option value="" disabled selected>Select a category</option>` + options;
    }

    function setupSellForm() {
        const form = document.getElementById("sell-form");
        if (!form) return;

        form.addEventListener("submit", async function (event) {
            event.preventDefault();
            const submitBtn = form.querySelector('button[type="submit"]');
            if (submitBtn) submitBtn.disabled = true;

            const formData = new FormData(form);
            const imageInput = document.getElementById("item-image");
            if (imageInput && imageInput.files.length === 0) {
                formData.delete("image");
            }

            try {
                const res = await window.apiClient.post("/api/products/create/", formData);
                setFlashAlert(res.message || "Item listed successfully!", "success");
                window.location.href = "browse.html";
            } catch (err) {
                showAlert(err.message || "Failed to list item.", "error");
                if (submitBtn) submitBtn.disabled = false;
            }
        });
    }

    function setupConnectPayPal() {
        const btn = document.getElementById("connect-paypal-btn");
        if (!btn) return;

        btn.addEventListener("click", async function () {
            btn.disabled = true;
            try {
                const res = await window.apiClient.get("/api/paypal/connect/?next=/sell.html");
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

    async function init() {
        const auth = await authPromise;
        if (!auth || !auth.authenticated) {
            window.location.href = `login.html?next=${encodeURIComponent("/sell.html")}`;
            return;
        }

        const connectedSection = document.getElementById("sell-connected-section");
        const onboardingSection = document.getElementById("sell-onboarding-section");

        if (auth.user && auth.user.paypal_connected) {
            if (connectedSection) connectedSection.style.display = "block";
            if (onboardingSection) onboardingSection.style.display = "none";
            setupImagePreview();
            setupSellForm();
            try {
                await loadCategories();
            } catch (err) {
                showAlert(err.message || "Failed to load categories.", "error");
            }
        } else {
            if (connectedSection) connectedSection.style.display = "none";
            if (onboardingSection) onboardingSection.style.display = "block";
            setupConnectPayPal();
        }
    }

    init();
})();
