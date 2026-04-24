const STORAGE_KEY = "reserveya.business";
const SESSION_KEY = "reserveya.session";
const AUTH_KEY = "reserveya.credentials";

const PLAN_CATALOG = {
  monthly: {
    id: "monthly",
    name: "Plan mensual",
    shortName: "Mensual",
    amount: 29900,
    cycle: "1 mes",
    display: "COP $29.900 / mes",
    compareAt: 0,
    promoLabel: "Entrada flexible",
    days: 30,
  },
  semiannual: {
    id: "semiannual",
    name: "Plan semestral",
    shortName: "6 meses",
    amount: 149900,
    cycle: "6 meses",
    display: "COP $149.900 / 6 meses",
    compareAt: 179400,
    promoLabel: "Ahorra COP $29.500 por tiempo limitado",
    days: 182,
  },
  annual: {
    id: "annual",
    name: "Plan anual",
    shortName: "Anual",
    amount: 299900,
    cycle: "12 meses",
    display: "COP $299.900 / año",
    compareAt: 358800,
    promoLabel: "Ahorra COP $58.900 en lanzamiento",
    days: 365,
  },
};

const PAYMENT_METHOD_LABELS = {
  card: "Tarjeta",
  bancolombia: "Bancolombia",
  bancolombia_qr: "Bancolombia QR",
  nequi: "Nequi",
  pse: "PSE",
  corresponsal: "Efectivo",
  daviplata: "Daviplata",
  pcol: "Puntos Colombia",
  paypal: "PayPal",
  wompi: "Wompi",
};

const LEGACY_TEXT_FIXES = {
  businessName: "Cristian Barber Studio",
  ownerName: "Cristian Londoño",
  ownerEmail: "hola@negocio.com",
  category: "Barbería premium",
  city: "Medellín",
  address: "Cisneros - Av. Ferrocarril / calle 18 #17",
  whatsapp: "+57 300 123 4567",
  coverTag: "Barbería premium",
  about:
    "Servicio privado y exclusivo. Reserva fácil, puntual y pensada para clientes que quieren una experiencia cómoda.",
};

const LEGACY_SERVICE_NAMES = [
  "Corte premium + barba",
  "Corte ejecutivo express",
  "Corte a domicilio",
];

const defaultState = {
  businessName: "Tu negocio",
  ownerName: "Propietario",
  ownerEmail: "hola@tunegocio.com",
  category: "Categoría de tu negocio",
  city: "Tu ciudad",
  address: "Dirección principal",
  whatsapp: "+57 300 000 0000",
  coverTag: "Negocio activo",
  coverImage: "",
  about:
    "Presenta tus servicios, horarios y forma de atender desde una página clara y profesional.",
  publicHeadline: "Reservas simples y organizadas para tus clientes",
  publicSubheadline:
    "Comparte tu link, recibe citas sin iniciar sesión y mantén una experiencia limpia para el cliente.",
  bookingPanelLabel: "Reserva tu cita",
  confirmationNote: "Tu solicitud qued? registrada y el negocio te confirmar? por WhatsApp.",
  supportMessage: "Atención directa por WhatsApp para cambios o dudas.",
  publicSlug: "tu-negocio",
  publicLink: "",
  settings: {
    optionalEmail: true,
    allowHomeService: true,
    notifyBookingCreatedWhatsapp: false,
    notifyBookingUpdatesWhatsapp: false,
    notifyBookingRemindersWhatsapp: false,
    reminderLeadMinutes: 120,
  },
  verification: {
    status: "pending",
    method: "email",
    methodLabel: "Correo",
    maskedDestination: "",
    verifiedAt: "",
    expiresAt: "",
    resendAvailableAt: "",
    availableMethods: [{ id: "email", label: "Correo" }],
  },
  billing: {
    selectedPlan: "monthly",
    status: "pending",
    method: "",
    payerName: "",
    payerEmail: "",
    invoiceNumber: "",
    invoiceSentTo: "",
    lastPaymentDate: "",
    lastAmount: 29900,
    nextBillingDate: "",
    promoLabel: "Entrada flexible",
  },
  recentBookings: [],
  invoices: [],
  metrics: {
    totalBookings: 0,
    pendingBookings: 0,
    lastBookingAt: "",
  },
  schedule: [
    { day: "Lunes", open: true, from: "09:00", to: "19:00" },
    { day: "Martes", open: true, from: "09:00", to: "19:00" },
    { day: "Miércoles", open: true, from: "09:00", to: "19:00" },
    { day: "Jueves", open: true, from: "09:00", to: "19:00" },
    { day: "Viernes", open: true, from: "09:00", to: "20:00" },
    { day: "Sábado", open: true, from: "09:00", to: "18:00" },
    { day: "Domingo", open: false, from: "10:00", to: "14:00" },
  ],
  services: [
    {
      name: "Servicio principal",
      price: "$48.000",
      duration: "50 min",
      badge: "Destacado",
      mode: "local",
      image: "",
      description: "Servicio recomendado para quienes quieren una experiencia completa.",
    },
    {
      name: "Servicio express",
      price: "$32.000",
      duration: "35 min",
      badge: "Alta demanda",
      mode: "local",
      image: "",
      description: "Ideal para clientes que necesitan una cita ?gil y bien presentada.",
    },
    {
      name: "Servicio a domicilio",
      price: "$90.000",
      duration: "90 min",
      badge: "A domicilio",
      mode: "domicilio",
      image: "",
      description: "Reserva una visita en casa para zonas cercanas y horarios definidos.",
    },
  ],
  portfolio: [
    { title: "Antes y despues", image: "" },
    { title: "Detalle del servicio", image: "" },
    { title: "Espacio del negocio", image: "" },
    { title: "Resultado final", image: "" },
  ],
  team: [
    { name: "", role: "", bio: "", image: "" },
    { name: "", role: "", bio: "", image: "" },
    { name: "", role: "", bio: "", image: "" },
  ],
  reviews: [
    {
      name: "",
      city: "",
      rating: 5,
      content: "",
      dateLabel: "",
      avatar: "",
      photo: "",
    },
    {
      name: "",
      city: "",
      rating: 5,
      content: "",
      dateLabel: "",
      avatar: "",
      photo: "",
    },
    {
      name: "",
      city: "",
      rating: 5,
      content: "",
      dateLabel: "",
      avatar: "",
      photo: "",
    },
  ],
};

