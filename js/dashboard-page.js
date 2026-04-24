function renderImagePreview(target, image, emptyText) {
  if (!target) return;

  if (!image) {
    target.classList.remove("has-image");
    target.textContent = emptyText;
    return;
  }

  target.classList.add("has-image");
  target.innerHTML = `<img src="${image}" alt="Vista previa" />`;
}

function readImageAsDataUrl(file, options = {}) {
  const maxWidth = options.maxWidth || 1200;
  const maxHeight = options.maxHeight || 1200;
  const quality = options.quality || 0.82;

  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(new Error("No pudimos leer la imagen seleccionada."));
    reader.onload = () => {
      const image = new Image();
      image.onerror = () => reject(new Error("La imagen no se pudo procesar."));
      image.onload = () => {
        const ratio = Math.min(maxWidth / image.width, maxHeight / image.height, 1);
        const width = Math.max(1, Math.round(image.width * ratio));
        const height = Math.max(1, Math.round(image.height * ratio));
        const canvas = document.createElement("canvas");
        canvas.width = width;
        canvas.height = height;
        const context = canvas.getContext("2d");
        if (!context) {
          reject(new Error("No pudimos preparar la imagen para subirla."));
          return;
        }

        context.drawImage(image, 0, 0, width, height);
        resolve(canvas.toDataURL("image/jpeg", quality));
      };
      image.src = String(reader.result || "");
    };
    reader.readAsDataURL(file);
  });
}

function showToast(stack, message, tone = "success") {
  if (!stack) return;
  const toast = document.createElement("div");
  toast.className = `toast-notice ${tone}`;
  toast.textContent = message;
  stack.appendChild(toast);

  window.requestAnimationFrame(() => {
    toast.classList.add("visible");
  });

  window.setTimeout(() => {
    toast.classList.remove("visible");
    window.setTimeout(() => toast.remove(), 220);
  }, 3200);
}

function normalizeWhatsappDigits(value) {
  const digits = String(value || "").replace(/\D+/g, "");
  if (!digits) return "";
  const normalized = digits.startsWith("00") ? digits.slice(2) : digits;
  if (normalized.length === 10) return `57${normalized}`;
  return normalized;
}

function buildWhatsappWebUrl(phone, message) {
  const digits = normalizeWhatsappDigits(phone);
  if (!digits) return "";
  const url = new URL(`https://wa.me/${digits}`);
  if (message) url.searchParams.set("text", message);
  return url.toString();
}

function formatBookingScheduleLine(booking) {
  return [booking.dayLabel, booking.slotLabel].filter(Boolean).join(" - ");
}

function buildBookingWhatsappText(state, booking, eventType) {
  const customerName = String(booking.customerName || "cliente").trim();
  const businessName = String(state.businessName || "tu negocio").trim();
  const serviceName = String(booking.serviceName || "tu servicio").trim();
  const scheduleLine = formatBookingScheduleLine(booking);
  const publicLink = String(state.publicLink || getShareUrl(state) || "").trim();

  if (eventType === "booking_created") {
    return [
      `Hola ${customerName}.`,
      `Tu cita en ${businessName} ya quedo registrada.`,
      `Servicio: ${serviceName}.`,
      `Fecha y hora: ${scheduleLine}.`,
      "Si necesitas moverla o cancelarla, escribenos por este WhatsApp.",
    ].join("\n");
  }

  if (eventType === "booking_reminder") {
    return [
      `Hola ${customerName}.`,
      `Te recordamos tu cita en ${businessName}.`,
      `Servicio: ${serviceName}.`,
      `Fecha y hora: ${scheduleLine}.`,
      "Si deseas cambiarla, avisame con anticipacion por este WhatsApp.",
    ].join("\n");
  }

  if (eventType === "booking_cancelled") {
    return [
      `Hola ${customerName}.`,
      `Tu cita en ${businessName} fue cancelada.`,
      `Servicio: ${serviceName}.`,
      `Fecha y hora original: ${scheduleLine}.`,
      publicLink ? `Si quieres agendar de nuevo, puedes hacerlo aqui: ${publicLink}` : "",
    ]
      .filter(Boolean)
      .join("\n");
  }

  return [
    `Hola ${customerName}.`,
    `Tu cita en ${businessName} ahora esta ${String(getBookingStatusLabel(booking.status || "pending") || "").toLowerCase()}.`,
    `Servicio: ${serviceName}.`,
    `Fecha y hora: ${scheduleLine}.`,
    "Cualquier cambio te lo confirmamos por este mismo WhatsApp.",
  ].join("\n");
}

