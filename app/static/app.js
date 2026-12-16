const TOKEN_KEY = "stms_access_token";
const USER_KEY = "stms_user";

const state = {
  token: localStorage.getItem(TOKEN_KEY) || "",
  user: JSON.parse(localStorage.getItem(USER_KEY) || "null"),
  tickets: [],
  admins: [],
  users: [],
};

const els = {
  authView: document.getElementById("auth-view"),
  dashboardView: document.getElementById("dashboard-view"),
  sessionBar: document.getElementById("user-session-bar"),
  navUserName: document.getElementById("nav-user-name"),
  navUserRole: document.getElementById("nav-user-role"),
  profileBtn: document.getElementById("profile-btn"),
  logoutBtn: document.getElementById("logout-btn"),
  toastBanner: document.getElementById("toast-banner"),

  tabLogin: document.getElementById("tab-login"),
  tabRegister: document.getElementById("tab-register"),
  loginForm: document.getElementById("login-form"),
  registerForm: document.getElementById("register-form"),
  loginError: document.getElementById("login-error-summary"),
  registerError: document.getElementById("register-error-summary"),

  createTicketForm: document.getElementById("create-ticket-form"),
  ticketError: document.getElementById("ticket-error-summary"),
  ticketName: document.getElementById("ticket-customer-name"),
  ticketEmail: document.getElementById("ticket-email"),
  ticketSubject: document.getElementById("ticket-subject"),
  ticketPriority: document.getElementById("ticket-priority"),
  ticketDescription: document.getElementById("ticket-description"),

  ticketsHeading: document.getElementById("tickets-list-heading"),
  ticketsSubtitle: document.getElementById("tickets-subtitle"),
  filterStatus: document.getElementById("filter-status"),
  filterPriority: document.getElementById("filter-priority"),
  refreshBtn: document.getElementById("refresh-tickets-btn"),
  ticketsEmpty: document.getElementById("tickets-empty"),
  ticketsTableWrap: document.getElementById("tickets-table-wrap"),
  ticketsTbody: document.getElementById("tickets-tbody"),

  masterAdminPanel: document.getElementById("master-admin-panel"),
  refreshUsersBtn: document.getElementById("refresh-users-btn"),
  usersTbody: document.getElementById("users-tbody"),

  kpiTotal: document.getElementById("kpi-total"),
  kpiActive: document.getElementById("kpi-active"),
  kpiHigh: document.getElementById("kpi-high"),
  kpiClosed: document.getElementById("kpi-closed"),

  modal: document.getElementById("ticket-modal"),
  modalForm: document.getElementById("modal-edit-form"),
  modalError: document.getElementById("modal-error-summary"),
  modalTicketId: document.getElementById("modal-ticket-id"),
  modalDisplayId: document.getElementById("modal-display-id"),
  modalCreatedDate: document.getElementById("modal-created-date"),
  modalCustomerName: document.getElementById("modal-customer-name"),
  modalEmail: document.getElementById("modal-email"),
  modalSubject: document.getElementById("modal-subject"),
  modalPriority: document.getElementById("modal-priority"),
  modalStatus: document.getElementById("modal-status"),
  modalAssignee: document.getElementById("modal-assignee"),
  modalDescription: document.getElementById("modal-description"),
  modalAdminActions: document.getElementById("modal-admin-actions"),
  modalDeleteBtn: document.getElementById("modal-delete-btn"),
  closeModalBtn: document.getElementById("close-modal-btn"),
  modalCancelBtn: document.getElementById("modal-cancel-btn"),

  profileModal: document.getElementById("profile-modal"),
  profileForm: document.getElementById("profile-form"),
  profileError: document.getElementById("profile-error-summary"),
  profileId: document.getElementById("profile-id"),
  profileRole: document.getElementById("profile-role"),
  profileCreated: document.getElementById("profile-created"),
  profileCreatedCount: document.getElementById("profile-created-count"),
  profileAssignedCount: document.getElementById("profile-assigned-count"),
  profileName: document.getElementById("profile-name"),
  profileEmail: document.getElementById("profile-email"),
  profileCurrentPw: document.getElementById("profile-current-password"),
  profileNewPw: document.getElementById("profile-new-password"),
  closeProfileBtn: document.getElementById("close-profile-btn"),
  profileCancelBtn: document.getElementById("profile-cancel-btn"),
};

