/* Small storefront enhancements. */
(function () {
  "use strict";

  function init() {
    document.querySelectorAll("[data-auto-submit]").forEach(function (select) {
      select.addEventListener("change", function () {
        if (select.form) select.form.submit();
      });
    });

    // Keep broken images from leaving empty grey boxes.
    document.querySelectorAll("img").forEach(function (image) {
      image.addEventListener("error", function () {
        if (image.dataset.fallbackApplied) return;
        image.dataset.fallbackApplied = "1";
        image.src = "/static/img/project-placeholder.svg";
      });
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