function cloneState() {
  return JSON.parse(JSON.stringify(defaultState));
}

function slugify(value) {
  const source = String(value || "")
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
  return source || defaultState.publicSlug;
}

function getPlanDetails(planId) {
  return PLAN_CATALOG[planId] || PLAN_CATALOG.monthly;
}

function getPaymentMethodLabel(method) {
  return PAYMENT_METHOD_LABELS[String(method || "").toLowerCase()] || "Sin definir";
}

function normalizeBillingAmount(amount, planId) {
  const numericAmount = Number(amount);
  if (!Number.isFinite(numericAmount) || numericAmount < 1000) {
    return getPlanDetails(planId).amount;
  }
  return Math.round(numericAmount);
}

function formatCurrency(amount) {
  const numericAmount = Number(amount) || 0;
  return new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    maximumFractionDigits: 0,
  }).format(numericAmount);
}

function getBillingStatusLabel(status) {
  if (status === "verified") return "Pago verificado";
  if (status === "declined") return "Pago rechazado";
  if (status === "error") return "Error en el pago";
  return "Pendiente de verificacion";
}

function getBookingStatusLabel(status) {
  if (status === "confirmed") return "Confirmada";
  if (status === "cancelled") return "Cancelada";
  return "Pendiente";
}

function formatDate(value) {
  if (!value) return "A?n no registrado";
  try {
    return new Intl.DateTimeFormat("es-CO", { dateStyle: "medium" }).format(new Date(value));
  } catch (error) {
    return "A?n no registrado";
  }
}

function formatDateTime(value) {
  if (!value) return "Sin fecha";
  try {
    return new Intl.DateTimeFormat("es-CO", {
      dateStyle: "medium",
      timeStyle: "short",
    }).format(new Date(value));
  } catch (error) {
    return "Sin fecha";
  }
}

function buildInvoiceNumber() {
  const now = new Date();
  const stamp = [
    now.getFullYear(),
    String(now.getMonth() + 1).padStart(2, "0"),
    String(now.getDate()).padStart(2, "0"),
  ].join("");
  return `RY-${stamp}-${Math.floor(1000 + Math.random() * 9000)}`;
}

function fillText(target, value) {
  if (target) target.textContent = value;
}

function calculateMetrics(bookings) {
  const latest = bookings[0]?.createdAt || "";
  return {
    totalBookings: bookings.length,
    pendingBookings: bookings.filter((item) => item.status === "pending").length,
    lastBookingAt: latest,
  };
}