function showToast(message, isError = false) {
  els.toastBanner.textContent = message;
  els.toastBanner.className = isError ? "toast toast-error" : "toast";
  els.toastBanner.classList.remove("hidden");
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => {
    els.toastBanner.classList.add("hidden");
  }, 4500);
}

function setAlert(el, message) {
  if (!message) {
    el.textContent = "";
    el.classList.add("hidden");
    return;
  }
  el.textContent = message;
  el.classList.remove("hidden");
  el.focus();
}

function setFieldError(inputEl, errorElId, message) {
  const errEl = document.getElementById(errorElId);
  if (message) {
    inputEl.setAttribute("aria-invalid", "true");
    errEl.textContent = message;
  } else {
    inputEl.removeAttribute("aria-invalid");
    errEl.textContent = "";
  }
}

async function apiRequest(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (options.body && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  if (state.token) {
    headers.Authorization = `Bearer ${state.token}`;
  }

  const response = await fetch(path, { ...options, headers });
  const data = await response.json().catch(() => ({}));

  if (response.status === 401 && state.token && !path.startsWith("/auth/")) {
    clearSession();
    showToast("Your session expired. Please sign in again.", true);
    throw new Error(data.message || "Session expired.");
  }

  if (!response.ok) {
    throw new Error(data.message || data.error || "Request failed.");
  }
  return data;
}

function saveSession(token, user) {
  state.token = token;
  state.user = user;
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
  renderView();
}

function clearSession() {
  state.token = "";
  state.user = null;
  state.tickets = [];
  state.admins = [];
  state.users = [];
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
  renderView();
}

function switchAuthTab(mode) {
  const isLogin = mode === "login";
  els.tabLogin.classList.toggle("active", isLogin);
  els.tabRegister.classList.toggle("active", !isLogin);
  els.tabLogin.setAttribute("aria-selected", String(isLogin));
  els.tabRegister.setAttribute("aria-selected", String(!isLogin));
  els.loginForm.classList.toggle("hidden", !isLogin);
  els.registerForm.classList.toggle("hidden", isLogin);
  setAlert(els.loginError, "");
  setAlert(els.registerError, "");
}

function formatDate(iso) {
  if (!iso) return "-";
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString();
}

function createPill(text, prefix) {
  const span = document.createElement("span");
  const slug = String(text || "").toLowerCase().replace(/\s+/g, "-");
  span.className = `pill ${prefix}-${slug}`;
  span.textContent = text;
  return span;
}

function updateKpis(tickets) {
  els.kpiTotal.textContent = String(tickets.length);
  els.kpiActive.textContent = String(
    tickets.filter((t) => t.status === "Open" || t.status === "In Progress").length
  );
  els.kpiHigh.textContent = String(tickets.filter((t) => t.priority === "High").length);
  els.kpiClosed.textContent = String(tickets.filter((t) => t.status === "Closed").length);
}

function populateAssigneeSelect(selectedId, fallbackName) {
  els.modalAssignee.replaceChildren();
  const noneOpt = document.createElement("option");
  noneOpt.value = "";
  noneOpt.textContent = "Unassigned";
  els.modalAssignee.appendChild(noneOpt);

  let foundSelected = false;
  state.admins.forEach((admin) => {
    const opt = document.createElement("option");
    opt.value = String(admin.id);
    opt.textContent = `${admin.name} (${admin.email})`;
    if (selectedId && admin.id === selectedId) {
      foundSelected = true;
    }
    els.modalAssignee.appendChild(opt);
  });

  if (selectedId && !foundSelected && fallbackName) {
    const fallbackOpt = document.createElement("option");
    fallbackOpt.value = String(selectedId);
    fallbackOpt.textContent = fallbackName;
    els.modalAssignee.appendChild(fallbackOpt);
  }

  els.modalAssignee.value = selectedId ? String(selectedId) : "";
}

function renderTickets(tickets) {
  els.ticketsTbody.replaceChildren();
  updateKpis(tickets);

  if (!tickets.length) {
    els.ticketsEmpty.classList.remove("hidden");
    els.ticketsTableWrap.classList.add("hidden");
    return;
  }

  els.ticketsEmpty.classList.add("hidden");
  els.ticketsTableWrap.classList.remove("hidden");

  const isAdmin = state.user?.role === "Admin";

  tickets.forEach((ticket) => {
    const tr = document.createElement("tr");

    const idTd = document.createElement("td");
    idTd.textContent = `#${ticket.id}`;

    const subjectTd = document.createElement("td");
    subjectTd.className = "ticket-subject";
    subjectTd.textContent = ticket.subject;

    const customerTd = document.createElement("td");
    customerTd.className = "customer-cell";
    const nameSpan = document.createElement("span");
    nameSpan.textContent = ticket.customer_name;
    const emailSmall = document.createElement("small");
    emailSmall.textContent = ticket.email;
    customerTd.append(nameSpan, emailSmall);

    const assignedTd = document.createElement("td");
    if (ticket.assigned_to_name) {
      assignedTd.textContent = ticket.assigned_to_name;
    } else {
      const unassignedSpan = document.createElement("span");
      unassignedSpan.className = "unassigned-text";
      unassignedSpan.textContent = "Unassigned";
      assignedTd.appendChild(unassignedSpan);
    }

    const priorityTd = document.createElement("td");
    priorityTd.appendChild(createPill(ticket.priority, "pill"));

    const statusTd = document.createElement("td");
    statusTd.appendChild(createPill(ticket.status, "pill"));

    const dateTd = document.createElement("td");
    dateTd.textContent = formatDate(ticket.created_date);

    const actionsTd = document.createElement("td");
    const actionWrap = document.createElement("div");
    actionWrap.className = "row-actions";

    const viewBtn = document.createElement("button");
    viewBtn.type = "button";
    viewBtn.className = "btn btn-secondary btn-sm";
    viewBtn.textContent = isAdmin ? "Manage" : "View";
    viewBtn.addEventListener("click", () => openTicketModal(ticket.id));
    actionWrap.appendChild(viewBtn);

    if (isAdmin) {
      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "btn btn-danger btn-sm";
      delBtn.textContent = "Delete";
      delBtn.addEventListener("click", () => deleteTicket(ticket.id));
      actionWrap.appendChild(delBtn);
    }

    actionsTd.appendChild(actionWrap);
    tr.append(
      idTd,
      subjectTd,
      customerTd,
      assignedTd,
      priorityTd,
      statusTd,
      dateTd,
      actionsTd
    );
    els.ticketsTbody.appendChild(tr);
  });
}

function renderUsersTable(users) {
  els.usersTbody.replaceChildren();
  users.forEach((user) => {
    const tr = document.createElement("tr");

    const idTd = document.createElement("td");
    idTd.textContent = `#${user.id}`;

    const nameTd = document.createElement("td");
    nameTd.textContent = user.name;

    const emailTd = document.createElement("td");
    emailTd.textContent = user.email;

    const roleTd = document.createElement("td");
    const badge = document.createElement("span");
    if (user.is_master_admin) {
      badge.className = "role-badge role-master";
      badge.textContent = "Master Admin";
    } else if (user.role === "Admin") {
      badge.className = "role-badge role-admin";
      badge.textContent = "Admin";
    } else {
      badge.className = "role-badge role-customer";
      badge.textContent = "Customer";
    }
    roleTd.appendChild(badge);

    const actionTd = document.createElement("td");
    if (user.is_master_admin) {
      const locked = document.createElement("span");
      locked.className = "unassigned-text";
      locked.textContent = "Protected";
      actionTd.appendChild(locked);
    } else {
      const isCurrentlyAdmin = user.role === "Admin";
      const nextRole = isCurrentlyAdmin ? "Customer" : "Admin";
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = isCurrentlyAdmin ? "btn btn-danger btn-sm" : "btn btn-primary btn-sm";
      btn.textContent = isCurrentlyAdmin ? "Revoke Admin" : "Grant Admin";
      btn.addEventListener("click", () => changeUserRole(user.id, nextRole));
      actionTd.appendChild(btn);
    }

    tr.append(idTd, nameTd, emailTd, roleTd, actionTd);
    els.usersTbody.appendChild(tr);
  });
}

async function loadUsers() {
  if (!state.token || state.user?.role !== "Admin") return;
  const data = await apiRequest("/users");
  state.users = data.users || [];
  state.admins = state.users.filter((u) => u.role === "Admin");
  if (state.user?.is_master_admin) {
    renderUsersTable(state.users);
  }
}

async function changeUserRole(userId, newRole) {
  try {
    const data = await apiRequest(`/users/${userId}/role`, {
      method: "PUT",
      body: JSON.stringify({ role: newRole }),
    });
    showToast(data.message);
    await loadUsers();
    await loadTickets();
  } catch (err) {
    showToast(err.message, true);
  }
}

async function loadTickets() {
  if (!state.token) return;
  const params = new URLSearchParams();
  if (els.filterStatus.value) params.set("status", els.filterStatus.value);
  if (els.filterPriority.value) params.set("priority", els.filterPriority.value);

  const query = params.toString();
  const data = await apiRequest(`/tickets${query ? `?${query}` : ""}`);
  state.tickets = data.tickets || [];
  renderTickets(state.tickets);
}

async function openTicketModal(ticketId) {
  setAlert(els.modalError, "");
  try {
    const isAdmin = state.user?.role === "Admin";
    if (isAdmin && !state.admins.length) {
      await loadUsers();
    }

    const data = await apiRequest(`/tickets/${ticketId}`);
    const t = data.ticket;

    els.modalTicketId.value = String(t.id);
    els.modalDisplayId.textContent = String(t.id);
    els.modalCreatedDate.textContent = formatDate(t.created_date);
    els.modalCustomerName.value = t.customer_name;
    els.modalEmail.value = t.email;
    els.modalSubject.value = t.subject;
    els.modalPriority.value = t.priority;
    els.modalStatus.value = t.status;
    populateAssigneeSelect(t.assigned_to_id, t.assigned_to_name);
    els.modalDescription.value = t.description;

    [
      els.modalCustomerName,
      els.modalEmail,
      els.modalSubject,
      els.modalPriority,
      els.modalStatus,
      els.modalAssignee,
      els.modalDescription,
    ].forEach((input) => {
      input.disabled = !isAdmin;
    });

    els.modalAdminActions.classList.toggle("hidden", !isAdmin);
    document.getElementById("modal-title").textContent = isAdmin
      ? `Manage Ticket #${t.id}`
      : `Ticket #${t.id} Details`;

    els.modal.classList.remove("hidden");
    els.closeModalBtn.focus();
  } catch (err) {
    showToast(err.message, true);
  }
}

function closeTicketModal() {
  els.modal.classList.add("hidden");
}

async function openProfileModal() {
  setAlert(els.profileError, "");
  els.profileCurrentPw.value = "";
  els.profileNewPw.value = "";
  try {
    const data = await apiRequest("/users/me");
    const u = data.user;
    els.profileId.textContent = String(u.id);
    els.profileRole.textContent = u.is_master_admin ? "Master Admin" : u.role;
    els.profileCreated.textContent = formatDate(u.created_at);
    els.profileCreatedCount.textContent = String(u.tickets_created ?? 0);
    els.profileAssignedCount.textContent = String(u.tickets_assigned ?? 0);
    els.profileName.value = u.name || "";
    els.profileEmail.value = u.email || "";
    els.profileModal.classList.remove("hidden");
    els.closeProfileBtn.focus();
  } catch (err) {
    showToast(err.message, true);
  }
}

function closeProfileModal() {
  els.profileModal.classList.add("hidden");
}

async function deleteTicket(ticketId) {
  if (!window.confirm(`Delete Ticket #${ticketId}? This action cannot be undone.`)) {
    return;
  }
  try {
    await apiRequest(`/tickets/${ticketId}`, { method: "DELETE" });
    closeTicketModal();
    showToast(`Ticket #${ticketId} deleted.`);
    await loadTickets();
  } catch (err) {
    showToast(err.message, true);
  }
}

function renderView() {
  const isLoggedIn = Boolean(state.token && state.user);
  els.authView.classList.toggle("hidden", isLoggedIn);
  els.dashboardView.classList.toggle("hidden", !isLoggedIn);
  els.sessionBar.classList.toggle("hidden", !isLoggedIn);

  if (!isLoggedIn) return;

  const isAdmin = state.user.role === "Admin";
  const isMaster = Boolean(state.user.is_master_admin);
  els.navUserName.textContent = state.user.name;
  els.navUserRole.textContent = isMaster ? "Master Admin" : state.user.role;
  els.navUserRole.className = `role-badge ${
    isMaster ? "role-master" : isAdmin ? "role-admin" : "role-customer"
  }`;

  els.ticketsHeading.textContent = isAdmin ? "All Customer Tickets" : "My Service Tickets";
  els.ticketsSubtitle.textContent = isAdmin
    ? "Admin view: assign tickets, update details, change statuses, or delete tickets."
    : "Customer view: track status and assignee updates for your submitted tickets.";

  els.masterAdminPanel.classList.toggle("hidden", !isMaster);

  els.ticketName.value = state.user.name || "";
  els.ticketEmail.value = state.user.email || "";

  if (isAdmin) {
    loadUsers().catch((err) => showToast(err.message, true));
  }
  loadTickets().catch((err) => showToast(err.message, true));
}

// Event Listeners
els.tabLogin.addEventListener("click", () => switchAuthTab("login"));
els.tabRegister.addEventListener("click", () => switchAuthTab("register"));
els.profileBtn.addEventListener("click", openProfileModal);
els.logoutBtn.addEventListener("click", () => {
  clearSession();
  showToast("Signed out.");
});

els.loginForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  setAlert(els.loginError, "");
  const emailInput = document.getElementById("login-email");
  const passInput = document.getElementById("login-password");

  const email = emailInput.value.trim();
  const password = passInput.value;
  setFieldError(emailInput, "login-email-err", email ? "" : "Email is required.");
  setFieldError(passInput, "login-password-err", password ? "" : "Password is required.");
  if (!email || !password) {
    setAlert(els.loginError, "Please enter your email address and password.");
    return;
  }

  try {
    const data = await apiRequest("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    saveSession(data.access_token, data.user);
    showToast(`Welcome back, ${data.user.name}.`);
  } catch (err) {
    setAlert(els.loginError, err.message);
  }
});

