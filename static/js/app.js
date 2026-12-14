document.addEventListener("DOMContentLoaded", () => {
    // Sidebar mobile drawer toggle
    const sidebar = document.getElementById("appSidebar");
    const backdrop = document.getElementById("sidebarBackdrop");
    const toggleBtn = document.getElementById("sidebarToggleBtn");

    if (toggleBtn && sidebar && backdrop) {
        const closeSidebar = () => {
            sidebar.classList.remove("show");
            backdrop.classList.remove("show");
        };
        toggleBtn.addEventListener("click", () => {
            sidebar.classList.toggle("show");
            backdrop.classList.toggle("show");
        });
        backdrop.addEventListener("click", closeSidebar);
    }

    // Reusable Delete Confirmation Modal
    const deleteModalEl = document.getElementById("confirmDeleteModal");
    if (deleteModalEl) {
        const deleteModal = new bootstrap.Modal(deleteModalEl);
        const deleteForm = document.getElementById("confirmDeleteForm");
        const deleteMessage = document.getElementById("confirmDeleteMessage");

        document.querySelectorAll("[data-delete-url]").forEach((btn) => {
            btn.addEventListener("click", () => {
                deleteForm.setAttribute("action", btn.getAttribute("data-delete-url"));
                const label = btn.getAttribute("data-delete-label") || "this record";
                deleteMessage.textContent = `Are you sure you want to permanently delete ${label}? This action cannot be undone.`;
                deleteModal.show();
            });
        });
    }

    // Auto-dismiss non-error flash alerts smoothly after 6 seconds
    document.querySelectorAll(".alert.auto-dismiss").forEach((alertEl) => {
        setTimeout(() => {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alertEl);
            bsAlert.close();
        }, 6000);
    });
});
