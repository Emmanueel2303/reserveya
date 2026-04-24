function ensureAuthMessage(form) {
  let node = form.querySelector(".form-message");
  if (!node) {
    node = document.createElement("div");
    node.className = "note-box form-message";
    form.appendChild(node);
  }
  return node;
}

function showFormMessage(form, message, ok = false) {
  const node = ensureAuthMessage(form);
  node.textContent = message;
  node.classList.toggle("ok", ok);
}

function setVerificationMethod(form, method) {
  const hiddenInput = form?.querySelector('[data-verification-method-input]');
  if (hiddenInput) hiddenInput.value = method;

  form?.querySelectorAll("[data-verification-method-btn]").forEach((button) => {
    const active = button.dataset.verificationMethodBtn === method;
    button.classList.toggle("active", active);
    button.setAttribute("aria-pressed", active ? "true" : "false");
  });
}

function getVerificationMethod(form) {
  return form?.querySelector('[data-verification-method-input]')?.value || "email";
}

function getAvailableMethods(source = {}) {
  const methods = Array.isArray(source?.verification?.availableMethods) ? source.verification.availableMethods : null;
  if (methods) return methods.map((item) => item.id);
  return ["email"];
}

async function initAuth() {
  const toggles = document.querySelectorAll(".auth-toggle");
  const forms = document.querySelectorAll(".auth-form");
  const registerForm = document.querySelector('[data-auth-form="register"]');
  const loginForm = document.querySelector('[data-auth-form="login"]');
  const verifyForm = document.querySelector('[data-auth-form="verify"]');
  const verifyHint = document.getElementById("verify-hint");
  const verifyMeta = document.getElementById("verify-meta");
  const verifyExpiry = document.getElementById("verify-expiry");
  const resendButton = document.getElementById("resend-verification-code");
  const verifyCodeInput = verifyForm?.querySelector('input[name="code"]');

  let state = loadStoredState();
  const backendHealth = await apiClient.health();

  function show(view) {
    toggles.forEach((toggle) => {
      toggle.classList.toggle("active", toggle.dataset.authView === view);
    });

    forms.forEach((form) => {
      const active = form.dataset.authForm === view;
      form.classList.toggle("active", active);
      form.hidden = !active;
    });

    history.replaceState(null, "", `#${view}`);
  }

  function syncMethodButtons(form, sourceState = state) {
    const availableIds = new Set(
      getAvailableMethods(sourceState).concat(
        Object.entries(backendHealth?.verificationChannels || {})
          .filter(([, enabled]) => Boolean(enabled))
          .map(([id]) => id),
      ),
    );

    form?.querySelectorAll("[data-verification-method-btn]").forEach((button) => {
      const enabled = availableIds.has(button.dataset.verificationMethodBtn);
      button.hidden = !enabled;
      button.disabled = !enabled;
    });

    const current = getVerificationMethod(form);
    if (!availableIds.has(current)) {
      setVerificationMethod(form, availableIds.has("email") ? "email" : [...availableIds][0] || "email");
    }

    return [...availableIds];
  }

  function renderVerificationPanel(message = "", ok = false) {
    state = normalizeState(state);
    const verification = state.verification || defaultState.verification;
    show("verify");
    syncMethodButtons(verifyForm, state);
    setVerificationMethod(verifyForm, verification.method || "email");
    if (verifyHint) {
      verifyHint.textContent =
        message ||
        `Enviamos un código por ${verification.methodLabel?.toLowerCase() || "correo"} a ${verification.maskedDestination || "tu destino registrado"}.`;
      verifyHint.classList.toggle("ok", ok);
    }
    if (verifyMeta) {
      verifyMeta.textContent =
        verification.maskedDestination && verification.methodLabel
          ? `${verification.methodLabel}: ${verification.maskedDestination}`
          : "Correo del negocio pendiente por validar.";
    }
    if (verifyExpiry) {
      verifyExpiry.textContent = verification.expiresAt
        ? `Vence: ${formatDateTime(verification.expiresAt)}`
        : "Solicita un código y confírmalo cuando te convenga.";
    }
    if (verifyCodeInput && ok) verifyCodeInput.value = "";
  }

  function redirectAfterAuth(nextState) {
    state = normalizeState(nextState);
    saveStoredState(state);
    window.location.href = getPostAuthUrl(state);
  }

  toggles.forEach((toggle) => {
    toggle.addEventListener("click", () => {
      const view = toggle.dataset.authView;
      show(view);
    });
  });

  registerForm?.querySelectorAll("[data-verification-method-btn]").forEach((button) => {
    button.addEventListener("click", () => {
      setVerificationMethod(registerForm, button.dataset.verificationMethodBtn || "email");
    });
  });

  verifyForm?.querySelectorAll("[data-verification-method-btn]").forEach((button) => {
    button.addEventListener("click", () => {
      setVerificationMethod(verifyForm, button.dataset.verificationMethodBtn || "email");
    });
  });

  loginForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(loginForm).entries());

    try {
      const nextState = await loginAccount(data);
      showFormMessage(loginForm, "Sesión iniciada. Redirigiendo...", true);
      redirectAfterAuth(nextState);
    } catch (error) {
      showFormMessage(loginForm, error.message || "No fue posible iniciar sesión.");
    }
  });

  registerForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(registerForm).entries());

    try {
      const nextState = await registerAccount(data);
      state = normalizeState(nextState);
      showFormMessage(registerForm, "Cuenta creada. Vamos al paso de facturación...", true);
      window.setTimeout(() => {
        window.location.href = getPostAuthUrl(state);
      }, 500);
    } catch (error) {
      showFormMessage(registerForm, error.message || "No fue posible crear la cuenta.");
    }
  });

  verifyForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const code = String(new FormData(verifyForm).get("code") || "").trim();

    try {
      const nextState = await confirmVerificationCode(code);
      state = normalizeState(nextState);
      if (!isVerificationComplete(state)) {
        renderVerificationPanel("El código no fue aceptado. Intenta otra vez.");
        return;
      }
      showFormMessage(verifyForm, "Cuenta verificada. Pasando al pago...", true);
      window.setTimeout(() => {
        window.location.href = getPostAuthUrl(state);
      }, 700);
    } catch (error) {
      showFormMessage(verifyForm, error.message || "No fue posible verificar el código.");
    }
  });

  resendButton?.addEventListener("click", async () => {
    try {
      const nextState = await sendVerificationCode(getVerificationMethod(verifyForm));
      state = normalizeState(nextState);
      renderVerificationPanel("Enviamos un nuevo código al correo del negocio.", true);
      showFormMessage(verifyForm, "Nuevo código enviado.", true);
    } catch (error) {
      showFormMessage(verifyForm, error.message || "No fue posible reenviar el código.");
    }
  });

  syncMethodButtons(registerForm, {
    verification: {
      availableMethods: [{ id: "email" }],
    },
  });

  if (backendHealth && !backendHealth?.verificationChannels?.email) {
    showFormMessage(
      registerForm,
      "Puedes crear la cuenta ahora. La verificación por correo la activas después desde el panel cuando configures SMTP.",
      true,
    );
  }

  setVerificationMethod(registerForm, "email");
  setVerificationMethod(verifyForm, state?.verification?.method || "email");

  const hashView = window.location.hash === "#register" ? "register" : window.location.hash === "#verify" ? "verify" : "login";
  if (hashView === "verify" && getSessionToken()) {
    try {
      const latestState = await loadPrivateState();
      if (latestState) state = normalizeState(latestState);
      renderVerificationPanel();
    } catch (error) {
      clearSession();
      show("login");
    }
    return;
  }

  show(hashView);
}
