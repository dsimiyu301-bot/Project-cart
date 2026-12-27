/* Project detail page enhancements. Cart actions are handled by store.js. */
(function () {
  "use strict";

  function init() {
    const mainImage = document.querySelector(".project-gallery-main img");
    if (mainImage) {
      mainImage.addEventListener("error", function () {
        if (mainImage.dataset.fallbackApplied) return;
        mainImage.dataset.fallbackApplied = "1";
        mainImage.src = "/static/img/project-placeholder.svg";
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
