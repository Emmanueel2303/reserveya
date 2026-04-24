async function initBooking() {
  const url = new URL(window.location.href);
  const slug = url.searchParams.get("slug") || "";
  let state;

  try {
    state = await loadPublicState(slug);
  } catch (error) {
    state = cloneState();
  }
  const visibleServices = state.services.filter(
    (service) => service.mode !== "domicilio" || state.settings.allowHomeService,
  );
  const serviceList = document.getElementById("service-list");
  const bookingService = document.getElementById("booking-service");
  const bookingDay = document.getElementById("booking-day");
  const slotGrid = document.getElementById("slot-grid");
  const scheduleSummary = document.getElementById("schedule-summary");
  const feedback = document.getElementById("booking-feedback");
  const emailWrapper = document.getElementById("email-wrapper");
  const addressWrapper = document.getElementById("address-wrapper");
  const bookingForm = document.getElementById("booking-form");
  const publicHero = document.getElementById("public-hero");
  const publicAuthLink = document.getElementById("public-auth-link");
  const publicRatingSummary = document.getElementById("public-rating-summary");
  const publicReviews = document.getElementById("reseñas");
  const reviewAverageScore = document.getElementById("review-average-score");
  const reviewTotalCount = document.getElementById("review-total-count");
  const reviewBreakdown = document.getElementById("review-breakdown");
  const reviewList = document.getElementById("review-list");
  const publicPortfolio = document.getElementById("portafolio");
  const portfolioList = document.getElementById("portfolio-list");
  const publicTeam = document.getElementById("equipo");
  const teamList = document.getElementById("team-list");
  const portfolioNavLink = document.querySelector('.public-section-nav a[href="#portafolio"]');
  const teamNavLink = document.querySelector('.public-section-nav a[href="#equipo"]');
  const reviewsNavLink = document.querySelector('.public-section-nav a[href="#reseñas"]');

  let selectedService = visibleServices[0] || state.services[0];
  let selectedSlot = "";
  let availableDays = [];

  function getReviewAvatar(review) {
    const explicitAvatar = String(review?.avatar || "").trim();
    if (explicitAvatar) return explicitAvatar.slice(0, 4);

    const parts = String(review?.name || "")
      .trim()
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2);
    if (!parts.length) return "RY";
    return parts.map((part) => part[0]).join("").toUpperCase();
  }

  async function syncTopbarLink() {
    if (!publicAuthLink) return;

    const sessionToken = getSessionToken();
    if (!sessionToken) return;

    try {
      const privateState = await loadPrivateState();
      if (!privateState) return;

      publicAuthLink.textContent = isAccessUnlocked(privateState)
        ? "Volver a la administración"
        : "Volver a mi cuenta";
      publicAuthLink.href = getPostAuthUrl(privateState);
    } catch (error) {
      clearSession();
    }
  }

  function fillPublicData() {
    document.querySelectorAll("[data-bind]").forEach((target) => {
      const key = target.dataset.bind;
      if (key === "hoursLabel") {
        fillText(target, getHoursLabel(state));
      } else {
        fillText(target, getFieldValue(state, key));
      }
    });

    fillText(scheduleSummary, renderScheduleSummary(state));
    if (emailWrapper) emailWrapper.hidden = !state.settings.optionalEmail;
    applyCover(publicHero, getFieldValue(state, "coverImage"));
    renderPortfolio();
    renderTeam();
    renderReviews();
  }

  function renderPortfolio() {
    const portfolio = getVisiblePortfolio(state);
    if (publicPortfolio) publicPortfolio.hidden = !portfolio.length;
    if (portfolioNavLink) portfolioNavLink.hidden = !portfolio.length;
    if (!portfolioList || !portfolio.length) return;

    portfolioList.innerHTML = "";
    portfolio.forEach((item) => {
      const card = document.createElement("article");
      card.className = "portfolio-card";
      card.innerHTML = `
        <div class="portfolio-card-image" style="background-image:url('${item.image || ""}')"></div>
        <div class="portfolio-card-copy">
          <strong>${item.title || "Trabajo destacado"}</strong>
        </div>
      `;
      portfolioList.appendChild(card);
    });
  }

  function renderTeam() {
    const team = getVisibleTeam(state);
    if (publicTeam) publicTeam.hidden = !team.length;
    if (teamNavLink) teamNavLink.hidden = !team.length;
    if (!teamList || !team.length) return;

    teamList.innerHTML = "";
    team.forEach((member) => {
      const initials = String(member.name || "RY")
        .trim()
        .split(/\s+/)
        .filter(Boolean)
        .slice(0, 2)
        .map((part) => part[0])
        .join("")
        .toUpperCase() || "RY";
      const photo = String(member.image || "").trim();
      const avatar = photo
        ? `<div class="team-avatar has-photo" style="background-image:url('${photo}')"></div>`
        : `<div class="team-avatar">${initials}</div>`;

      const card = document.createElement("article");
      card.className = "team-card";
      card.innerHTML = `
        ${avatar}
        <div class="team-card-copy">
          <strong>${member.name || "Especialista"}</strong>
          <span>${member.role || "Equipo ReserveYa"}</span>
          <p>${member.bio || "Presenta al equipo para que el cliente conecte mejor con tu negocio."}</p>
        </div>
      `;
      teamList.appendChild(card);
    });
  }

  function renderReviews() {
    const summary = getReviewSummary(state);
    const reviews = getVisibleReviews(state);

    if (publicRatingSummary) {
      publicRatingSummary.hidden = !summary.total;
      publicRatingSummary.textContent = summary.total
        ? `★ ${summary.average.toFixed(1)} (${summary.total} reseñas)`
        : "";
    }

    if (publicReviews) {
      publicReviews.hidden = !summary.total;
    }
    if (reviewsNavLink) {
      reviewsNavLink.hidden = !summary.total;
    }
    if (!summary.total || !reviewBreakdown || !reviewList) {
      return;
    }

    fillText(reviewAverageScore, summary.average.toFixed(1));
    fillText(reviewTotalCount, `${summary.total} reseñas`);

    reviewBreakdown.innerHTML = "";
    [5, 4, 3, 2, 1].forEach((rating) => {
      const row = document.createElement("div");
      row.className = "review-breakdown-row";
      const percentage = summary.total ? (summary.breakdown[rating] / summary.total) * 100 : 0;
      row.innerHTML = `
        <span>${rating}</span>
        <div class="review-breakdown-track">
          <span class="review-breakdown-fill" style="width:${percentage}%"></span>
        </div>
        <strong>${summary.breakdown[rating]}</strong>
      `;
      reviewBreakdown.appendChild(row);
    });

    reviewList.innerHTML = "";
    reviews.forEach((review) => {
      const card = document.createElement("article");
      card.className = "review-card";
      const photo = String(review.photo || "").trim();
      card.innerHTML = `
        <div class="review-card-head">
          ${
            photo
              ? `<div class="review-avatar has-photo" style="background-image:url('${photo}')"></div>`
              : `<div class="review-avatar">${getReviewAvatar(review)}</div>`
          }
          <div>
            <strong>${review.name || "Cliente"}</strong>
            <span>${review.city || "Colombia"}</span>
          </div>
        </div>
        <div class="review-stars">${"★".repeat(normalizeReviewRating(review.rating))}</div>
        <p>${review.content || ""}</p>
        <small>${review.dateLabel || "Reseña reciente"}</small>
      `;
      reviewList.appendChild(card);
    });
  }

  function renderServices() {
    serviceList.innerHTML = "";
    bookingService.innerHTML = "";

    const services = visibleServices.length ? visibleServices : state.services;
    services.forEach((service, index) => {
      const card = document.createElement("article");
      card.className = "booking-service-card";
      const imageBlock = service.image
        ? `<div class="service-thumb" style="background-image:url('${service.image}')"></div>`
        : '<div class="service-thumb service-thumb-placeholder"></div>';

      card.innerHTML = `
        ${imageBlock}
        <div class="service-copy">
          <span class="service-badge">${service.badge}</span>
          <h3>${service.name}</h3>
          <p>${service.description}</p>
          <div class="service-meta">
            <span>${service.duration}</span>
            <strong>${service.price}</strong>
          </div>
        </div>
        <button class="primary-button select-service" type="button">Reservar</button>
      `;

      card.querySelector("button").addEventListener("click", () => {
        bookingService.value = String(index);
        updateSelectedService();
      });

      serviceList.appendChild(card);

      const option = document.createElement("option");
      option.value = String(index);
      option.textContent = `${service.name} - ${service.price}`;
      bookingService.appendChild(option);
    });
  }

  function renderDays() {
    availableDays = getAvailableDays(state);
    bookingDay.innerHTML = "";
    availableDays.forEach((item, index) => {
      const option = document.createElement("option");
      option.value = String(index);
      option.textContent = item.displayLabel || `${item.day} | ${item.from} - ${item.to}`;
      bookingDay.appendChild(option);
    });
  }

  function renderSlots() {
    selectedSlot = "";
    slotGrid.innerHTML = "";

    getSlotsForService(selectedService).forEach((slot) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "slot-button";
      button.textContent = slot.label;
      button.disabled = !slot.available;
      button.addEventListener("click", () => {
        selectedSlot = slot.label;
        slotGrid.querySelectorAll("button").forEach((item) => item.classList.remove("active"));
        button.classList.add("active");
      });
      slotGrid.appendChild(button);
    });
  }

  function updateSelectedService() {
    const index = Number(bookingService.value || 0);
    const services = visibleServices.length ? visibleServices : state.services;
    selectedService = services[index] || services[0];
    const isHomeService = state.settings.allowHomeService && selectedService.mode === "domicilio";
    if (addressWrapper) addressWrapper.hidden = !isHomeService;
    renderSlots();
  }

  fillPublicData();
  renderServices();
  renderDays();
  updateSelectedService();
  await syncTopbarLink();

  bookingService.addEventListener("change", updateSelectedService);
  bookingDay.addEventListener("change", renderSlots);

  bookingForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const formData = new FormData(bookingForm);
    const customerName = String(formData.get("clientName") || document.getElementById("client-name").value || "").trim();
    const phone = String(formData.get("clientPhone") || document.getElementById("client-phone").value || "").trim();
    const email = String(document.getElementById("client-email")?.value || "").trim();
    const address = String(document.getElementById("client-address")?.value || "").trim();

    if (!selectedSlot) {
      feedback.textContent = "Debes escoger un horario disponible antes de confirmar.";
      feedback.classList.remove("ok");
      return;
    }

    if (!customerName || !phone) {
      feedback.textContent = "Completa tu nombre completo y teléfono.";
      feedback.classList.remove("ok");
      return;
    }

    if (!addressWrapper.hidden && !address) {
      feedback.textContent = "Agrega la dirección para la cita a domicilio.";
      feedback.classList.remove("ok");
      return;
    }

    const dayLabel = bookingDay.options[bookingDay.selectedIndex]?.textContent || "";
    const selectedDay = availableDays[Number(bookingDay.value || 0)] || availableDays[0] || null;
    try {
      await createPublicBooking({
        slug: slug || state.publicSlug,
        customerName,
        phone,
        email,
        address,
        serviceName: selectedService.name,
        servicePrice: selectedService.price,
        serviceMode: selectedService.mode,
        dayLabel: selectedDay?.longLabel || dayLabel,
        appointmentDate: selectedDay?.isoDate || "",
        slotLabel: selectedSlot,
      });
      feedback.textContent = `Cita solicitada para ${customerName}. Servicio: ${selectedService.name}. ${selectedDay?.longLabel || dayLabel} - ${selectedSlot}. ${state.confirmationNote}`;
      feedback.classList.add("ok");
      bookingForm.reset();
      bookingService.value = "0";
      updateSelectedService();
    } catch (error) {
      feedback.textContent = error.message || "No fue posible registrar la reserva.";
      feedback.classList.remove("ok");
    }
  });
}
