/* Shared cart engine + tiny UI helpers for ProjectKart. */
(function () {
  "use strict";

  const STORAGE_KEY = "projectkart_cart_v1";
  const DEPOSIT_RATE = 0.3;

  function safeParse(value) {
    try {
      const parsed = JSON.parse(value);
      return Array.isArray(parsed) ? parsed : [];
    } catch (error) {
      return [];
    }
  }

  function normaliseItem(raw) {
    if (!raw || typeof raw !== "object") return null;
    const id = Number(raw.id);
    if (!Number.isInteger(id) || id <= 0) return null;
    const price = Number(raw.price);
    const days = Number(raw.days ?? raw.delivery_days);
    return {
      id: id,
      slug: String(raw.slug || ""),
      title: String(raw.title || "Project package"),
      price: Number.isFinite(price) && price >= 0 ? price : 0,
      days: Number.isFinite(days) && days > 0 ? days : 0,
      image: String(raw.image || ""),
      demo_url: String(raw.demo_url || ""),
      category: String(raw.category || ""),
      addedAt: raw.addedAt || new Date().toISOString(),
    };
  }

  function readCart() {
    const raw = safeParse(window.localStorage.getItem(STORAGE_KEY));
    const seen = new Set();
    const items = [];
    raw.forEach(function (entry) {
      const item = normaliseItem(entry);
      if (item && !seen.has(item.id)) {
        seen.add(item.id);
        items.push(item);
      }
    });
    return items;
  }

  function writeCart(items) {
    const clean = (Array.isArray(items) ? items : [])
      .map(normaliseItem)
      .filter(Boolean)
      .slice(0, 10);
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(clean));
    updateBadges(clean.length);
    document.dispatchEvent(
      new CustomEvent("pk:cart-updated", { detail: { items: clean } })
    );
    return clean;
  }

  function addItem(project) {
    const item = normaliseItem(project);
    if (!item) return { added: false, reason: "invalid" };
    const items = readCart();
    if (items.some(function (existing) { return existing.id === item.id; })) {
      return { added: false, reason: "exists", items: items };
    }
    if (items.length >= 10) {
      return { added: false, reason: "limit", items: items };
    }
    items.push(item);
    writeCart(items);
    return { added: true, items: items, item: item };
  }

  function removeItem(id) {
    const items = readCart().filter(function (item) {
      return item.id !== Number(id);
    });
    return writeCart(items);
  }

  function clearCart() {
    window.localStorage.removeItem(STORAGE_KEY);
    updateBadges(0);
    document.dispatchEvent(
      new CustomEvent("pk:cart-updated", { detail: { items: [] } })
    );
  }

  function formatKes(value) {
    const number = Number(value) || 0;
    return "KSh " + number.toLocaleString("en-KE", { maximumFractionDigits: 0 });
  }

  function depositFor(price) {
    return Math.ceil((Number(price) * DEPOSIT_RATE) / 100) * 100;
  }

  function totals(items) {
    const list = Array.isArray(items) ? items : readCart();
    const subtotal = list.reduce(function (sum, item) {
      return sum + (Number(item.price) || 0);
    }, 0);
    const days = list.reduce(function (sum, item) {
      return sum + (Number(item.days) || 0);
    }, 0);
    const deposit = Math.ceil((subtotal * DEPOSIT_RATE) / 100) * 100;
    return {
      count: list.length,
      subtotal: subtotal,
      deposit: deposit,
      balance: Math.max(0, subtotal - deposit),
      days: days,
    };
  }

  function updateBadges(count) {
    const total = typeof count === "number" ? count : readCart().length;
    document.querySelectorAll("[data-cart-count]").forEach(function (badge) {
      badge.textContent = String(total);
      badge.hidden = total === 0;
    });
  }

  let toastTimer = null;
  function showToast(message, type) {
    const toast = document.getElementById("toast") || document.getElementById("admin-toast");
    if (!toast) return;
    window.clearTimeout(toastTimer);
    toast.textContent = message;
    toast.className = "toast" + (type ? " is-" + type : "");
    toast.hidden = false;
    window.requestAnimationFrame(function () {
      toast.hidden = false;
    });
    toastTimer = window.setTimeout(function () {
      toast.hidden = true;
    }, 3400);
  }

  document.addEventListener("click", function (event) {
    const addButton = event.target.closest("[data-add-to-cart]");
    if (addButton) {
      event.preventDefault();
      const project = {
        id: addButton.dataset.id,
        slug: addButton.dataset.slug,
        title: addButton.dataset.title,
        price: addButton.dataset.price,
        days: addButton.dataset.days,
        image: addButton.dataset.image,
        demo_url: addButton.dataset.demoUrl,
        category: addButton.dataset.category,
      };
      const result = addItem(project);
      if (result.added) {
        showToast(project.title + " was added to your project cart.", "success");
      } else if (result.reason === "exists") {
        showToast("That project is already in your cart. Open the cart to review it.");
      } else if (result.reason === "limit") {
        showToast("You can request up to 10 projects at a time.", "error");
      } else {
        showToast("Could not add that project. Please refresh and try again.", "error");
      }
      return;
    }

    const clearButton = event.target.closest("[data-clear-cart]");
    if (clearButton) {
      event.preventDefault();
      clearCart();
      showToast("Your project cart was cleared.");
    }
  });

  function init() {
    updateBadges();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }

  window.PK = {
    storageKey: STORAGE_KEY,
    readCart: readCart,
    writeCart: writeCart,
    addItem: addItem,
    removeItem: removeItem,
    clearCart: clearCart,
    totals: totals,
    formatKes: formatKes,
    depositFor: depositFor,
    updateBadges: updateBadges,
    showToast: showToast,
    depositRate: DEPOSIT_RATE,
  };
})();