function normalizeReviewRating(value) {
  const numeric = Number(value);
  if (!Number.isFinite(numeric)) return 5;
  return Math.min(5, Math.max(1, Math.round(numeric)));
}

function normalizeReminderLeadMinutes(value) {
  const numeric = Number(value);
  if (!Number.isFinite(numeric)) return defaultState.settings.reminderLeadMinutes;
  return Math.min(1440, Math.max(15, Math.round(numeric)));
}

function normalizeDayName(value) {
  return String(value || "")
    .trim()
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "");
}

function formatLocalDateKey(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function capitalizeSentence(value) {
  const text = String(value || "").trim();
  return text ? text.charAt(0).toUpperCase() + text.slice(1) : "";
}

function getVisibleReviews(state) {
  return (state?.reviews || []).filter((review) => {
    const name = String(review?.name || "").trim();
    const content = String(review?.content || "").trim();
    return Boolean(name || content);
  });
}

function getVisiblePortfolio(state) {
  return (state?.portfolio || []).filter((item) => {
    const title = String(item?.title || "").trim();
    const image = String(item?.image || "").trim();
    return Boolean(title || image);
  });
}

function getVisibleTeam(state) {
  return (state?.team || []).filter((member) => {
    const name = String(member?.name || "").trim();
    const role = String(member?.role || "").trim();
    const bio = String(member?.bio || "").trim();
    const image = String(member?.image || "").trim();
    return Boolean(name || role || bio || image);
  });
}

function getReviewSummary(state) {
  const reviews = getVisibleReviews(state);
  const breakdown = { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0 };

  reviews.forEach((review) => {
    const rating = normalizeReviewRating(review?.rating);
    breakdown[rating] += 1;
  });

  const total = reviews.length;
  const average = total
    ? reviews.reduce((sum, review) => sum + normalizeReviewRating(review?.rating), 0) / total
    : 0;

  return {
    total,
    average,
    breakdown,
  };
}

function normalizeLegacySpanishString(value) {
  const source = String(value ?? "");
  if (!source) return source;

  return source
    .replace(/\bAun\b/g, "A\u00fan")
    .replace(/\baun\b/g, "a\u00fan")
    .replace(/\bAtencion\b/g, "Atenci\u00f3n")
    .replace(/\batencion\b/g, "atenci\u00f3n")
    .replace(/\bBarberia\b/g, "Barber\u00eda")
    .replace(/\bCategoria\b/g, "Categor\u00eda")
    .replace(/\bcategoria\b/g, "categor\u00eda")
    .replace(/\bDireccion\b/g, "Direcci\u00f3n")
    .replace(/\bdireccion\b/g, "direcci\u00f3n")
    .replace(/\bMiercoles\b/g, "Mi\u00e9rcoles")
    .replace(/\bSabado\b/g, "S\u00e1bado")
    .replace(/\bMedellin\b/g, "Medell\u00edn")
    .replace(/\bLondono\b/g, "Londo\u00f1o")
    .replace(/\bfacil\b/g, "f\u00e1cil")
    .replace(/\bagil\b/g, "\u00e1gil")
    .replace(/\bcomoda\b/g, "c\u00f3moda")
    .replace(/\bpagina\b/g, "p\u00e1gina")
    .replace(/\bPagina\b/g, "P\u00e1gina")
    .replace(/\bpublica\b/g, "p\u00fablica")
    .replace(/\bPublica\b/g, "P\u00fablica")
    .replace(/\bquedo\b/g, "qued\u00f3")
    .replace(/\bconfirmara\b/g, "confirmar\u00e1")
    .replace(/\bmanten\b/g, "mant\u00e9n")
    .replace(/\btelefono\b/g, "tel\u00e9fono")
    .replace(/\bTelefono\b/g, "Tel\u00e9fono")
    .replace(/\bresenas\b/g, "rese\u00f1as")
    .replace(/\bResenas\b/g, "Rese\u00f1as")
    .replace(/\bResena\b/g, "Rese\u00f1a")
    .replace(/\bsesion\b/g, "sesi\u00f3n")
    .replace(/\bSesion\b/g, "Sesi\u00f3n")
    .replace(/\bcontrasena\b/g, "contrase\u00f1a")
    .replace(/\bContrasena\b/g, "Contrase\u00f1a")
    .replace(/\bComo\b/g, "C\u00f3mo")
    .replace(/\bcomo\b/g, "c\u00f3mo")
    .replace(/\btodavia\b/g, "todav\u00eda")
    .replace(/\bTodavia\b/g, "Todav\u00eda")
    .replace(/\bA?o\b/g, "A\u00f1o")
    .replace(/\ba?o\b/g, "a\u00f1o")
    .replace(/venci\?/g, "venci\u00f3")
    .replace(/rese\?as/g, "rese\u00f1as")
    .replace(/Rese\?a/g, "Rese\u00f1a")
    .replace(/sesi\?n/g, "sesi\u00f3n")
    .replace(/Sesi\?n/g, "Sesi\u00f3n")
    .replace(/p\?gina/g, "p\u00e1gina")
    .replace(/P\?gina/g, "P\u00e1gina")
    .replace(/p\?blica/g, "p\u00fablica")
    .replace(/direcci\?n/g, "direcci\u00f3n")
    .replace(/administraci\?n/g, "administraci\u00f3n")
    .replace(/verificacion/g, "verificaci\u00f3n");
}

function normalizeLegacySpanishCopy(value) {
  if (typeof value === "string") return normalizeLegacySpanishString(value);
  if (Array.isArray(value)) return value.map((item) => normalizeLegacySpanishCopy(item));
  if (!value || typeof value !== "object") return value;

  return Object.fromEntries(
    Object.entries(value).map(([key, item]) => [key, normalizeLegacySpanishCopy(item)]),
  );
}

function sanitizeLegacyDefaults(state) {
  Object.entries(LEGACY_TEXT_FIXES).forEach(([key, legacyValue]) => {
    if (state[key] === legacyValue) state[key] = defaultState[key];
  });

  state.services = state.services.map((service, index) => {
    if (service?.name === LEGACY_SERVICE_NAMES[index]) {
      return { ...defaultState.services[index] };
    }
    return service;
  });

  return state;
}

function normalizeState(source) {
  const state = cloneState();
  if (!source || typeof source !== "object") return state;

  Object.assign(state, source);
  state.settings = { ...defaultState.settings, ...(source.settings || {}) };
  state.settings.reminderLeadMinutes = normalizeReminderLeadMinutes(state.settings.reminderLeadMinutes);
  state.verification = { ...defaultState.verification, ...(source.verification || {}) };
  state.billing = { ...defaultState.billing, ...(source.billing || {}) };
  state.metrics = { ...defaultState.metrics, ...(source.metrics || {}) };
  state.recentBookings = Array.isArray(source.recentBookings) ? source.recentBookings : [];
  state.invoices = Array.isArray(source.invoices)
    ? source.invoices.map((invoice) => ({
        ...invoice,
        amount: normalizeBillingAmount(invoice.amount, invoice.planId),
      }))
    : [];

  if (Array.isArray(source.services)) {
    state.services = defaultState.services.map((service, index) => ({
      ...service,
      ...(source.services[index] || {}),
    }));
  }

  if (Array.isArray(source.schedule)) {
    state.schedule = defaultState.schedule.map((day, index) => ({
      ...day,
      ...(source.schedule[index] || {}),
    }));
  }

  if (Array.isArray(source.reviews)) {
    state.reviews = defaultState.reviews.map((review, index) => ({
      ...review,
      ...(source.reviews[index] || {}),
      rating: normalizeReviewRating(source.reviews[index]?.rating ?? review.rating),
    }));
  }

  if (Array.isArray(source.portfolio)) {
    state.portfolio = defaultState.portfolio.map((item, index) => ({
      ...item,
      ...(source.portfolio[index] || {}),
    }));
  }

  if (Array.isArray(source.team)) {
    state.team = defaultState.team.map((member, index) => ({
      ...member,
      ...(source.team[index] || {}),
    }));
  }

  const normalizedCopy = normalizeLegacySpanishCopy({
    businessName: state.businessName,
    ownerName: state.ownerName,
    ownerEmail: state.ownerEmail,
    category: state.category,
    city: state.city,
    address: state.address,
    whatsapp: state.whatsapp,
    coverTag: state.coverTag,
    coverImage: state.coverImage,
    about: state.about,
    publicHeadline: state.publicHeadline,
    publicSubheadline: state.publicSubheadline,
    bookingPanelLabel: state.bookingPanelLabel,
    confirmationNote: state.confirmationNote,
    supportMessage: state.supportMessage,
    schedule: state.schedule,
    services: state.services,
    reviews: state.reviews,
    portfolio: state.portfolio,
    team: state.team,
    recentBookings: state.recentBookings,
    verification: state.verification,
  });

  Object.assign(state, normalizedCopy);
  sanitizeLegacyDefaults(state);
  state.publicSlug = slugify(state.publicSlug || state.businessName);
  state.coverTag = state.coverTag || state.category || defaultState.coverTag;
  state.billing.invoiceSentTo = state.billing.invoiceSentTo || state.ownerEmail;
  state.billing.lastAmount = normalizeBillingAmount(state.billing.lastAmount, state.billing.selectedPlan);
  state.billing.promoLabel =
    state.billing.promoLabel || getPlanDetails(state.billing.selectedPlan).promoLabel;
  state.verification.availableMethods = Array.isArray(state.verification.availableMethods)
    ? state.verification.availableMethods
    : defaultState.verification.availableMethods;

  if (!source.metrics || !source.metrics.totalBookings) {
    state.metrics = calculateMetrics(state.recentBookings);
  }

  return state;
}

function loadStoredState() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? normalizeState(JSON.parse(raw)) : cloneState();
  } catch (error) {
    return cloneState();
  }
}

