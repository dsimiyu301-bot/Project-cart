/* Success page: clear the cart only for a freshly submitted order. */
(function () {
  "use strict";

  function init() {
    const page = document.querySelector("[data-success-page]");
    if (!page || !window.PK) return;

    if (page.dataset.newOrder === "true") {
      PK.clearCart();
      PK.updateBadges(0);
      if (window.history && window.history.replaceState) {
        window.history.replaceState({}, "", window.location.pathname);
      }
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