els.registerForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  setAlert(els.registerError, "");
  const nameInput = document.getElementById("reg-name");
  const emailInput = document.getElementById("reg-email");
  const passInput = document.getElementById("reg-password");

  const name = nameInput.value.trim();
  const email = emailInput.value.trim();
  const password = passInput.value;

  setFieldError(nameInput, "reg-name-err", name ? "" : "Full name is required.");
  setFieldError(emailInput, "reg-email-err", email ? "" : "Valid email is required.");
  setFieldError(
    passInput,
    "reg-password-err",
    password.length >= 6 ? "" : "Password must be at least 6 characters."
  );

  if (!name || !email || password.length < 6) {
    setAlert(els.registerError, "Please fix the highlighted fields before continuing.");
    return;
  }

  try {
    await apiRequest("/auth/register", {
      method: "POST",
      body: JSON.stringify({ name, email, password }),
    });
    document.getElementById("login-email").value = email;
    document.getElementById("login-password").value = "";
    switchAuthTab("login");
    showToast("Customer account created! Sign in with your new credentials.");
  } catch (err) {
    setAlert(els.registerError, err.message);
  }
});

els.createTicketForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  setAlert(els.ticketError, "");

  const customer_name = els.ticketName.value.trim();
  const email = els.ticketEmail.value.trim();
  const subject = els.ticketSubject.value.trim();
  const priority = els.ticketPriority.value;
  const description = els.ticketDescription.value.trim();

  setFieldError(els.ticketName, "ticket-name-err", customer_name ? "" : "Customer name is required.");
  setFieldError(els.ticketEmail, "ticket-email-err", email ? "" : "Valid email is required.");
  setFieldError(els.ticketSubject, "ticket-subject-err", subject ? "" : "Subject is required.");
  setFieldError(
    els.ticketDescription,
    "ticket-desc-err",
    description ? "" : "Description is required."
  );

  if (!customer_name || !email || !subject || !description) {
    setAlert(els.ticketError, "Please fill out all required ticket fields.");
    return;
  }

  try {
    const data = await apiRequest("/tickets", {
      method: "POST",
      body: JSON.stringify({ customer_name, email, subject, priority, description }),
    });
    els.ticketSubject.value = "";
    els.ticketDescription.value = "";
    els.ticketPriority.value = "Medium";
    showToast(`Ticket #${data.ticket.id} submitted.`);
    await loadTickets();
  } catch (err) {
    setAlert(els.ticketError, err.message);
  }
});