function saveStoredState(state) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(normalizeState(state)));
  } catch (error) {
    return false;
  }
  return true;
}

function loadLocalCredentials() {
  try {
    const raw = localStorage.getItem(AUTH_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch (error) {
    return null;
  }
}

function saveLocalCredentials(credentials) {
  try {
    localStorage.setItem(AUTH_KEY, JSON.stringify(credentials));
  } catch (error) {
    return false;
  }
  return true;
}

function getSessionToken() {
  return localStorage.getItem(SESSION_KEY) || "";
}

function setSessionToken(token) {
  localStorage.setItem(SESSION_KEY, token);
}

function clearSession() {
  localStorage.removeItem(SESSION_KEY);
}

function encodeState(state) {
  try {
    return btoa(encodeURIComponent(JSON.stringify(state)));
  } catch (error) {
    return "";
  }
}

function decodeState(value) {
  if (!value) return null;
  try {
    return normalizeState(JSON.parse(decodeURIComponent(atob(value))));
  } catch (error) {
    return null;
  }
}

function getPublicStateSnapshot(state) {
  return {
    businessName: state.businessName,
    category: state.category,
    city: state.city,
    address: state.address,
    whatsapp: state.whatsapp,
    coverTag: state.coverTag,
    coverImage: state.coverImage,
    about: state.about,
    publicHeadline: state.publicHeadline,
    publicSubheadline: state.publicSubheadline,
    bookingPanelLabel: state.bookingPanelLabel,
    confirmationNote: state.confirmationNote,
    supportMessage: state.supportMessage,
    settings: state.settings,
    schedule: state.schedule,
    services: state.services,
    publicSlug: state.publicSlug,
  };
}

const apiClient = {
  availabilityPromise: null,
  healthPromise: null,
  async health() {
    if (this.healthPromise) return this.healthPromise;
    this.healthPromise = (async () => {
      if (window.location.protocol === "file:") return null;
      try {
        const response = await fetch("/api/health", { headers: { Accept: "application/json" } });
        if (!response.ok) return null;
        return await response.json();
      } catch (error) {
        return null;
      }
    })();
    return this.healthPromise;
  },
  async available() {
    if (this.availabilityPromise) return this.availabilityPromise;
    this.availabilityPromise = (async () => {
      const health = await this.health();
      return Boolean(health?.ok);
    })();
    return this.availabilityPromise;
  },
  async request(path, options = {}) {
    const headers = { Accept: "application/json", ...(options.headers || {}) };
    if (options.body !== undefined) headers["Content-Type"] = "application/json";
    if (options.token) headers.Authorization = `Bearer ${options.token}`;

    const response = await fetch(`/api${path}`, {
      method: options.method || "GET",
      headers,
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
    });

    let payload = {};
    try {
      payload = await response.json();
    } catch (error) {
      payload = {};
    }

    if (!response.ok || payload.ok === false) {
      throw new Error(payload.error || "No fue posible completar la accion.");
    }

    return payload;
  },
};

async function registerAccount(payload) {
  if (await apiClient.available()) {
    const result = await apiClient.request("/auth/register", { method: "POST", body: payload });
    setSessionToken(result.session.token);
    saveStoredState(result.state);
    return normalizeState(result.state);
  }

  const state = cloneState();
  state.businessName = payload.businessName || state.businessName;
  state.category = payload.category || state.category;
  state.ownerName = payload.ownerName || state.ownerName;
  state.whatsapp = payload.whatsapp || state.whatsapp;
  state.ownerEmail = payload.email || state.ownerEmail;
  state.coverTag = state.category;
  state.publicSlug = slugify(state.businessName);
  state.verification = {
    ...state.verification,
    status: "pending",
    method: "email",
    methodLabel: "Correo",
    verifiedAt: "",
    maskedDestination: payload.email || state.ownerEmail,
    expiresAt: "",
    resendAvailableAt: "",
    availableMethods: [{ id: "email", label: "Correo" }],
  };
  state.billing.invoiceSentTo = state.ownerEmail;
  saveStoredState(state);
  saveLocalCredentials({ email: payload.email, password: payload.password });
  setSessionToken("local-session");
  return normalizeState(state);
}

async function loginAccount(payload) {
  if (await apiClient.available()) {
    const result = await apiClient.request("/auth/login", { method: "POST", body: payload });
    setSessionToken(result.session.token);
    saveStoredState(result.state);
    return normalizeState(result.state);
  }

  const credentials = loadLocalCredentials();
  if (!credentials) throw new Error("No hay una cuenta local registrada todavía.");
  if (credentials.email !== payload.email || credentials.password !== payload.password) {
    throw new Error("Credenciales inválidas.");
  }
  const state = loadStoredState();
  setSessionToken("local-session");
  return state;
}

async function loadPrivateState() {
  if (await apiClient.available()) {
    const token = getSessionToken();
    if (!token) return null;
    const result = await apiClient.request("/business/me", { token });
    const state = normalizeState(result.state);
    saveStoredState(state);
    return state;
  }

  return getSessionToken() ? loadStoredState() : null;
}

async function savePrivateState(state) {
  const normalized = normalizeState(state);
  if (await apiClient.available()) {
    const token = getSessionToken();
    if (!token) throw new Error("Debes iniciar sesión otra vez.");
    const result = await apiClient.request("/business/me", {
      method: "PUT",
      token,
      body: normalized,
    });
    saveStoredState(result.state);
    return normalizeState(result.state);
  }

  saveStoredState(normalized);
  return normalized;
}

async function sendVerificationCode(method) {
  if (!(await apiClient.available())) {
    throw new Error("La verificación requiere el backend activo.");
  }
  const token = getSessionToken();
  if (!token) throw new Error("Tu sesión venció. Inicia sesión otra vez.");
  const result = await apiClient.request("/auth/verification/send", {
    method: "POST",
    token,
    body: { method },
  });
  if (result.state) saveStoredState(result.state);
  return normalizeState(result.state);
}

async function confirmVerificationCode(code) {
  if (!(await apiClient.available())) {
    return normalizeState(loadStoredState());
  }
  const token = getSessionToken();
  if (!token) throw new Error("Tu sesión venció. Inicia sesión otra vez.");
  const result = await apiClient.request("/auth/verification/confirm", {
    method: "POST",
    token,
    body: { code },
  });
  if (result.state) saveStoredState(result.state);
  return normalizeState(result.state);
}

async function checkoutSubscription(payload) {
  if (await apiClient.available()) {
    const token = getSessionToken();
    if (!token) throw new Error("Debes iniciar sesión para continuar.");
    const result = await apiClient.request("/subscription/checkout", {
      method: "POST",
      token,
      body: payload,
    });
    saveStoredState(result.state);
    return normalizeState(result.state);
  }

  const state = loadStoredState();
  const plan = getPlanDetails(payload.selectedPlan);
  const now = new Date();
  const invoice = {
    invoiceNumber: buildInvoiceNumber(),
    planId: plan.id,
    amount: plan.amount,
    method: payload.method,
    status: "verified",
    sentTo: payload.invoiceEmail,
    createdAt: now.toISOString(),
  };

  state.ownerName = payload.payerName;
  state.billing = {
    ...state.billing,
    selectedPlan: plan.id,
    status: "verified",
    method: payload.method,
    payerName: payload.payerName,
    payerEmail: payload.invoiceEmail,
    invoiceNumber: invoice.invoiceNumber,
    invoiceSentTo: payload.invoiceEmail,
    lastPaymentDate: invoice.createdAt,
    lastAmount: plan.amount,
    nextBillingDate: new Date(now.getTime() + plan.days * 24 * 60 * 60 * 1000).toISOString(),
    promoLabel: plan.promoLabel,
  };
  state.invoices = [invoice, ...state.invoices].slice(0, 12);
  saveStoredState(state);
  return normalizeState(state);
}

async function prepareWompiCheckout(payload) {
  if (!(await apiClient.available())) {
    throw new Error("Wompi requiere el backend activo. Inicia el servidor antes de cobrar.");
  }

  const token = getSessionToken();
  if (!token) throw new Error("Debes iniciar sesión para continuar.");

  const result = await apiClient.request("/payments/wompi/prepare", {
    method: "POST",
    token,
    body: payload,
  });

  if (result.state) saveStoredState(result.state);
  return result.payment;
}

async function verifyWompiCheckout(transactionId, reference = "") {
  if (!(await apiClient.available())) {
    throw new Error("No encontramos el backend para confirmar el pago.");
  }

  const token = getSessionToken();
  if (!token) throw new Error("Debes iniciar sesión para confirmar el pago.");

  const query = transactionId
    ? `id=${encodeURIComponent(transactionId)}`
    : `reference=${encodeURIComponent(reference)}`;

  const result = await apiClient.request(`/payments/wompi/verify?${query}`, {
    token,
  });

  if (result.state) saveStoredState(result.state);
  return result;
}

let wompiWidgetPromise = null;

function loadWompiWidget() {
  if (window.WidgetCheckout) return Promise.resolve(window.WidgetCheckout);
  if (wompiWidgetPromise) return wompiWidgetPromise;

  wompiWidgetPromise = new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = "https://checkout.wompi.co/widget.js";
    script.async = true;
    script.onload = () => resolve(window.WidgetCheckout);
    script.onerror = () => reject(new Error("No fue posible cargar el checkout de Wompi."));
    document.head.appendChild(script);
  });

  return wompiWidgetPromise;
}

