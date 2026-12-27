/* Checkout: validates the form, refreshes prices, then creates an order request. */
(function () {
  "use strict";

  const state = { items: [], submitting: false };
  const els = {};

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function depositFor(price) {
    return Math.ceil((Number(price) * 0.3) / 100) * 100;
  }

  function totals() {
    const subtotal = state.items.reduce(function (sum, item) {
      return sum + (Number(item.price) || 0);
    }, 0);
    const days = state.items.reduce(function (sum, item) {
      return sum + (Number(item.delivery_days || item.days) || 0);
    }, 0);
    const deposit = depositFor(subtotal);
    return { subtotal: subtotal, deposit: deposit, balance: subtotal - deposit, days: days };
  }

  function updateSummary() {
    const sums = totals();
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
  }

  function renderSummary() {
    if (!els.items) return;
    els.items.textContent = "";
    state.items.forEach(function (item) {
      const row = el("div", "checkout-item");
      const image = document.createElement("img");
      image.src = item.image || "/static/img/project-placeholder.svg";
      image.alt = "";
      image.loading = "lazy";
      const info = el("div");
      info.appendChild(el("strong", null, item.title));
      info.appendChild(el("span", null, (item.delivery_days || item.days) + " days · " + (item.category_name || item.category || "Project")));
      const price = el("b", null, PK.formatKes(item.price));
      row.appendChild(image);
      row.appendChild(info);
      row.appendChild(price);
      els.items.appendChild(row);
    });
    updateSummary();
  }

  function showEmpty() {
    if (els.layout) els.layout.hidden = true;
    if (els.empty) els.empty.hidden = false;
  }

  async function loadItems() {
    const saved = PK.readCart();
    if (!saved.length) {
      showEmpty();
      return;
    }
    try {
      const response = await fetch("/api/projects?ids=" + saved.map(function (item) { return item.id; }).join(","), {
        headers: { Accept: "application/json" },
        credentials: "same-origin",
      });
      if (!response.ok) throw new Error("Could not load your cart.");
      const data = await response.json();
      const byId = new Map();
      (data.projects || []).forEach(function (project) { byId.set(Number(project.id), project); });
      state.items = saved
        .map(function (item) { return byId.get(Number(item.id)); })
        .filter(Boolean);
      if (!state.items.length) {
        showEmpty();
        return;
      }
      PK.writeCart(
        state.items.map(function (item) {
          return {
            id: item.id,
            slug: item.slug,
            title: item.title,
            price: item.price,
            days: item.delivery_days,
            image: item.image,
            demo_url: item.demo_url,
            category: item.category_name,
          };
        })
      );
      renderSummary();
    } catch (error) {
      state.items = saved;
      renderSummary();
      PK.showToast("Prices could not be refreshed. Please reload before submitting.", "error");
    }
  }

  function showError(message) {
    if (!els.error) return;
    els.error.textContent = message;
    els.error.hidden = false;
    els.error.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  function clearError() {
    if (els.error) {
      els.error.hidden = true;
      els.error.textContent = "";
    }
    document.querySelectorAll(".field input, .field textarea").forEach(function (input) {
      input.classList.remove("is-invalid");
    });
  }

  function validate() {
    clearError();
    const name = els.name.value.trim();
    const phone = els.phone.value.trim();
    const email = els.email.value.trim();
    const consent = els.consent.checked;

    if (name.length < 2) {
      els.name.classList.add("is-invalid");
      els.name.focus();
      showError("Please enter your full name.");
      return false;
    }
    if (phone.replace(/\D/g, "").length < 9) {
      els.phone.classList.add("is-invalid");
      els.phone.focus();
      showError("Enter a valid phone number, for example 0727 303 107.");
      return false;
    }
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(email)) {
      els.email.classList.add("is-invalid");
      els.email.focus();
      showError("Enter a valid email address, for example you@example.com.");
      return false;
    }
    if (!consent) {
      els.consent.focus();
      showError("Please tick the box to confirm you understand this is a request, not a payment.");
      return false;
    }
    if (!state.items.length) {
      showError("Your cart is empty. Add a project before checking out.");
      return false;
    }
    return true;
  }

  function setSubmitting(submitting) {
    state.submitting = submitting;
    if (!els.submit) return;
    els.submit.disabled = submitting;
    els.submit.classList.toggle("is-loading", submitting);
    const label = els.submit.querySelector("span");
    if (label) label.textContent = submitting ? "Sending your request…" : "Place my request";
  }

  async function submitOrder(event) {
    event.preventDefault();
    if (state.submitting || !validate()) return;
    setSubmitting(true);
    clearError();

    const payload = {
      name: els.name.value.trim(),
      phone: els.phone.value.trim(),
      email: els.email.value.trim(),
      company: els.company.value.trim(),
      notes: els.notes.value.trim(),
      consent: els.consent.checked,
      website_url: els.honeypot ? els.honeypot.value : "",
      items: state.items.map(function (item) { return item.id; }),
    };

    try {
      const response = await fetch("/api/orders", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        credentials: "same-origin",
        body: JSON.stringify(payload),
      });
      const data = await response.json().catch(function () { return {}; });
      if (!response.ok) {
        throw new Error(data.error || "Could not send your request. Please try again.");
      }
      const ref = data.order && data.order.ref;
      if (!ref) throw new Error("The request was saved but no reference was returned.");
      window.location.assign("/success/" + encodeURIComponent(ref) + "?new=1");
    } catch (error) {
      setSubmitting(false);
      showError(error.message || "Could not send your request. Check your connection and try again.");
    }
  }

  function init() {
    if (!window.PK) return;
    els.layout = document.getElementById("checkout-layout");
    els.empty = document.getElementById("checkout-empty");
    els.items = document.getElementById("checkout-items");
    els.form = document.getElementById("checkout-form");
    els.error = document.getElementById("checkout-error");
    els.submit = document.getElementById("checkout-submit");
    els.name = document.getElementById("checkout-name");
    els.phone = document.getElementById("checkout-phone");
    els.email = document.getElementById("checkout-email");
    els.company = document.getElementById("checkout-company");
    els.notes = document.getElementById("checkout-notes");
    els.consent = document.getElementById("checkout-consent");
    els.honeypot = els.form ? els.form.querySelector('[name="website_url"]') : null;

    if (els.form) els.form.addEventListener("submit", submitOrder);
    window.addEventListener("storage", function (event) {
      if (event.key === PK.storageKey) window.location.reload();
    });
    loadItems();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
