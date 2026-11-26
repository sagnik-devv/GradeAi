document.addEventListener("DOMContentLoaded", () => {
    // Current Year
    const curYear = document.getElementById("current-year");
    if (curYear) curYear.textContent = new Date().getFullYear();

    // Ensure loader is hidden on load
    const pageLoader = document.getElementById("page-loader");
    if (pageLoader) {
        pageLoader.classList.add("hidden");
    }
});

// Always ensure loader is hidden if user navigates back using browser history
if (typeof window !== "undefined" && window.addEventListener) {
    window.addEventListener("pageshow", () => {
        const pageLoader = document.getElementById("page-loader");
        if (pageLoader) {
            pageLoader.classList.add("hidden");
        }
    });
}