async function openWompiCheckout(paymentConfig) {
  const WidgetCheckout = await loadWompiWidget();
  if (!WidgetCheckout) {
    throw new Error("No fue posible inicializar el widget de Wompi.");
  }

  const config = {
    currency: paymentConfig.currency,
    amountInCents: paymentConfig.amountInCents,
    reference: paymentConfig.reference,
    publicKey: paymentConfig.publicKey,
    signature: paymentConfig.signature,
    expirationTime: paymentConfig.expirationTime,
  };

  if (paymentConfig.redirectUrl) config.redirectUrl = paymentConfig.redirectUrl;
  if (paymentConfig.customerData) config.customerData = paymentConfig.customerData;
  if (paymentConfig.shippingAddress) config.shippingAddress = paymentConfig.shippingAddress;

  const checkout = new WidgetCheckout(config);
  return new Promise((resolve) => {
    checkout.open((result) => resolve(result || null));
  });
}

async function loadPublicState(slug) {
  const url = new URL(window.location.href);
  const demoState = decodeState(url.searchParams.get("demo"));
  if (demoState) return demoState;

  if (await apiClient.available()) {
    const params = slug ? `?slug=${encodeURIComponent(slug)}` : "";
    const result = await apiClient.request(`/public/business${params}`);
    return normalizeState(result.state);
  }

  return loadStoredState();
}