function openBookingWhatsappDraft(state, booking, eventType) {
  const message = buildBookingWhatsappText(state, booking, eventType);
  const url = buildWhatsappWebUrl(booking.phone, message);
  if (!url) {
    throw new Error("El telefono del cliente no es valido para abrir WhatsApp Web.");
  }
  window.open(url, "_blank", "noopener,noreferrer");
}

function getBookingNotificationLabel(booking, automaticWhatsapp) {
  if (!booking.lastNotification?.createdAt) {
    return automaticWhatsapp ? "Sin notificaciones por WhatsApp" : "Sin mensajes listos todavia";
  }

  if (booking.lastNotification.status === "manual_ready") {
    return `Mensaje listo para WhatsApp Web · ${formatDateTime(booking.lastNotification.createdAt)}`;
  }

  if (booking.lastNotification.status === "failed") {
    return `Intento de WhatsApp fallido · ${formatDateTime(booking.lastNotification.createdAt)}`;
  }

  return `WhatsApp ${booking.lastNotification.eventType || "enviado"} · ${formatDateTime(booking.lastNotification.createdAt)}`;
}

function renderBookingList(state, onAction, options = {}) {
  const bookingList = document.getElementById("booking-list");
  if (!bookingList) return;
  const automaticWhatsapp = Boolean(options.automaticWhatsapp);
  const onDraft = options.onDraft;

  const bookings = state.recentBookings || [];
  if (!bookings.length) {
    bookingList.innerHTML = '<div class="empty-state">Todavía no hay reservas registradas.</div>';
    return;
  }

  bookingList.innerHTML = "";
  bookings.forEach((booking) => {
    const item = document.createElement("article");
    item.className = "booking-item";
    const manualNotificationLabel = getBookingNotificationLabel(booking, automaticWhatsapp);
    const notificationLabel = booking.lastNotification?.createdAt
      ? `WhatsApp ${booking.lastNotification.eventType || "enviado"} · ${formatDateTime(booking.lastNotification.createdAt)}`
      : "Sin notificaciones por WhatsApp";
    item.innerHTML = `
      <div class="booking-item-head">
        <strong>${booking.customerName}</strong>
        <span class="status-pill">${getBookingStatusLabel(booking.status)}</span>
      </div>
      <p>${booking.serviceName} | ${booking.dayLabel} - ${booking.slotLabel}</p>
      <div class="booking-item-meta">
        <span>${booking.phone}</span>
        <span>${formatDateTime(booking.createdAt)}</span>
      </div>
      <div class="booking-item-meta">
        <span>${
          booking.reminderProcessedAt
            ? `Recordatorio procesado ${formatDateTime(booking.reminderProcessedAt)}`
            : booking.reminderDueAt
              ? `Recordatorio automático ${formatDateTime(booking.reminderDueAt)}`
              : "Sin recordatorio programado"
        }</span>
      </div>
      <div class="booking-item-meta">
        <span>${manualNotificationLabel}</span>
      </div>
      ${
        automaticWhatsapp
          ? ""
          : `
      <div class="booking-item-meta booking-item-manual-note">
        <span>Modo gratis: abre el mensaje listo en WhatsApp Web desde esta reserva.</span>
      </div>
      <div class="booking-actions booking-actions-manual">
        <button type="button" class="ghost-button small" data-booking-draft="booking_created">Confirmacion WA</button>
        <button type="button" class="ghost-button small" data-booking-draft="booking_updated">Estado WA</button>
        <button type="button" class="ghost-button small danger" data-booking-draft="booking_cancelled">Cancelacion WA</button>
      </div>
      `
      }
      <div class="booking-actions">
        <button type="button" class="ghost-button small" data-booking-action="confirm">Confirmar</button>
        <button type="button" class="ghost-button small" data-booking-action="pending">Pendiente</button>
        <button type="button" class="ghost-button small" data-booking-action="reminder">Recordatorio</button>
        <button type="button" class="ghost-button small danger" data-booking-action="cancel">Cancelar</button>
      </div>
    `;
    item.querySelectorAll("[data-booking-action]").forEach((button) => {
      button.addEventListener("click", () => onAction?.(booking.id, button.dataset.bookingAction));
    });
    item.querySelectorAll("[data-booking-draft]").forEach((button) => {
      button.addEventListener("click", () => onDraft?.(booking.id, button.dataset.bookingDraft));
    });
    bookingList.appendChild(item);
  });
}

