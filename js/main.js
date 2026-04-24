const page = document.body.dataset.page;

if (page === "auth" && typeof initAuth === "function") void initAuth();
if (page === "dashboard" && typeof initDashboard === "function") void initDashboard();
if (page === "booking" && typeof initBooking === "function") void initBooking();
if (page === "checkout" && typeof initCheckout === "function") void initCheckout();