async function createPublicBooking(payload) {
  if (await apiClient.available()) {
    await apiClient.request("/bookings/public", {
      method: "POST",
      body: payload,
    });
    return;
  }

  const state = loadStoredState();
  const booking = {
    customerName: payload.customerName,
    phone: payload.phone,
    email: payload.email || "",
    address: payload.address || "",
    serviceName: payload.serviceName,
    servicePrice: payload.servicePrice,
    serviceMode: payload.serviceMode,
    dayLabel: payload.dayLabel,
    slotLabel: payload.slotLabel,
    appointmentDate: payload.appointmentDate || "",
    appointmentAt: payload.appointmentAt || "",
    reminderDueAt: payload.reminderDueAt || "",
    reminderProcessedAt: "",
    status: "pending",
    createdAt: new Date().toISOString(),
  };
  state.recentBookings = [booking, ...(state.recentBookings || [])].slice(0, 12);
  state.metrics = calculateMetrics(state.recentBookings);
  saveStoredState(state);
}

async function manageBooking(bookingId, action) {
  if (!(await apiClient.available())) {
    throw new Error("Esta accion requiere el backend activo.");
  }

  const token = getSessionToken();
  if (!token) throw new Error("Debes iniciar sesión otra vez.");

  const result = await apiClient.request("/bookings/manage", {
    method: "POST",
    token,
    body: { bookingId, action },
  });
  if (result.state) saveStoredState(result.state);
  return normalizeState(result.state);
}