function renderInvoiceList(state) {
  const invoiceList = document.getElementById("invoice-list");
  if (!invoiceList) return;

  const invoices = state.invoices || [];
  if (!invoices.length) {
    invoiceList.innerHTML = '<div class="empty-state">Aún no hay comprobantes guardados.</div>';
    return;
  }

  invoiceList.innerHTML = "";
  invoices.forEach((invoice) => {
    const plan = getPlanDetails(invoice.planId);
    const item = document.createElement("article");
    item.className = "invoice-item";
    item.innerHTML = `
      <div class="booking-item-head">
        <strong>${invoice.invoiceNumber}</strong>
        <span class="status-pill">${invoice.status === "verified" ? "Verificada" : "Pendiente"}</span>
      </div>
      <p>${plan.name} | ${formatCurrency(invoice.amount)} | ${getPaymentMethodLabel(invoice.method)}</p>
      <div class="booking-item-meta">
        <span>${invoice.sentTo}</span>
        <span>${formatDateTime(invoice.createdAt)}</span>
      </div>
    `;
    invoiceList.appendChild(item);
  });
}

function renderDashboardStats(state) {
  fillText(document.getElementById("stats-bookings-total"), String(state.metrics.totalBookings || 0));
  fillText(
    document.getElementById("stats-bookings-pending"),
    String(state.metrics.pendingBookings || 0),
  );
  fillText(
    document.getElementById("stats-last-booking"),
    state.metrics.lastBookingAt ? formatDateTime(state.metrics.lastBookingAt) : "Sin reservas",
  );
}

