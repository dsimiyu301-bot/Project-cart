/* Custom project brief form. */
(function () {
  "use strict";

  const els = {};
  let submitting = false;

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
    document.querySelectorAll("#custom-form .is-invalid").forEach(function (node) {
      node.classList.remove("is-invalid");
    });
  }

  function validate() {
    clearError();
    if (els.name.value.trim().length < 2) {
      els.name.classList.add("is-invalid");
      els.name.focus();
      showError("Please enter your full name.");
      return false;
    }
    if (els.phone.value.replace(/\D/g, "").length < 9) {
      els.phone.classList.add("is-invalid");
      els.phone.focus();
      showError("Enter a valid phone number, for example 0727 303 107.");
      return false;
    }
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(els.email.value.trim())) {
      els.email.classList.add("is-invalid");
      els.email.focus();
      showError("Enter a valid email address.");
      return false;
    }
    if (!els.type.value) {
      els.type.focus();
      showError("Choose the type of project you need.");
      return false;
    }
    if (!els.budget.value) {
      els.budget.focus();
      showError("Choose a budget range. “Not sure yet” is fine.");
      return false;
    }
    if (!els.timeline.value) {
      els.timeline.focus();
      showError("Choose a timeline.");
      return false;
    }
    if (els.details.value.trim().length < 20) {
      els.details.classList.add("is-invalid");
      els.details.focus();
      showError("Please describe the project in at least 20 characters.");
      return false;
    }
    if (!els.consent.checked) {
      els.consent.focus();
      showError("Please tick the box to allow Daniel to contact you about this brief.");
      return false;
    }
    return true;
  }

  function setSubmitting(value) {
    submitting = value;
    if (!els.submit) return;
    els.submit.disabled = value;
    els.submit.classList.toggle("is-loading", value);
    const label = els.submit.querySelector("span");
    if (label) label.textContent = value ? "Sending your brief…" : "Send my project brief";
  }

  async function submit(event) {
    event.preventDefault();
    if (submitting || !validate()) return;
    setSubmitting(true);

    const payload = {
      name: els.name.value.trim(),
      phone: els.phone.value.trim(),
      email: els.email.value.trim(),
      project_type: els.type.value,
      budget: els.budget.value,
      timeline: els.timeline.value,
      details: els.details.value.trim(),
      consent: els.consent.checked,
      website_url: els.honeypot ? els.honeypot.value : "",
    };

    try {
      const response = await fetch("/api/requests", {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        credentials: "same-origin",
        body: JSON.stringify(payload),
      });
      const data = await response.json().catch(function () { return {}; });
      if (!response.ok) throw new Error(data.error || "Could not send your brief. Please try again.");

      if (els.formWrap) els.formWrap.hidden = true;
      if (els.success) {
        els.success.hidden = false;
        els.ref.textContent = data.ref || "";
        els.wa.href = data.whatsapp_url || "#";
        els.success.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    } catch (error) {
      setSubmitting(false);
      showError(error.message || "Could not send your brief. Check your connection and try again.");
    }
  }

  function init() {
    els.form = document.getElementById("custom-form");
    if (!els.form) return;
    els.formWrap = document.getElementById("custom-form-wrap");
    els.success = document.getElementById("custom-success");
    els.ref = document.getElementById("custom-ref");
    els.wa = document.getElementById("custom-wa");
    els.error = document.getElementById("custom-error");
    els.submit = document.getElementById("custom-submit");
    els.name = document.getElementById("custom-name");
    els.phone = document.getElementById("custom-phone");
    els.email = document.getElementById("custom-email");
    els.type = document.getElementById("custom-type");
    els.budget = document.getElementById("custom-budget");
    els.timeline = document.getElementById("custom-timeline");
    els.details = document.getElementById("custom-details");
    els.consent = document.getElementById("custom-consent");
    els.honeypot = els.form.querySelector('[name="website_url"]');
    els.form.addEventListener("submit", submit);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