function isAccessUnlocked(state) {
  return state?.billing?.status === "verified";
}

function isVerificationComplete(state) {
  return state?.verification?.status === "verified";
}

function getPostAuthUrl(state) {
  return isAccessUnlocked(state)
    ? "./dashboard.html"
    : `./checkout.html?plan=${encodeURIComponent(state?.billing?.selectedPlan || "monthly")}`;
}

function getFieldValue(state, key) {
  const value = state[key];
  return value === undefined || value === null || value === "" ? defaultState[key] || "" : value;
}

function getServiceValue(service, index, key) {
  const value = service[key];
  return value === undefined || value === null || value === ""
    ? defaultState.services[index][key]
    : value;
}

function getShareUrl(state) {
  const shareUrl = new URL("./booking.html", window.location.href);
  if (window.location.protocol !== "file:") {
    shareUrl.searchParams.set("slug", state.publicSlug || slugify(state.businessName));
    return shareUrl.toString();
  }

  const encoded = encodeState(getPublicStateSnapshot(state));
  if (encoded) shareUrl.searchParams.set("demo", encoded);
  return shareUrl.toString();
}

function getHoursLabel(state) {
  const nextOpen = state.schedule.find((item) => item.open) || defaultState.schedule[0];
  return `Abierto ${nextOpen.day} ${nextOpen.from} - ${nextOpen.to}`;
}