async function initDashboard() {
  let state;
  let health = null;

  try {
    state = await loadPrivateState();
    health = await apiClient.health();
  } catch (error) {
    clearSession();
    window.location.href = "./auth.html#login";
    return;
  }

  if (!state) {
    window.location.href = "./auth.html#login";
    return;
  }

  if (!isAccessUnlocked(state)) {
    window.location.href = `./checkout.html?plan=${state.billing.selectedPlan}`;
    return;
  }

  const url = new URL(window.location.href);
  const saveButton = document.getElementById("save-config");
  const saveStatus = document.getElementById("save-status");
  const publicLink = document.getElementById("public-link");
  const billingPublicLink = document.getElementById("billing-public-link");
  const billingLink = document.getElementById("billing-link");
  const previewServices = document.getElementById("preview-services");
  const scheduleGrid = document.getElementById("schedule-grid");
  const previewHero = document.getElementById("preview-hero");
  const logoutLink = document.getElementById("logout-link");
  const coverImageUpload = document.getElementById("cover-image-upload");
  const coverImagePreview = document.getElementById("cover-image-preview");
  const toastStack = document.getElementById("toast-stack");
  const whatsappConfigNote = document.getElementById("whatsapp-config-note");
  const whatsappConnectionBadge = document.getElementById("whatsapp-connection-badge");
  const whatsappConnectionTitle = document.getElementById("whatsapp-connection-title");
  const whatsappConnectionCopy = document.getElementById("whatsapp-connection-copy");
  const whatsappEventCreated = document.getElementById("whatsapp-event-created");
  const whatsappEventUpdates = document.getElementById("whatsapp-event-updates");
  const whatsappEventReminders = document.getElementById("whatsapp-event-reminders");
  const whatsappReminderSummary = document.getElementById("whatsapp-reminder-summary");
  const verificationStatusChip = document.getElementById("verification-status-chip");
  const verificationStatusTitle = document.getElementById("verification-status-title");
  const verificationStatusCopy = document.getElementById("verification-status-copy");
  const verificationEmailDisplay = document.getElementById("verification-email-display");
  const verificationVerifiedAt = document.getElementById("verification-verified-at");
  const dashboardVerificationMeta = document.getElementById("dashboard-verification-meta");
  const dashboardVerificationExpiry = document.getElementById("dashboard-verification-expiry");
  const dashboardVerificationCode = document.getElementById("dashboard-verification-code");
  const dashboardSendVerification = document.getElementById("dashboard-send-verification");
  const dashboardConfirmVerification = document.getElementById("dashboard-confirm-verification");
  const dashboardVerificationNote = document.getElementById("dashboard-verification-note");

  function renderBillingSummary() {
    const plan = getPlanDetails(state.billing.selectedPlan);
    fillText(document.getElementById("active-plan-chip"), plan.display);
    fillText(document.getElementById("sidebar-plan-name"), plan.name);
    fillText(
      document.getElementById("sidebar-plan-status"),
      state.billing.status === "verified"
        ? `Pago verificado por ${formatCurrency(state.billing.lastAmount || plan.amount)}`
        : getBillingStatusLabel(state.billing.status),
    );
    fillText(document.getElementById("billing-plan-name"), `${plan.shortName} (${plan.display})`);
    fillText(
      document.getElementById("billing-status"),
      state.billing.status === "verified" ? "Verificado" : getBillingStatusLabel(state.billing.status),
    );
    fillText(document.getElementById("billing-method"), getPaymentMethodLabel(state.billing.method));
    fillText(document.getElementById("billing-invoice"), state.billing.invoiceNumber || "Pendiente");
    fillText(document.getElementById("billing-email"), state.billing.invoiceSentTo || state.ownerEmail);
    fillText(document.getElementById("billing-date"), formatDate(state.billing.lastPaymentDate));
    fillText(document.getElementById("billing-next-date"), formatDate(state.billing.nextBillingDate));
    fillText(document.getElementById("billing-promo"), state.billing.promoLabel || plan.promoLabel);
  }

  function notify(message, tone = "success") {
    if (saveStatus) {
      saveStatus.textContent = message;
      saveStatus.classList.toggle("ok", tone === "success");
    }
    showToast(toastStack, message, tone);
  }

  function renderVerificationSection() {
    const verification = state.verification || defaultState.verification;
    const emailConfigured = Boolean(health?.verificationChannels?.email);
    const verified = verification.status === "verified";
    const emailValue = state.ownerEmail || "Sin correo";
    const destinationLabel = verification.maskedDestination || emailValue;

    fillText(
      verificationStatusChip,
      verified ? "Correo verificado" : emailConfigured ? "Pendiente" : "Servidor pendiente",
    );
    fillText(
      verificationStatusTitle,
      verified
        ? "Tu correo del negocio ya está validado"
        : emailConfigured
          ? "Puedes verificar el correo cuando quieras"
          : "Configura SMTP para enviar códigos",
    );
    fillText(
      verificationStatusCopy,
      verified
        ? "La verificación quedó registrada y no bloquea la operación del negocio."
        : emailConfigured
          ? "Envía un código al correo del negocio y confírmalo desde este mismo panel."
          : "Cuando el servidor tenga SMTP activo, aquí podrás enviar el código de verificación por correo.",
    );
    fillText(verificationEmailDisplay, emailValue);
    fillText(verificationVerifiedAt, verified ? formatDateTime(verification.verifiedAt) : "Pendiente");
    fillText(
      dashboardVerificationMeta,
      verified ? `Correo validado: ${destinationLabel}` : `Correo del negocio: ${destinationLabel}`,
    );
    fillText(
      dashboardVerificationExpiry,
      verification.expiresAt
        ? `Vence: ${formatDateTime(verification.expiresAt)}`
        : emailConfigured
          ? "Todavía no has solicitado un código."
          : "SMTP aún no está configurado en el servidor.",
    );
    fillText(
      dashboardVerificationNote,
      emailConfigured
        ? verified
          ? "Si más adelante quieres volver a validar otro correo, guarda el cambio y solicita un nuevo código."
          : "Solo usamos correo como canal de verificación. Puedes completar este paso después del cobro."
        : "Para habilitar esta verificación activa SMTP en el servidor y vuelve a entrar al panel.",
    );
    dashboardVerificationNote?.classList.toggle("ok", emailConfigured);

    if (dashboardVerificationCode) {
      dashboardVerificationCode.disabled = !emailConfigured || verified;
      if (verified) dashboardVerificationCode.value = "";
    }
    if (dashboardSendVerification) dashboardSendVerification.disabled = !emailConfigured || verified;
    if (dashboardConfirmVerification) dashboardConfirmVerification.disabled = !emailConfigured || verified;
  }

  function setSaveButtonState(isSaving) {
    if (!saveButton) return;
    saveButton.disabled = isSaving;
    saveButton.textContent = isSaving ? "Guardando..." : "Guardar cambios";
  }

  function handleBookingWhatsappDraft(bookingId, eventType, options = {}) {
    const booking = (state.recentBookings || []).find((item) => Number(item.id) === Number(bookingId));
    if (!booking) {
      notify("No encontramos esa reserva para abrir WhatsApp.", "error");
      return;
    }

    try {
      openBookingWhatsappDraft(state, booking, eventType);
      if (!options.silent) {
        notify("Abrimos WhatsApp Web con el mensaje listo para el cliente.", "success");
      }
    } catch (error) {
      notify(error.message || "No pudimos abrir WhatsApp Web para esta reserva.", "error");
    }
  }

  async function handleBookingAction(bookingId, action) {
    try {
      const actionLabel =
        action === "confirm"
          ? "Reserva confirmada y actualizada."
          : action === "pending"
            ? "Reserva marcada como pendiente."
            : action === "cancel"
              ? "Reserva cancelada."
              : "Recordatorio enviado por WhatsApp.";
      state = await manageBooking(bookingId, action);
      renderPreview();
      if (action === "reminder" && !health?.whatsappMessagingConfigured) {
        handleBookingWhatsappDraft(bookingId, "booking_reminder", { silent: true });
        notify("Recordatorio listo en WhatsApp Web del negocio.", "success");
        return;
      }
      notify(actionLabel, "success");
    } catch (error) {
      notify(error.message || "No pudimos actualizar la reserva.", "error");
    }
  }

  function bindCollectionFields(selector, stateKey, dataPrefix, defaults, normalizer) {
    document.querySelectorAll(selector).forEach((field) => {
      const index = Number(field.dataset[`${dataPrefix}Index`]);
      const key = field.dataset.key;
      const collection = state[stateKey];
      const fallback = defaults[index] || {};
      const currentItem = collection[index] || fallback;
      field.value = currentItem?.[key] ? fallback?.[key] ? "";
      field.addEventListener("input", () => {
        if (!state[stateKey][index]) state[stateKey][index] = { ...fallback };
        state[stateKey][index][key] = normalizer ? normalizer(key, field.value) : field.value;
        renderPreview();
      });
    });
  }

  function bindCollectionUploads(selector, stateKey, dataPrefix, propertyKey, options) {
    document.querySelectorAll(selector).forEach((field) => {
      field.addEventListener("change", async () => {
        const index = Number(field.dataset[`${dataPrefix}Upload`]);
        const file = field.files?.[0];
        if (!file || !state[stateKey][index]) return;
        try {
          state[stateKey][index][propertyKey] = await readImageAsDataUrl(file, options);
          const imageField = document.querySelector(
            `[data-${dataPrefix}-index="${index}"][data-key="${propertyKey}"]`,
          );
          if (imageField) imageField.value = state[stateKey][index][propertyKey];
          renderPreview();
        } catch (error) {
          notify(error.message || "No pudimos cargar la imagen seleccionada.", "error");
        }
      });
    });
  }

  function bindFields() {
    document.querySelectorAll("[data-field]").forEach((field) => {
      const key = field.dataset.field;
      field.value = getFieldValue(state, key);
      field.addEventListener("input", () => {
        state[key] = key === "publicSlug" ? slugify(field.value) : field.value;
        if (key === "ownerEmail") state.billing.invoiceSentTo = field.value || state.billing.invoiceSentTo;
        if (key === "businessName" && !state.publicSlug) state.publicSlug = slugify(field.value);
        renderPreview();
      });
    });

    document.querySelectorAll("[data-service-index]").forEach((field) => {
      const index = Number(field.dataset.serviceIndex);
      const key = field.dataset.key;
      field.value = getServiceValue(state.services[index], index, key);
      field.addEventListener("input", () => {
        state.services[index][key] = field.value;
        renderPreview();
      });
    });

    bindCollectionFields(
      "[data-review-index]",
      "reviews",
      "review",
      defaultState.reviews,
      (key, value) => (key === "rating" ? normalizeReviewRating(value) : value),
    );
    bindCollectionFields("[data-portfolio-index]", "portfolio", "portfolio", defaultState.portfolio);
    bindCollectionFields("[data-team-index]", "team", "team", defaultState.team);

    document.querySelectorAll("[data-setting]").forEach((field) => {
      const key = field.dataset.setting;
      field.checked = Boolean(state.settings[key]);
      field.addEventListener("change", () => {
        state.settings[key] = field.checked;
        renderPreview();
      });
    });

    document.querySelectorAll("[data-setting-number]").forEach((field) => {
      const key = field.dataset.settingNumber;
      field.value = String(normalizeReminderLeadMinutes(state.settings[key]));
      field.addEventListener("input", () => {
        state.settings[key] = normalizeReminderLeadMinutes(field.value);
        field.value = String(state.settings[key]);
        renderPreview();
      });
    });

    coverImageUpload?.addEventListener("change", async () => {
      const file = coverImageUpload.files?.[0];
      if (!file) return;
      try {
        state.coverImage = await readImageAsDataUrl(file, {
          maxWidth: 1400,
          maxHeight: 900,
          quality: 0.8,
        });
        const coverField = document.querySelector('[data-field="coverImage"]');
        if (coverField) coverField.value = state.coverImage;
        renderPreview();
      } catch (error) {
        notify(error.message || "No pudimos cargar la portada.", "error");
      }
    });

    document.querySelectorAll("[data-service-upload]").forEach((field) => {
      field.addEventListener("change", async () => {
        const index = Number(field.dataset.serviceUpload);
        const file = field.files?.[0];
        if (!file || !state.services[index]) return;

        try {
          state.services[index].image = await readImageAsDataUrl(file, {
            maxWidth: 900,
            maxHeight: 900,
            quality: 0.78,
          });
          const imageField = document.querySelector(
            `[data-service-index="${index}"][data-key="image"]`,
          );
          if (imageField) imageField.value = state.services[index].image;
          renderPreview();
        } catch (error) {
          notify(error.message || "No pudimos cargar la imagen del servicio.", "error");
        }
      });
    });

    bindCollectionUploads("[data-portfolio-upload]", "portfolio", "portfolio", "image", {
      maxWidth: 1400,
      maxHeight: 1400,
      quality: 0.8,
    });
    bindCollectionUploads("[data-team-upload]", "team", "team", "image", {
      maxWidth: 900,
      maxHeight: 900,
      quality: 0.8,
    });
    bindCollectionUploads("[data-review-upload]", "reviews", "review", "photo", {
      maxWidth: 480,
      maxHeight: 480,
      quality: 0.78,
    });
  }

  function renderScheduleEditor() {
    scheduleGrid.innerHTML = "";
    state.schedule.forEach((item, index) => {
      const row = document.createElement("div");
      row.className = "schedule-row";
      row.innerHTML = `
        <strong>${item.day}</strong>
        <label><input type="checkbox" ${item.open ? "checked" : ""} /></label>
        <input type="time" value="${item.from}" />
        <input type="time" value="${item.to}" />
      `;

      const [checkbox, from, to] = row.querySelectorAll("input");
      checkbox.addEventListener("change", () => {
        state.schedule[index].open = checkbox.checked;
        renderPreview();
      });
      from.addEventListener("input", () => {
        state.schedule[index].from = from.value;
        renderPreview();
      });
      to.addEventListener("input", () => {
        state.schedule[index].to = to.value;
        renderPreview();
      });

      scheduleGrid.appendChild(row);
    });
  }

  function renderPreview() {
    document.querySelectorAll("[data-bind]").forEach((target) => {
      const key = target.dataset.bind;
      if (key === "categoryCity") {
        fillText(target, `${getFieldValue(state, "category")} - ${getFieldValue(state, "city")}`);
      } else {
        fillText(target, getFieldValue(state, key));
      }
    });

    previewServices.innerHTML = "";
    state.services.forEach((service, index) => {
      const card = document.createElement("div");
      card.className = "preview-chip preview-service-chip";
      const image = getServiceValue(service, index, "image");
      card.innerHTML = `
        ${image ? `<div class="preview-service-thumb" style="background-image:url('${image}')"></div>` : ""}
        <div class="preview-service-copy">
          <span>${getServiceValue(service, index, "name")}</span>
          <strong>${getServiceValue(service, index, "price")}</strong>
        </div>
      `;
      previewServices.appendChild(card);
    });

    const shareUrl = getShareUrl(state);
    if (publicLink) publicLink.href = shareUrl;
    if (billingPublicLink) billingPublicLink.href = shareUrl;
    if (billingLink) billingLink.href = `./checkout.html?plan=${state.billing.selectedPlan}`;

    fillText(document.getElementById("sidebar-business-name"), getFieldValue(state, "businessName"));
    fillText(document.getElementById("public-link-display"), shareUrl.replace(window.location.origin, ""));
    const automaticWhatsapp = Boolean(health?.whatsappMessagingConfigured);
    if (whatsappConfigNote) {
      whatsappConfigNote.textContent = health?.whatsappMessagingConfigured
        ? "Twilio WhatsApp Messaging est? conectado. Los avisos saldrán al número que el cliente deje al reservar."
        : "WhatsApp Messaging aún no est? configurado. Cuando carguemos TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN y TWILIO_WHATSAPP_FROM, esta automatización quedar? activa.";
      whatsappConfigNote.classList.toggle("ok", Boolean(health?.whatsappMessagingConfigured));
    }
    if (whatsappConfigNote) {
      whatsappConfigNote.textContent = automaticWhatsapp
        ? "Twilio WhatsApp Messaging ya esta conectado. Los avisos saldran al numero que el cliente deje al reservar."
        : `Modo gratis activo. Usa WhatsApp Web con la cuenta del negocio (${getFieldValue(state, "whatsapp")}) para enviar cada mensaje listo desde Reservas.`;
      whatsappConfigNote.classList.toggle("ok", automaticWhatsapp);
    }
    fillText(
      whatsappConnectionBadge,
      health?.whatsappMessagingConfigured ? "Canal conectado" : "Canal pendiente",
    );
    fillText(
      whatsappConnectionTitle,
      health?.whatsappMessagingConfigured
        ? "Automatización lista para tus citas"
        : "Conecta WhatsApp del servidor para activar mensajes",
    );
    fillText(
      whatsappConnectionCopy,
      health?.whatsappMessagingConfigured
        ? "ReserveYa ya puede enviar aviso al agendar, cuando cambies el estado y antes de la cita."
        : "Este bloque queda listo para Twilio WhatsApp Messaging. Cuando lo conectes, los mensajes se enviarán al teléfono que el cliente escriba en la reserva.",
    );
    fillText(whatsappEventCreated, state.settings.notifyBookingCreatedWhatsapp ? "Activo" : "Apagado");
    fillText(whatsappEventUpdates, state.settings.notifyBookingUpdatesWhatsapp ? "Activo" : "Apagado");
    fillText(whatsappEventReminders, state.settings.notifyBookingRemindersWhatsapp ? "Activo" : "Apagado");
    fillText(whatsappConnectionBadge, automaticWhatsapp ? "Canal conectado" : "Modo gratis manual");
    fillText(
      whatsappConnectionTitle,
      automaticWhatsapp
        ? "Automatizacion lista para tus citas"
        : "Usa tu WhatsApp del negocio sin pagar API aun",
    );
    fillText(
      whatsappConnectionCopy,
      automaticWhatsapp
        ? "ReserveYa ya puede enviar aviso al agendar, cuando cambies el estado y antes de la cita."
        : "Por ahora ReserveYa deja los mensajes preparados para abrirlos en WhatsApp Web desde la cuenta del negocio. Cuando conectemos un canal oficial, esto se vuelve automatico.",
    );
    fillText(
      whatsappEventCreated,
      state.settings.notifyBookingCreatedWhatsapp ? (automaticWhatsapp ? "Activo" : "Manual") : "Apagado",
    );
    fillText(
      whatsappEventUpdates,
      state.settings.notifyBookingUpdatesWhatsapp ? (automaticWhatsapp ? "Activo" : "Manual") : "Apagado",
    );
    fillText(
      whatsappEventReminders,
      state.settings.notifyBookingRemindersWhatsapp ? (automaticWhatsapp ? "Activo" : "Manual") : "Apagado",
    );
    fillText(
      whatsappReminderSummary,
      `Recordatorio ${normalizeReminderLeadMinutes(state.settings.reminderLeadMinutes)} min antes de la cita.`,
    );
    applyCover(previewHero, getFieldValue(state, "coverImage"));
    renderImagePreview(coverImagePreview, getFieldValue(state, "coverImage"), "No hay portada cargada todav?a.");
    state.services.forEach((service, index) => {
      renderImagePreview(
        document.querySelector(`[data-service-preview="${index}"]`),
        getServiceValue(service, index, "image"),
        "Sin imagen del servicio.",
      );
    });
    state.portfolio.forEach((item, index) => {
      renderImagePreview(
        document.querySelector(`[data-portfolio-preview="${index}"]`),
        item.image,
        "Sin foto todavía.",
      );
    });
    state.team.forEach((member, index) => {
      renderImagePreview(
        document.querySelector(`[data-team-preview="${index}"]`),
        member.image,
        "Sin foto del equipo.",
      );
    });
    state.reviews.forEach((review, index) => {
      renderImagePreview(
        document.querySelector(`[data-review-preview="${index}"]`),
        review.photo,
        "Sin foto del cliente.",
      );
    });
    renderBillingSummary();
    renderVerificationSection();
    renderDashboardStats(state);
    renderBookingList(state, handleBookingAction, {
      automaticWhatsapp,
      onDraft: handleBookingWhatsappDraft,
    });
    renderInvoiceList(state);
  }

  bindFields();
  renderScheduleEditor();
  renderPreview();

  if (url.searchParams.get("payment") === "success" && saveStatus) {
    notify(
      `Pago verificado. Factura ${state.billing.invoiceNumber || ""} lista para ${state.billing.invoiceSentTo || state.ownerEmail}.`,
      "success",
    );
    url.searchParams.delete("payment");
    history.replaceState(null, "", url.pathname);
  }

  dashboardSendVerification?.addEventListener("click", async () => {
    try {
      state = await sendVerificationCode("email");
      renderPreview();
      notify("Código enviado al correo del negocio.", "success");
    } catch (error) {
      notify(error.message || "No fue posible enviar el código por correo.", "error");
    }
  });

  dashboardConfirmVerification?.addEventListener("click", async () => {
    const code = String(dashboardVerificationCode?.value || "").trim();
    if (!code) {
      notify("Escribe el código de verificación.", "error");
      return;
    }

    try {
      state = await confirmVerificationCode(code);
      renderPreview();
      if (state.verification?.status === "verified") {
        if (dashboardVerificationCode) dashboardVerificationCode.value = "";
        notify("Correo verificado correctamente.", "success");
        return;
      }
      notify("El código no fue aceptado. Revisa e intenta otra vez.", "error");
    } catch (error) {
      notify(error.message || "No fue posible confirmar el código.", "error");
    }
  });

  saveButton?.addEventListener("click", async () => {
    setSaveButtonState(true);
    try {
      state = await savePrivateState(state);
      renderPreview();
      notify(
        "Cambios aplicados. La página pública y tu panel ya quedaron actualizados.",
        "success",
      );
    } catch (error) {
      notify(error.message || "No fue posible guardar los cambios.", "error");
    } finally {
      setSaveButtonState(false);
    }
  });

  logoutLink?.addEventListener("click", () => {
    clearSession();
  });
}