els.modalForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  setAlert(els.modalError, "");
  const ticketId = els.modalTicketId.value;
  const rawAssignee = els.modalAssignee.value;

  try {
    await apiRequest(`/tickets/${ticketId}`, {
      method: "PUT",
      body: JSON.stringify({
        customer_name: els.modalCustomerName.value.trim(),
        email: els.modalEmail.value.trim(),
        subject: els.modalSubject.value.trim(),
        priority: els.modalPriority.value,
        status: els.modalStatus.value,
        assigned_to_id: rawAssignee ? Number(rawAssignee) : null,
        description: els.modalDescription.value.trim(),
      }),
    });
    closeTicketModal();
    showToast(`Ticket #${ticketId} updated.`);
    await loadTickets();
  } catch (err) {
    setAlert(els.modalError, err.message);
  }
});

els.modalDeleteBtn.addEventListener("click", () => {
  const id = els.modalTicketId.value;
  if (id) deleteTicket(id);
});
els.closeModalBtn.addEventListener("click", closeTicketModal);
els.modalCancelBtn.addEventListener("click", closeTicketModal);
els.modal.addEventListener("click", (e) => {
  if (e.target === els.modal) closeTicketModal();
});
els.closeProfileBtn.addEventListener("click", closeProfileModal);
els.profileCancelBtn.addEventListener("click", closeProfileModal);
els.profileModal.addEventListener("click", (e) => {
  if (e.target === els.profileModal) closeProfileModal();
});
els.profileForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  setAlert(els.profileError, "");
  const payload = {
    name: els.profileName.value.trim(),
    email: els.profileEmail.value.trim(),
  };
  if (els.profileNewPw.value) {
    payload.current_password = els.profileCurrentPw.value;
    payload.new_password = els.profileNewPw.value;
  }
  try {
    const data = await apiRequest("/users/me", {
      method: "PUT",
      body: JSON.stringify(payload),
    });
    state.user = data.user;
    localStorage.setItem(USER_KEY, JSON.stringify(data.user));
    closeProfileModal();
    renderView();
    showToast("Profile updated.");
  } catch (err) {
    setAlert(els.profileError, err.message);
  }
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    if (!els.modal.classList.contains("hidden")) closeTicketModal();
    if (!els.profileModal.classList.contains("hidden")) closeProfileModal();
  }
});

els.filterStatus.addEventListener("change", () =>
  loadTickets().catch((err) => showToast(err.message, true))
);
els.filterPriority.addEventListener("change", () =>
  loadTickets().catch((err) => showToast(err.message, true))
);
els.refreshBtn.addEventListener("click", () =>
  loadTickets().catch((err) => showToast(err.message, true))
);
if (els.refreshUsersBtn) {
  els.refreshUsersBtn.addEventListener("click", () =>
    loadUsers().catch((err) => showToast(err.message, true))
  );
}

renderView();