function renderScheduleSummary(state) {
  return state.schedule
    .filter((item) => item.open)
    .map((item) => `${item.day}: ${item.from} - ${item.to}`)
    .join(" | ");
}

function applyCover(target, image) {
  if (!target) return;
  if (image) {
    target.style.backgroundImage =
      `linear-gradient(180deg, rgba(9, 18, 31, 0.14), rgba(9, 18, 31, 0.72)), url('${image}')`;
    target.style.backgroundSize = "cover";
    target.style.backgroundPosition = "center";
    return;
  }

  target.style.backgroundImage = "";
  target.style.backgroundSize = "";
  target.style.backgroundPosition = "";
}

function getAvailableDays(state) {
  const sourceSchedule = state?.schedule?.length ? state.schedule : defaultState.schedule;
  const openMap = new Map();
  sourceSchedule.forEach((item) => {
    if (!item?.open) return;
    openMap.set(normalizeDayName(item.day), item);
  });

  const upcomingDays = [];
  const weekdayKeys = ["domingo", "lunes", "martes", "miercoles", "jueves", "viernes", "sabado"];
  const baseDate = new Date();
  baseDate.setHours(0, 0, 0, 0);

  for (let offset = 0; offset < 21 && upcomingDays.length < 7; offset += 1) {
    const candidate = new Date(baseDate);
    candidate.setDate(baseDate.getDate() + offset);
    const scheduleItem = openMap.get(weekdayKeys[candidate.getDay()]);
    if (!scheduleItem) continue;

    const shortLabel = capitalizeSentence(
      new Intl.DateTimeFormat("es-CO", {
        weekday: "short",
        day: "numeric",
        month: "short",
      })
        .format(candidate)
        .replace(",", "")
        .replace(/\./g, ""),
    );
    const longLabel = capitalizeSentence(
      new Intl.DateTimeFormat("es-CO", {
        weekday: "long",
        day: "numeric",
        month: "long",
      })
        .format(candidate)
        .replace(",", ""),
    );

    upcomingDays.push({
      day: scheduleItem.day,
      from: scheduleItem.from,
      to: scheduleItem.to,
      isoDate: formatLocalDateKey(candidate),
      shortLabel,
      longLabel,
      displayLabel: `${shortLabel} | ${scheduleItem.from} - ${scheduleItem.to}`,
    });
  }

  if (upcomingDays.length) return upcomingDays;

  return sourceSchedule
    .filter((item) => item.open)
    .slice(0, 3)
    .map((item) => ({
      ...item,
      isoDate: "",
      shortLabel: item.day,
      longLabel: item.day,
      displayLabel: `${item.day} | ${item.from} - ${item.to}`,
    }));
}

function getSlotsForService(service) {
  const localSlots = ["09:00", "10:30", "12:00", "14:00", "16:30", "18:00"];
  const homeSlots = ["09:30", "12:30", "15:30"];
  const source = service.mode === "domicilio" ? homeSlots : localSlots;

  return source.map((slot, index) => ({
    label: slot,
    available: index !== 1 || service.mode !== "local",
  }));
}
