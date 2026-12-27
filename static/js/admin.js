/* ProjectKart admin dashboard. */
(function () {
  "use strict";

  const STATUS_LABELS = {
    new: "New",
    contacted: "Contacted",
    in_progress: "In progress",
    delivered: "Delivered",
    cancelled: "Cancelled",
    closed: "Closed",
  };
  const ORDER_STATUSES = ["new", "contacted", "in_progress", "delivered", "cancelled"];
  const REQUEST_STATUSES = ["new", "contacted", "closed"];
  const VIEW_META = {
    overview: ["Overview", "Everything happening in your project shop."],
    projects: ["Projects", "Manage the packages clients see in the shop."],
    orders: ["Orders", "Follow up on requests and keep every build moving."],
    requests: ["Custom briefs", "Scopes that need a personal reply."],
    settings: ["Settings", "Account access and store information."],
  };

  const state = {
    csrf: "",
    projects: [],
    orders: [],
    requests: [],
    stats: null,
    view: "overview",
    projectQuery: "",
    orderFilter: "",
    openOrderId: null,
    openRequestId: null,
  };

  const els = {};

  function qs(selector, root) {
    return (root || document).querySelector(selector);
  }

  function qsa(selector, root) {
    return Array.from((root || document).querySelectorAll(selector));
  }

  function h(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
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

  function formatKes(value) {
    const number = Number(value) || 0;
    return "KSh " + number.toLocaleString("en-KE", { maximumFractionDigits: 0 });
  }

  function parseDate(value) {
    if (!value) return null;
    let text = String(value);
    if (/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}/.test(text)) {
      text = text.replace(" ", "T") + "Z";
    }
    const date = new Date(text);
    return Number.isNaN(date.getTime()) ? null : date;
  }

  function formatDate(value) {
    const date = parseDate(value);
    if (!date) return "—";
    return new Intl.DateTimeFormat("en-KE", {
      day: "2-digit",
      month: "short",
      year: "numeric",
    }).format(date);
  }

  function statusLabel(status) {
    return STATUS_LABELS[status] || String(status || "").replace(/_/g, " ");
  }

  function badge(status) {
    return h("span", "admin-status-badge badge-" + status, statusLabel(status));
  }

  function emptyRow(colspan, message) {
    const row = document.createElement("tr");
    const cell = h("td", "admin-empty-cell", message);
    cell.colSpan = colspan;
    row.appendChild(cell);
    return row;
  }

  let toastTimer = null;
  function showToast(message, type) {
    const toast = document.getElementById("admin-toast");
    if (!toast) return;
    window.clearTimeout(toastTimer);
    toast.textContent = message;
    toast.className = "toast" + (type ? " is-" + type : "");
    toast.hidden = false;
    toastTimer = window.setTimeout(function () {
      toast.hidden = true;
    }, 3600);
  }

  async function api(path, options) {
    const opts = Object.assign({ credentials: "same-origin" }, options || {});
    opts.headers = Object.assign({ Accept: "application/json" }, opts.headers || {});
    const method = (opts.method || "GET").toUpperCase();
    if (method !== "GET" && method !== "HEAD") {
      opts.headers["X-CSRF-Token"] = state.csrf;
    }
    if (opts.body && typeof opts.body !== "string") {
      opts.headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(opts.body);
    }

    let response;
    try {
      response = await fetch(path, opts);
    } catch (error) {
      throw new Error("Network error. Check your connection and try again.");
    }
    const data = await response.json().catch(function () { return {}; });
    if (response.status === 401 && path.indexOf("/login") === -1) {
      window.location.assign("/admin/login");
      throw new Error("Your session has expired.");
    }
    if (!response.ok) {
      throw new Error(data.error || "The request could not be completed.");
    }
    return data;
  }

  /* View switching ------------------------------------------------------- */

  function setView(name) {
    if (!VIEW_META[name]) return;
    state.view = name;
    qsa("[data-admin-panel]").forEach(function (panel) {
      const active = panel.dataset.adminPanel === name;
      panel.hidden = !active;
      panel.classList.toggle("is-active", active);
    });
    qsa(".admin-nav-item").forEach(function (button) {
      button.classList.toggle("is-active", button.dataset.adminView === name);
    });
    const meta = VIEW_META[name];
    if (els.title) els.title.textContent = meta[0];
    if (els.subtitle) els.subtitle.textContent = meta[1];
    closeSidebar();
    if (window.matchMedia("(max-width: 760px)").matches) {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }

  function openSidebar() {
    if (!els.sidebar) return;
    els.sidebar.classList.add("is-open");
    if (els.overlay) els.overlay.hidden = false;
  }

  function closeSidebar() {
    if (!els.sidebar) return;
    els.sidebar.classList.remove("is-open");
    if (els.overlay) els.overlay.hidden = true;
  }

  /* Modals --------------------------------------------------------------- */

  function openModal(modal) {
    if (!modal) return;
    modal.hidden = false;
    document.body.classList.add("modal-open");
  }

  function closeModal(modal) {
    if (!modal) return;
    modal.hidden = true;
    if (!qsa(".admin-modal").some(function (item) { return !item.hidden; })) {
      document.body.classList.remove("modal-open");
    }
  }

  function closeAllModals() {
    qsa(".admin-modal").forEach(function (modal) { modal.hidden = true; });
    document.body.classList.remove("modal-open");
  }

  /* Stats ---------------------------------------------------------------- */

  function renderStats() {
    if (!state.stats) return;
    const stats = state.stats;
    qsa("[data-stat]").forEach(function (node) {
      const key = node.dataset.stat;
      if (key === "pipeline") {
        node.textContent = formatKes(stats.pipeline);
      } else if (stats[key] !== undefined) {
        node.textContent = String(stats[key]);
      }
    });
    const navProjects = qs('[data-nav-count="projects"]');
    const navOrders = qs('[data-nav-count="new-orders"]');
    const navRequests = qs('[data-nav-count="new-requests"]');
    if (navProjects) navProjects.textContent = String(stats.projects || 0);
    if (navOrders) navOrders.textContent = String(stats.new_orders || 0);
    if (navRequests) navRequests.textContent = String(stats.new_requests || 0);
    const notify = qs("[data-notify-dot]");
    if (notify) notify.hidden = !(stats.new_orders > 0 || stats.new_requests > 0);
  }

  async function loadStats() {
    const data = await api("/api/admin/stats");
    state.stats = data.stats;
    renderStats();
  }

  /* Recent orders -------------------------------------------------------- */

  function renderRecentOrders() {
    if (!els.recentOrders) return;
    els.recentOrders.textContent = "";
    const recent = state.orders.slice(0, 5);
    if (!recent.length) {
      els.recentOrders.appendChild(emptyRow(4, "No order requests yet."));
      return;
    }
    recent.forEach(function (order) {
      const row = document.createElement("tr");
      const refCell = document.createElement("td");
      const openButton = h("button", "table-link", order.ref);
      openButton.type = "button";
      openButton.dataset.viewOrder = String(order.id);
      refCell.appendChild(openButton);
      refCell.appendChild(h("span", "table-sub", formatDate(order.created_at)));

      const client = h("div", "admin-order-client");
      client.appendChild(h("strong", null, order.name));
      client.appendChild(h("span", null, order.phone));
      const clientCell = document.createElement("td");
      clientCell.appendChild(client);

      const valueCell = h("td", "table-amount", formatKes(order.subtotal));
      const statusCell = document.createElement("td");
      statusCell.appendChild(badge(order.status));

      row.appendChild(refCell);
      row.appendChild(clientCell);
      row.appendChild(valueCell);
      row.appendChild(statusCell);
      els.recentOrders.appendChild(row);
    });
  }

  /* Projects ------------------------------------------------------------- */

  function visibleProjects() {
    const needle = state.projectQuery.trim().toLowerCase();
    if (!needle) return state.projects;
    return state.projects.filter(function (project) {
      return (
        project.title.toLowerCase().indexOf(needle) !== -1 ||
        project.category_name.toLowerCase().indexOf(needle) !== -1 ||
        project.slug.toLowerCase().indexOf(needle) !== -1
      );
    });
  }

  function renderProjects() {
    if (!els.projectsTable) return;
    const projects = visibleProjects();
    els.projectsTable.textContent = "";
    const countNode = qs("[data-project-count]");
    if (countNode) {
      countNode.textContent = projects.length + (projects.length === 1 ? " project" : " projects");
    }
    if (!projects.length) {
      els.projectsTable.appendChild(
        emptyRow(7, state.projects.length ? "No projects match that search." : "No projects yet. Add your first package.")
      );
      return;
    }

    projects.forEach(function (project) {
      const row = document.createElement("tr");

      const projectCell = document.createElement("td");
      const projectWrap = h("div", "admin-project-cell");
      const image = document.createElement("img");
      image.className = "admin-project-thumb";
      image.src = project.image || "/static/img/project-placeholder.svg";
      image.alt = "";
      image.loading = "lazy";
      image.addEventListener("error", function () {
        image.src = "/static/img/project-placeholder.svg";
      });
      const textWrap = h("div");
      textWrap.appendChild(h("strong", null, project.title));
      textWrap.appendChild(h("span", null, "/" + project.slug));
      projectWrap.appendChild(image);
      projectWrap.appendChild(textWrap);
      projectCell.appendChild(projectWrap);

      const categoryCell = h("td", null, project.category_name);
      const priceCell = h("td", "table-amount", formatKes(project.price));
      const deliveryCell = h("td", null, project.delivery_days + " days");

      const visibilityCell = document.createElement("td");
      visibilityCell.appendChild(
        h("span", "admin-status-badge " + (project.active ? "badge-active" : "badge-hidden"), project.active ? "Live" : "Hidden")
      );

      const featuredCell = document.createElement("td");
      if (project.featured) {
        featuredCell.appendChild(h("span", "admin-status-badge badge-featured", "Featured"));
      } else {
        featuredCell.appendChild(h("span", "table-sub", "—"));
      }

      const actionsCell = document.createElement("td");
      actionsCell.className = "align-right";
      const actions = h("div", "admin-actions");
      const edit = h("button", "admin-icon-btn");
      edit.type = "button";
      edit.dataset.editProject = String(project.id);
      edit.setAttribute("aria-label", "Edit " + project.title);
      edit.appendChild(makeIcon("edit"));
      const remove = h("button", "admin-icon-btn danger");
      remove.type = "button";
      remove.dataset.deleteProject = String(project.id);
      remove.setAttribute("aria-label", "Delete " + project.title);
      remove.appendChild(makeIcon("trash"));
      actions.appendChild(edit);
      actions.appendChild(remove);
      actionsCell.appendChild(actions);

      row.appendChild(projectCell);
      row.appendChild(categoryCell);
      row.appendChild(priceCell);
      row.appendChild(deliveryCell);
      row.appendChild(visibilityCell);
      row.appendChild(featuredCell);
      row.appendChild(actionsCell);
      els.projectsTable.appendChild(row);
    });
  }

  async function loadProjects() {
    const data = await api("/api/admin/projects");
    state.projects = data.projects || [];
    renderProjects();
  }

  function slugify(value) {
    return String(value)
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "")
      .slice(0, 80);
  }

  let slugTouched = false;

  function openProjectEditor(project) {
    const form = els.projectForm;
    if (!form) return;
    form.reset();
    const error = qs("#project-error");
    if (error) error.hidden = true;
    slugTouched = Boolean(project);
    form.elements.id.value = project ? String(project.id) : "";
    form.elements.title.value = project ? project.title : "";
    form.elements.slug.value = project ? project.slug : "";
    form.elements.category_slug.value = project ? project.category_slug : (form.elements.category_slug.options[0] || {}).value || "";
    form.elements.tagline.value = project ? project.tagline : "";
    form.elements.description.value = project ? project.description : "";
    form.elements.price.value = project ? project.price : "";
    form.elements.old_price.value = project && project.old_price ? project.old_price : "";
    form.elements.delivery_days.value = project ? project.delivery_days : "";
    form.elements.revisions.value = project ? project.revisions : 2;
    form.elements.support_days.value = project ? project.support_days : 30;
    form.elements.badge.value = project && project.badge ? project.badge : "";
    form.elements.image.value = project ? project.image : "";
    form.elements.demo_url.value = project ? project.demo_url || "" : "";
    form.elements.tech.value = project ? project.tech_list.join(", ") : "";
    form.elements.features.value = project ? project.feature_list.join("\n") : "";
    form.elements.featured.checked = Boolean(project && project.featured);
    form.elements.active.checked = project ? Boolean(project.active) : true;

    const title = document.getElementById("project-modal-title");
    if (title) title.textContent = project ? "Edit project" : "Add project";
    const submit = document.getElementById("project-submit");
    if (submit) {
      const label = submit.lastChild;
      if (label && label.nodeType === Node.TEXT_NODE) {
        label.textContent = project ? " Save changes" : " Save project";
      }
    }
    openModal(els.projectModal);
    window.setTimeout(function () {
      if (form.elements.title) form.elements.title.focus();
    }, 80);
  }

  async function saveProject(event) {
    event.preventDefault();
    const form = els.projectForm;
    if (!form) return;
    const error = qs("#project-error");
    if (error) error.hidden = true;
    const submit = document.getElementById("project-submit");
    const id = form.elements.id.value;
    const features = form.elements.features.value
      .split("\n")
      .map(function (line) { return line.trim(); })
      .filter(Boolean);
    if (!features.length) {
      if (error) {
        error.textContent = "Add at least one feature (one per line).";
        error.hidden = false;
      }
      form.elements.features.focus();
      return;
    }
    const payload = {
      title: form.elements.title.value.trim(),
      slug: form.elements.slug.value.trim(),
      category_slug: form.elements.category_slug.value,
      tagline: form.elements.tagline.value.trim(),
      description: form.elements.description.value.trim(),
      price: Number(form.elements.price.value),
      old_price: form.elements.old_price.value ? Number(form.elements.old_price.value) : "",
      delivery_days: Number(form.elements.delivery_days.value),
      revisions: Number(form.elements.revisions.value),
      support_days: Number(form.elements.support_days.value),
      badge: form.elements.badge.value.trim(),
      image: form.elements.image.value.trim(),
      demo_url: form.elements.demo_url.value.trim(),
      tech: form.elements.tech.value.split(",").map(function (item) { return item.trim(); }).filter(Boolean),
      features: features,
      featured: form.elements.featured.checked,
      active: form.elements.active.checked,
    };

    submit.disabled = true;
    submit.classList.add("is-loading");
    try {
      let data;
      if (id) {
        data = await api("/api/admin/projects/" + encodeURIComponent(id), { method: "PUT", body: payload });
        const index = state.projects.findIndex(function (project) { return project.id === Number(id); });
        if (index !== -1) state.projects[index] = data.project;
      } else {
        data = await api("/api/admin/projects", { method: "POST", body: payload });
        state.projects.unshift(data.project);
      }
      closeModal(els.projectModal);
      renderProjects();
      await loadStats();
      showToast(id ? "Project updated." : "Project added to the shop.", "success");
    } catch (requestError) {
      if (error) {
        error.textContent = requestError.message;
        error.hidden = false;
        error.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    } finally {
      submit.disabled = false;
      submit.classList.remove("is-loading");
    }
  }

  async function deleteProject(project) {
    if (!window.confirm("Delete “" + project.title + "”? This cannot be undone. Existing orders keep their snapshot.")) {
      return;
    }
    try {
      await api("/api/admin/projects/" + encodeURIComponent(project.id), { method: "DELETE" });
      state.projects = state.projects.filter(function (item) { return item.id !== project.id; });
      renderProjects();
      await loadStats();
      showToast("Project deleted.", "success");
    } catch (error) {
      showToast(error.message, "error");
    }
  }

  /* Orders --------------------------------------------------------------- */

  function statusSelect(statuses, current, dataAttribute, id) {
    const select = h("select", "admin-status-select");
    select.setAttribute(dataAttribute, String(id));
    select.setAttribute("aria-label", "Update status");
    statuses.forEach(function (value) {
      const option = document.createElement("option");
      option.value = value;
      option.textContent = statusLabel(value);
      if (value === current) option.selected = true;
      select.appendChild(option);
    });
    return select;
  }

  function renderOrders() {
    if (!els.ordersTable) return;
    const filtered = state.orders.filter(function (order) {
      return !state.orderFilter || order.status === state.orderFilter;
    });
    els.ordersTable.textContent = "";
    const count = qs("[data-order-count]");
    if (count) count.textContent = filtered.length + (filtered.length === 1 ? " order" : " orders");
    if (!filtered.length) {
      els.ordersTable.appendChild(
        emptyRow(8, state.orders.length ? "No orders with that status." : "No order requests yet.")
      );
      return;
    }

    filtered.forEach(function (order) {
      const row = document.createElement("tr");

      const refCell = document.createElement("td");
      const refButton = h("button", "table-link table-ref", order.ref);
      refButton.type = "button";
      refButton.dataset.viewOrder = String(order.id);
      refCell.appendChild(refButton);
      refCell.appendChild(h("span", "table-sub", formatDate(order.created_at)));

      const clientCell = document.createElement("td");
      const client = h("div", "admin-order-client");
      client.appendChild(h("strong", null, order.name));
      client.appendChild(h("span", null, order.phone));
      clientCell.appendChild(client);

      const itemCell = document.createElement("td");
      itemCell.appendChild(h("strong", null, String(order.items.length) + (order.items.length === 1 ? " project" : " projects")));
      if (order.items.length) {
        itemCell.appendChild(h("span", "table-sub", order.items[0].title));
      }

      const valueCell = h("td", "table-amount", formatKes(order.subtotal));
      const depositCell = h("td", null, formatKes(order.deposit));

      const statusCell = document.createElement("td");
      statusCell.appendChild(statusSelect(ORDER_STATUSES, order.status, "data-order-status", order.id));

      const dateCell = h("td", null, formatDate(order.created_at));

      const actionsCell = document.createElement("td");
      actionsCell.className = "align-right";
      const actions = h("div", "admin-actions");
      const view = h("button", "admin-icon-btn");
      view.type = "button";
      view.dataset.viewOrder = String(order.id);
      view.setAttribute("aria-label", "View order " + order.ref);
      view.appendChild(makeIcon("eye"));
      actions.appendChild(view);
      actionsCell.appendChild(actions);

      row.appendChild(refCell);
      row.appendChild(clientCell);
      row.appendChild(itemCell);
      row.appendChild(valueCell);
      row.appendChild(depositCell);
      row.appendChild(statusCell);
      row.appendChild(dateCell);
      row.appendChild(actionsCell);
      els.ordersTable.appendChild(row);
    });
  }

  async function loadOrders() {
    const data = await api("/api/admin/orders");
    state.orders = data.orders || [];
    renderOrders();
    renderRecentOrders();
  }

  async function updateOrderStatus(select) {
    const id = Number(select.dataset.orderStatus);
    const order = state.orders.find(function (item) { return item.id === id; });
    if (!order) return;
    const previous = order.status;
    const next = select.value;
    if (next === previous) return;
    select.disabled = true;
    try {
      await api("/api/admin/orders/" + encodeURIComponent(id), {
        method: "PATCH",
        body: { status: next },
      });
      order.status = next;
      renderOrders();
      renderRecentOrders();
      if (state.openOrderId === id) openOrderDetails(order, true);
      await loadStats();
      showToast("Order marked " + statusLabel(next).toLowerCase() + ".", "success");
    } catch (error) {
      select.value = previous;
      select.disabled = false;
      showToast(error.message, "error");
    }
  }

  function buildContactGrid(rows) {
    const grid = h("div", "order-detail-contact");
    rows.forEach(function (row) {
      if (!row[1]) return;
      const cell = h("div");
      cell.appendChild(h("span", null, row[0]));
      if (row[2]) {
        const link = document.createElement("a");
        link.href = row[2];
        link.className = "table-link";
        link.textContent = row[1];
        cell.appendChild(link);
      } else {
        cell.appendChild(h("strong", null, row[1]));
      }
      grid.appendChild(cell);
    });
    return grid;
  }

  function openOrderDetails(order, keepOpen) {
    if (!els.orderDetail) return;
    state.openOrderId = order.id;
    els.orderDetail.textContent = "";
    const ref = qs("[data-order-modal-ref]");
    if (ref) ref.textContent = order.ref + " · " + formatDate(order.created_at);

    const top = h("div", "order-detail-top");
    top.appendChild(badge(order.status));
    top.appendChild(h("span", "admin-status-badge badge-active", order.timeline_days + " days"));
    top.appendChild(h("span", "admin-status-badge badge-featured", order.items.length + (order.items.length === 1 ? " project" : " projects")));
    els.orderDetail.appendChild(top);

    els.orderDetail.appendChild(
      buildContactGrid([
        ["Client", order.name],
        ["Phone", order.phone, "tel:" + order.phone],
        ["Email", order.email, "mailto:" + order.email],
        ["Business", order.company],
        ["Received", formatDate(order.created_at)],
        ["Reference", order.ref],
      ])
    );

    const items = h("div", "order-detail-items");
    order.items.forEach(function (item) {
      const line = h("div", "order-detail-item");
      line.appendChild(h("span", null, item.title + " · " + item.delivery_days + " days"));
      line.appendChild(h("b", null, formatKes(item.price)));
      items.appendChild(line);
    });
    els.orderDetail.appendChild(items);

    const totals = h("div", "order-detail-totals");
    const rows = [
      ["Subtotal", formatKes(order.subtotal)],
      ["Deposit to start", formatKes(order.deposit)],
      ["Balance", formatKes(order.subtotal - order.deposit)],
      ["Build time", order.timeline_days + " days"],
    ];
    rows.forEach(function (row) {
      const line = h("div");
      line.appendChild(h("span", null, row[0]));
      line.appendChild(h("strong", null, row[1]));
      totals.appendChild(line);
    });
    const total = h("div", "order-total");
    total.appendChild(h("span", null, "Order value"));
    total.appendChild(h("strong", null, formatKes(order.subtotal)));
    totals.appendChild(total);
    els.orderDetail.appendChild(totals);

    if (order.notes) {
      const notes = h("div", "order-detail-notes");
      notes.appendChild(h("span", null, "Client notes"));
      notes.appendChild(h("p", null, order.notes));
      els.orderDetail.appendChild(notes);
    }

    const statusRow = h("div", "order-detail-status");
    statusRow.appendChild(h("label", null, "Update status"));
    statusRow.appendChild(statusSelect(ORDER_STATUSES, order.status, "data-order-status", order.id));
    els.orderDetail.appendChild(statusRow);

    if (els.orderWa) els.orderWa.href = order.whatsapp_url || "#";
    if (!keepOpen) openModal(els.orderModal);
  }

  function openRequestDetails(request, keepOpen) {
    if (!els.requestDetail) return;
    state.openRequestId = request.id;
    els.requestDetail.textContent = "";
    const ref = qs("[data-request-modal-ref]");
    if (ref) ref.textContent = request.ref + " · " + formatDate(request.created_at);

    const top = h("div", "request-detail-tags");
    [request.project_type, request.budget, request.timeline].forEach(function (tag) {
      if (tag) top.appendChild(h("span", null, tag));
    });
    els.requestDetail.appendChild(top);

    const contact = h("div", "request-detail-contact");
    [
      ["Client", request.name],
      ["Phone", request.phone],
      ["Email", request.email],
      ["Received", formatDate(request.created_at)],
      ["Reference", request.ref],
      ["Status", statusLabel(request.status)],
    ].forEach(function (row) {
      const cell = h("div");
      cell.appendChild(h("span", null, row[0]));
      cell.appendChild(h("strong", null, row[1]));
      contact.appendChild(cell);
    });
    els.requestDetail.appendChild(contact);

    const notes = h("div", "request-detail-notes");
    notes.appendChild(h("span", null, "Project brief"));
    notes.appendChild(h("p", null, request.details));
    els.requestDetail.appendChild(notes);

    const statusRow = h("div", "order-detail-status");
    statusRow.appendChild(h("label", null, "Update status"));
    statusRow.appendChild(statusSelect(REQUEST_STATUSES, request.status, "data-request-status", request.id));
    els.requestDetail.appendChild(statusRow);

    if (els.requestWa) {
      const digits = String(request.phone || "").replace(/\D/g, "");
      const message = "Hello " + request.name + ", this is Daniel from ProjectKart. Thank you for your custom project brief (" + request.ref + "). I have read it and would like to confirm a few details.";
      els.requestWa.href = "https://wa.me/" + digits + "?text=" + encodeURIComponent(message);
    }
    if (!keepOpen) openModal(els.requestModal);
  }

  /* Requests ------------------------------------------------------------- */

  function renderRequests() {
    if (!els.requestsTable) return;
    els.requestsTable.textContent = "";
    const count = qs("[data-request-count]");
    if (count) count.textContent = state.requests.length + (state.requests.length === 1 ? " brief" : " briefs");
    if (!state.requests.length) {
      els.requestsTable.appendChild(emptyRow(8, "No custom briefs yet."));
      return;
    }

    state.requests.forEach(function (request) {
      const row = document.createElement("tr");

      const refCell = document.createElement("td");
      const refButton = h("button", "table-link table-ref", request.ref);
      refButton.type = "button";
      refButton.dataset.viewRequest = String(request.id);
      refCell.appendChild(refButton);
      refCell.appendChild(h("span", "table-sub", formatDate(request.created_at)));

      const clientCell = document.createElement("td");
      const client = h("div", "admin-order-client");
      client.appendChild(h("strong", null, request.name));
      client.appendChild(h("span", null, request.phone));
      clientCell.appendChild(client);

      const typeCell = h("td", null, request.project_type || "—");
      const budgetCell = h("td", null, request.budget || "—");
      const timelineCell = h("td", null, request.timeline || "—");

      const statusCell = document.createElement("td");
      statusCell.appendChild(statusSelect(REQUEST_STATUSES, request.status, "data-request-status", request.id));

      const dateCell = h("td", null, formatDate(request.created_at));

      const actionsCell = document.createElement("td");
      actionsCell.className = "align-right";
      const actions = h("div", "admin-actions");
      const view = h("button", "admin-icon-btn");
      view.type = "button";
      view.dataset.viewRequest = String(request.id);
      view.setAttribute("aria-label", "View brief " + request.ref);
      view.appendChild(makeIcon("eye"));
      actions.appendChild(view);
      actionsCell.appendChild(actions);

      row.appendChild(refCell);
      row.appendChild(clientCell);
      row.appendChild(typeCell);
      row.appendChild(budgetCell);
      row.appendChild(timelineCell);
      row.appendChild(statusCell);
      row.appendChild(dateCell);
      row.appendChild(actionsCell);
      els.requestsTable.appendChild(row);
    });
  }

  async function loadRequests() {
    const data = await api("/api/admin/requests");
    state.requests = data.requests || [];
    renderRequests();
  }

  async function updateRequestStatus(select) {
    const id = Number(select.dataset.requestStatus);
    const request = state.requests.find(function (item) { return item.id === id; });
    if (!request) return;
    const previous = request.status;
    const next = select.value;
    if (next === previous) return;
    select.disabled = true;
    try {
      await api("/api/admin/requests/" + encodeURIComponent(id), {
        method: "PATCH",
        body: { status: next },
      });
      request.status = next;
      renderRequests();
      if (state.openRequestId === id) openRequestDetails(request, true);
      await loadStats();
      showToast("Brief marked " + statusLabel(next).toLowerCase() + ".", "success");
    } catch (error) {
      select.value = previous;
      select.disabled = false;
      showToast(error.message, "error");
    }
  }

  /* Password ------------------------------------------------------------- */

  async function changePassword(event) {
    event.preventDefault();
    const form = document.getElementById("password-form");
    const error = document.getElementById("password-error");
    const submit = document.getElementById("password-submit");
    if (!form || !submit) return;
    if (error) error.hidden = true;
    const current = form.elements.current_password.value;
    const next = form.elements.new_password.value;
    const confirm = form.elements.confirm_password.value;
    if (next.length < 8) {
      error.textContent = "The new password must be at least 8 characters.";
      error.hidden = false;
      return;
    }
    if (next !== confirm) {
      error.textContent = "The new password and confirmation do not match.";
      error.hidden = false;
      return;
    }
    submit.disabled = true;
    try {
      await api("/api/admin/password", {
        method: "POST",
        body: { current_password: current, new_password: next },
      });
      form.reset();
      showToast("Password updated. Use the new password next time.", "success");
    } catch (requestError) {
      if (error) {
        error.textContent = requestError.message;
        error.hidden = false;
      }
    } finally {
      submit.disabled = false;
    }
  }

  /* Logout --------------------------------------------------------------- */

  async function logout() {
    try {
      await api("/api/admin/logout", { method: "POST" });
    } catch (error) {
      // Redirect regardless; clearing the server session is best-effort.
    }
    window.location.assign("/admin/login");
  }

  /* Events --------------------------------------------------------------- */

  function bindEvents() {
    qsa("[data-admin-view]").forEach(function (button) {
      button.addEventListener("click", function () {
        setView(button.dataset.adminView);
      });
    });
    qsa("[data-admin-logout]").forEach(function (button) {
      button.addEventListener("click", logout);
    });
    qsa("[data-new-project]").forEach(function (button) {
      button.addEventListener("click", function () { openProjectEditor(null); });
    });
    qsa("[data-close-project-modal]").forEach(function (button) {
      button.addEventListener("click", function () { closeModal(els.projectModal); });
    });
    qsa("[data-close-order-modal]").forEach(function (button) {
      button.addEventListener("click", function () { closeModal(els.orderModal); state.openOrderId = null; });
    });
    qsa("[data-close-request-modal]").forEach(function (button) {
      button.addEventListener("click", function () { closeModal(els.requestModal); state.openRequestId = null; });
    });

    if (els.sidebarOpen) els.sidebarOpen.addEventListener("click", openSidebar);
    qsa("[data-admin-sidebar-close]").forEach(function (button) {
      button.addEventListener("click", closeSidebar);
    });

    if (els.projectForm) {
      els.projectForm.addEventListener("submit", saveProject);
      const titleInput = els.projectForm.elements.title;
      const slugInput = els.projectForm.elements.slug;
      if (titleInput && slugInput) {
        titleInput.addEventListener("input", function () {
          if (!els.projectForm.elements.id.value && !slugTouched) {
            slugInput.value = slugify(titleInput.value);
          }
        });
        slugInput.addEventListener("input", function () {
          slugTouched = slugInput.value.trim().length > 0;
        });
      }
    }

    if (els.projectSearch) {
      els.projectSearch.addEventListener("input", function () {
        state.projectQuery = els.projectSearch.value;
        renderProjects();
      });
    }

    if (els.orderFilter) {
      els.orderFilter.addEventListener("change", function () {
        state.orderFilter = els.orderFilter.value;
        renderOrders();
      });
    }

    qsa("[data-refresh-orders]").forEach(function (button) {
      button.addEventListener("click", async function () {
        try {
          await loadOrders();
          await loadStats();
          showToast("Orders refreshed.");
        } catch (error) {
          showToast(error.message, "error");
        }
      });
    });
    qsa("[data-refresh-requests]").forEach(function (button) {
      button.addEventListener("click", async function () {
        try {
          await loadRequests();
          showToast("Custom briefs refreshed.");
        } catch (error) {
          showToast(error.message, "error");
        }
      });
    });

    document.addEventListener("click", function (event) {
      const editButton = event.target.closest("[data-edit-project]");
      if (editButton) {
        const project = state.projects.find(function (item) { return item.id === Number(editButton.dataset.editProject); });
        if (project) openProjectEditor(project);
        return;
      }
      const deleteButton = event.target.closest("[data-delete-project]");
      if (deleteButton) {
        const project = state.projects.find(function (item) { return item.id === Number(deleteButton.dataset.deleteProject); });
        if (project) deleteProject(project);
        return;
      }
      const orderButton = event.target.closest("[data-view-order]");
      if (orderButton) {
        const order = state.orders.find(function (item) { return item.id === Number(orderButton.dataset.viewOrder); });
        if (order) openOrderDetails(order, false);
        return;
      }
      const requestButton = event.target.closest("[data-view-request]");
      if (requestButton) {
        const request = state.requests.find(function (item) { return item.id === Number(requestButton.dataset.viewRequest); });
        if (request) openRequestDetails(request, false);
      }
    });

    document.addEventListener("change", function (event) {
      if (event.target.matches("[data-order-status]")) updateOrderStatus(event.target);
      if (event.target.matches("[data-request-status]")) updateRequestStatus(event.target);
    });

    const passwordForm = document.getElementById("password-form");
    if (passwordForm) passwordForm.addEventListener("submit", changePassword);

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") {
        closeAllModals();
        closeSidebar();
      }
    });
  }

  /* Init ----------------------------------------------------------------- */

  async function init() {
    if (!document.body.matches("[data-admin-page]")) return;
    const meta = qs('meta[name="csrf-token"]');
    state.csrf = meta ? meta.content : "";

    els.title = qs("[data-admin-title]");
    els.subtitle = qs("[data-admin-subtitle]");
    els.sidebar = document.getElementById("admin-sidebar");
    els.overlay = qs(".admin-overlay");
    els.sidebarOpen = qs("[data-admin-sidebar-open]");
    els.recentOrders = qs("[data-recent-orders]");
    els.projectsTable = qs("[data-projects-table]");
    els.ordersTable = qs("[data-orders-table]");
    els.requestsTable = qs("[data-requests-table]");
    els.projectSearch = qs("[data-project-search]");
    els.orderFilter = qs("[data-order-filter]");
    els.projectForm = document.getElementById("project-form");
    els.projectModal = document.getElementById("project-modal");
    els.orderModal = document.getElementById("order-modal");
    els.requestModal = document.getElementById("request-modal");
    els.orderDetail = qs("[data-order-detail]");
    els.requestDetail = qs("[data-request-detail]");
    els.orderWa = qs("[data-order-wa]");
    els.requestWa = qs("[data-request-wa]");

    bindEvents();

    try {
      const me = await api("/api/admin/me");
      state.csrf = me.csrf_token || state.csrf;
      const results = await Promise.allSettled([
        api("/api/admin/stats"),
        api("/api/admin/projects"),
        api("/api/admin/orders"),
        api("/api/admin/requests"),
      ]);
      if (results[0].status === "fulfilled") {
        state.stats = results[0].value.stats;
      }
      if (results[1].status === "fulfilled") {
        state.projects = results[1].value.projects || [];
      }
      if (results[2].status === "fulfilled") {
        state.orders = results[2].value.orders || [];
      }
      if (results[3].status === "fulfilled") {
        state.requests = results[3].value.requests || [];
      }
      renderStats();
      renderRecentOrders();
      renderProjects();
      renderOrders();
      renderRequests();
      if (results.some(function (result) { return result.status === "rejected"; })) {
        showToast("Some dashboard data could not load. Refresh to try again.", "error");
      }
    } catch (error) {
      showToast(error.message, "error");
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
