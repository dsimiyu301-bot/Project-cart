/* Admin sign-in page. */
(function () {
  "use strict";

  const form = document.getElementById("admin-login-form");
  const email = document.getElementById("admin-email");
  const password = document.getElementById("admin-password");
  const submit = document.getElementById("admin-login-submit");
  const errorBox = document.getElementById("admin-login-error");
  let submitting = false;

  function showError(message) {
    if (!errorBox) return;
    errorBox.textContent = message;
    errorBox.hidden = false;
  }

  function clearError() {
    if (errorBox) {
      errorBox.hidden = true;
      errorBox.textContent = "";
    }
  }

  function setSubmitting(value) {
    submitting = value;
    if (!submit) return;
    submit.disabled = value;
    submit.classList.toggle("is-loading", value);
    const label = submit.querySelector("span");
    if (label) label.textContent = value ? "Signing in…" : "Sign in securely";
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (submitting) return;
    clearError();
    if (!email.value.trim() || !password.value) {
      showError("Enter your admin email and password.");
      return;
    }
    setSubmitting(true);
    try {
      const response = await fetch("/api/admin/login", {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        credentials: "same-origin",
        body: JSON.stringify({
          email: email.value.trim(),
          password: password.value,
        }),
      });
      const data = await response.json().catch(function () { return {}; });
      if (!response.ok) throw new Error(data.error || "Could not sign in. Please try again.");
      window.location.assign(data.redirect || "/admin");
    } catch (error) {
      setSubmitting(false);
      showError(error.message || "Could not sign in. Check your connection and try again.");
      password.focus();
      password.select();
    }
  }

  function init() {
    if (form) form.addEventListener("submit", handleSubmit);

    document.querySelectorAll("[data-toggle-password]").forEach(function (button) {
      button.addEventListener("click", function () {
        if (!password) return;
        const showing = password.type === "text";
        password.type = showing ? "password" : "text";
        button.setAttribute("aria-label", showing ? "Show password" : "Hide password");
        button.classList.toggle("is-showing", !showing);
      });
    });
  }

  init();
})();
