/* Project cart page. Prices are refreshed from the server before display. */
(function () {
  "use strict";

  let state = { items: [], busy: true };
  let suppressRefresh = false;

  const els = {};

  function qs(name) {
    return document.querySelector('[data-cart-page] ' + name) || document.querySelector(name);
  }

  function makeIcon(name, className) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("class", "icon " + (className || ""));
    svg.setAttribute("aria-hidden", "true");
    const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
    use.setAttribute("href", "#icon-" + name);
    svg.appendChild(use);
    return svg;
  }

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function projectHref(slug) {
    return "/project/" + encodeURIComponent(slug || "");
  }

  function validDemoUrl(value) {
    try {
      const url = new URL(value);
      return url.protocol === "https:" && Boolean(url.hostname);
    } catch (error) {
      return false;
    }
  }

  function getItems() {
    return state.items;
  }

  function depositFor(price) {
    return Math.ceil((Number(price) * 0.3) / 100) * 100;
  }

  function totals(items) {
    const subtotal = items.reduce(function (sum, item) {
      return sum + (Number(item.price) || 0);
    }, 0);
    const days = items.reduce(function (sum, item) {
      return sum + (Number(item.delivery_days || item.days) || 0);
    }, 0);
    const deposit = depositFor(subtotal);
    return { subtotal: subtotal, deposit: deposit, balance: subtotal - deposit, days: days };
  }

  function setCheckoutEnabled(enabled) {
    if (!els.checkout) return;
    if (enabled) {
      els.checkout.href = els.checkout.dataset.href || "/checkout";
      els.checkout.removeAttribute("aria-disabled");
      els.checkout.classList.remove("is-disabled");
    } else {
      els.checkout.dataset.href = els.checkout.getAttribute("href") || "/checkout";
      els.checkout.removeAttribute("href");
      els.checkout.setAttribute("aria-disabled", "true");
      els.checkout.classList.add("is-disabled");
    }
  }

  function updateSummary() {
    const items = getItems();
    const sums = totals(items);
    document.querySelectorAll("[data-summary-count]").forEach(function (node) {
      node.textContent = String(items.length);
    });
    document.querySelectorAll("[data-cart-item-count]").forEach(function (node) {
      node.textContent = String(items.length);
    });
    document.querySelectorAll("[data-summary-subtotal]").forEach(function (node) {
      node.textContent = PK.formatKes(sums.subtotal);
    });
    document.querySelectorAll("[data-summary-deposit]").forEach(function (node) {
      node.textContent = PK.formatKes(sums.deposit);
    });
    document.querySelectorAll("[data-summary-balance]").forEach(function (node) {
      node.textContent = PK.formatKes(sums.balance);
    });
    document.querySelectorAll("[data-summary-days]").forEach(function (node) {
      node.textContent = sums.days + (sums.days === 1 ? " day" : " days");
    });
    setCheckoutEnabled(items.length > 0);
  }

  function buildCartItem(item) {
    const article = el("article", "cart-item");
    const imageLink = el("a", "cart-item-media");
    imageLink.href = projectHref(item.slug);
    imageLink.setAttribute("aria-label", "View " + item.title);
    const image = document.createElement("img");
    image.src = item.image || "/static/img/project-placeholder.svg";
    image.alt = item.title + " preview";
    image.loading = "lazy";
    image.addEventListener("error", function () {
      if (image.dataset.fallbackApplied) return;
      image.dataset.fallbackApplied = "1";
      image.src = "/static/img/project-placeholder.svg";
    });
    imageLink.appendChild(image);

    const info = el("div", "cart-item-info");
    const category = el("span", "project-category", item.category_name || item.category || "Project package");
    const titleLink = el("a", "cart-item-title", item.title);
    titleLink.href = projectHref(item.slug);
    const tagline = el("p", "cart-item-tagline", item.tagline || "Fixed-price website or system package.");
    const meta = el("div", "cart-item-meta");

    const days = Number(item.delivery_days || item.days) || 0;
    const daysSpan = el("span");
    daysSpan.appendChild(makeIcon("clock", "icon-14"));
    daysSpan.appendChild(document.createTextNode(days + " days estimated"));
    meta.appendChild(daysSpan);

    const depositSpan = el("span");
    depositSpan.appendChild(makeIcon("credit-card", "icon-14"));
    depositSpan.appendChild(document.createTextNode(PK.formatKes(depositFor(item.price)) + " deposit"));
    meta.appendChild(depositSpan);

    if (item.revisions !== undefined) {
      const revisionSpan = el("span");
      revisionSpan.appendChild(makeIcon("layers", "icon-14"));
      revisionSpan.appendChild(document.createTextNode(item.revisions + " revision" + (Number(item.revisions) === 1 ? "" : "s")));
      meta.appendChild(revisionSpan);
    }

    info.appendChild(category);
    info.appendChild(titleLink);
    info.appendChild(tagline);
    info.appendChild(meta);

    const side = el("div", "cart-item-side");
    const price = el("strong", null, PK.formatKes(item.price));
    const priceNote = el("small", null, "Starting package price");
    const actions = el("div");
    if (validDemoUrl(item.demo_url)) {
      const demo = el("a", "cart-item-link", "View live project");
      demo.href = item.demo_url;
      demo.target = "_blank";
      demo.rel = "noopener noreferrer";
      demo.appendChild(makeIcon("arrow-right", "icon-12"));
      actions.appendChild(demo);
    }
    const details = el("a", "cart-item-link", "View details");
    details.href = projectHref(item.slug);
    details.appendChild(makeIcon("arrow-right", "icon-12"));
    const remove = el("button", "cart-remove");
    remove.type = "button";
    remove.dataset.remove = String(item.id);
    remove.setAttribute("aria-label", "Remove " + item.title + " from cart");
    remove.appendChild(makeIcon("trash", "icon-14"));
    remove.appendChild(document.createTextNode("Remove"));
    actions.appendChild(details);
    actions.appendChild(remove);
    side.appendChild(price);
    side.appendChild(priceNote);
    side.appendChild(actions);

    article.appendChild(imageLink);
    article.appendChild(info);
    article.appendChild(side);
    return article;
  }

  function renderItems() {
    const items = getItems();
    if (!els.items) return;
    els.items.textContent = "";
    items.forEach(function (item) {
      els.items.appendChild(buildCartItem(item));
    });
    updateSummary();
  }

  function showEmpty() {
    if (els.loading) els.loading.hidden = true;
    if (els.items) {
      els.items.hidden = true;
      els.items.textContent = "";
    }
    if (els.empty) els.empty.hidden = false;
    updateSummary();
    PK.updateBadges(0);
  }

  function showCart() {
    if (els.loading) els.loading.hidden = true;
    if (els.empty) els.empty.hidden = true;
    if (els.items) els.items.hidden = false;
    renderItems();
  }

  function syncStorageFromServer(items) {
    suppressRefresh = true;
    PK.writeCart(
      items.map(function (item) {
        return {
          id: item.id,
          slug: item.slug,
          title: item.title,
          price: item.price,
          days: item.delivery_days,
          image: item.image,
          demo_url: item.demo_url,
          category: item.category_name || item.category,
          addedAt: item.addedAt,
        };
      })
    );
    suppressRefresh = false;
  }

  async function loadCart() {
    const local = PK.readCart();
    PK.updateBadges(local.length);

    if (!local.length) {
      state.items = [];
      state.busy = false;
      showEmpty();
      return;
    }

    try {
      const response = await fetch("/api/projects?ids=" + local.map(function (item) { return item.id; }).join(","), {
        headers: { Accept: "application/json" },
        credentials: "same-origin",
      });
      if (!response.ok) throw new Error("Could not refresh cart prices.");
      const data = await response.json();
      const byId = new Map();
      (data.projects || []).forEach(function (project) { byId.set(Number(project.id), project); });

      const refreshed = [];
      let removed = 0;
      local.forEach(function (saved) {
        const project = byId.get(Number(saved.id));
        if (project) {
          refreshed.push(project);
        } else {
          removed += 1;
        }
      });

      state.items = refreshed;
      state.busy = false;
      syncStorageFromServer(refreshed);

      if (!refreshed.length) {
        showEmpty();
        PK.showToast("Those projects are no longer available. Your cart was cleared.", "error");
        return;
      }
      showCart();
      if (removed > 0) {
        PK.showToast(removed + " unavailable project" + (removed === 1 ? " was" : "s were") + " removed from your cart.");
      }
    } catch (error) {
      // The server may be temporarily unreachable. Keep the saved snapshot usable.
      state.items = local;
      state.busy = false;
      showCart();
      PK.showToast("Showing saved prices. Refresh before checkout to confirm them.", "error");
    }
  }

  function init() {
    if (!window.PK) return;
    els.loading = qs("#cart-loading");
    els.items = qs("#cart-items");
    els.empty = qs("#cart-empty");
    els.checkout = qs("#checkout-btn");

    if (els.items) {
      els.items.addEventListener("click", function (event) {
        const button = event.target.closest("[data-remove]");
        if (!button) return;
        const id = Number(button.dataset.remove);
        state.items = state.items.filter(function (item) { return Number(item.id) !== id; });
        PK.removeItem(id);
        if (!state.items.length) {
          showEmpty();
        } else {
          renderItems();
        }
        PK.showToast("Project removed from your cart.");
      });
    }

    window.addEventListener("storage", function (event) {
      if (event.key === PK.storageKey) window.location.reload();
    });

    loadCart();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
