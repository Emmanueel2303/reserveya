async function initCheckout() {
  let state;
  const health = await apiClient.health();

  try {
    state = await loadPrivateState();
  } catch (error) {
    clearSession();
    window.location.href = "./auth.html#login";
    return;
  }

  if (!state) {
    window.location.href = "./auth.html#register";
    return;
  }

  const url = new URL(window.location.href);
  const requestedPlan = url.searchParams.get("plan");
  if (PLAN_CATALOG[requestedPlan]) {
    state.billing.selectedPlan = requestedPlan;
    state.billing.status = "pending";
  }

  const transactionIdFromUrl = url.searchParams.get("id") || url.searchParams.get("transaction_id");
  const referenceFromUrl = url.searchParams.get("reference") || "";
  const planRadios = document.querySelectorAll('input[name="plan"]');
  const paymentForm = document.getElementById("payment-form");
  const feedback = document.getElementById("payment-feedback");
  const payerNameInput = document.getElementById("payer-name");
  const invoiceEmailInput = document.getElementById("invoice-email");
  const submitButton = paymentForm?.querySelector('button[type="submit"]');
  const environmentBox = document.getElementById("wompi-environment-box");

  function renderEnvironmentBox() {
    if (!environmentBox) return;

    if (!health?.wompiConfigured) {
      environmentBox.innerHTML =
        "Wompi aún no est? configurado en este servidor. Cuando carguemos las llaves, desde aquí podrás probar el checkout oficial.";
      environmentBox.classList.remove("ok");
      return;
    }

    if (health.wompiEnvironment === "test") {
      environmentBox.innerHTML = `
        <strong>Modo sandbox de Wompi activo</strong><br />
        Aquí no se realiza un cobro real ni se mueve dinero a tu cuenta. Puedes probar el flujo completo con datos oficiales de sandbox:<br />
        Tarjeta aprobada: <code>4242 4242 4242 4242</code><br />
        Tarjeta rechazada: <code>4111 1111 1111 1111</code><br />
        Nequi aprobado: <code>3991111111</code><br />
        Nequi rechazado: <code>3992222222</code><br />
        PSE: elige <code>Banco que aprueba</code> o <code>Banco que rechaza</code><br />
        Botón Bancolombia: Wompi te llevar? a una pantalla de prueba para escoger el resultado.
      `;
      environmentBox.classList.add("ok");
      return;
    }

    environmentBox.innerHTML =
      "Wompi est? en modo real. Cualquier pago aprobado puede generar un cobro real. Si quieres seguir solo con simulación, usa llaves sandbox.";
    environmentBox.classList.remove("ok");
  }

  function getSelectedPlanId() {
    return document.querySelector('input[name="plan"]:checked')?.value || state.billing.selectedPlan;
  }

  function renderCheckoutSummary() {
    const plan = getPlanDetails(getSelectedPlanId());
    fillText(document.getElementById("checkout-business-name"), state.businessName);
    fillText(document.getElementById("summary-plan-name"), `${plan.shortName} (${plan.cycle})`);
    fillText(document.getElementById("summary-plan-total"), formatCurrency(plan.amount));
    fillText(
      document.getElementById("summary-owner-email"),
      invoiceEmailInput?.value.trim() || state.billing.invoiceSentTo || state.ownerEmail,
    );
    fillText(document.getElementById("summary-plan-status"), getBillingStatusLabel(state.billing.status));
    fillText(document.getElementById("invoice-number"), state.billing.invoiceNumber || "Se generara al confirmar");
    fillText(
      document.getElementById("invoice-copy"),
      state.billing.invoiceNumber
        ? `Factura registrada para ${state.billing.invoiceSentTo || state.ownerEmail}.`
        : "La factura quedara asociada al correo que uses en Wompi.",
    );

    planRadios.forEach((radio) => {
      radio.closest(".plan-option")?.classList.toggle("selected", radio.checked);
    });
  }

  function getTrimmed(formData, key) {
    return String(formData.get(key) || "").trim();
  }

  async function confirmTransaction(transactionId, attempt = 0, reference = "") {
    feedback.textContent =
      attempt === 0
        ? "Confirmando el resultado con Wompi..."
        : "Wompi sigue procesando el pago. Estamos consultando de nuevo...";
    feedback.classList.remove("ok");

    try {
      const result = await verifyWompiCheckout(transactionId, reference);
      state = normalizeState(result.state);
      renderCheckoutSummary();

      if (state.billing.status === "verified") {
        feedback.textContent = `Pago verificado. Factura ${state.billing.invoiceNumber} lista para ${state.billing.invoiceSentTo || invoiceEmailInput?.value || state.ownerEmail}. Entrando al panel...`;
        feedback.classList.add("ok");
        window.setTimeout(() => {
          window.location.href = "./dashboard.html?payment=success";
        }, 900);
        return;
      }

      if (result.status === "pending" && attempt < 5) {
        window.setTimeout(() => {
          void confirmTransaction(transactionId, attempt + 1, reference);
        }, 4000);
        return;
      }

      if (result.status === "declined") {
        feedback.textContent = "Wompi reporto que el pago fue rechazado. Puedes intentarlo de nuevo.";
        return;
      }

      if (result.status === "error") {
        feedback.textContent = "Wompi devolvio un error en el pago. Revisa el intento y vuelve a cobrar.";
        return;
      }

      feedback.textContent =
        "El pago sigue en proceso en Wompi. Si ya pagaste, espera unos segundos y vuelve a esta pantalla.";
    } catch (error) {
      feedback.textContent = error.message || "No fue posible confirmar el pago con Wompi.";
      feedback.classList.remove("ok");
    }
  }

  payerNameInput.value = state.billing.payerName || state.ownerName;
  invoiceEmailInput.value = state.billing.invoiceSentTo || state.ownerEmail;

  planRadios.forEach((radio) => {
    radio.checked = radio.value === state.billing.selectedPlan;
    radio.addEventListener("change", () => {
      state.billing.selectedPlan = radio.value;
      state.billing.status = "pending";
      renderCheckoutSummary();
    });
  });

  invoiceEmailInput?.addEventListener("input", renderCheckoutSummary);
  renderCheckoutSummary();
  renderEnvironmentBox();

  if (transactionIdFromUrl) {
    void confirmTransaction(transactionIdFromUrl);
  } else if (referenceFromUrl) {
    void confirmTransaction("", 0, referenceFromUrl);
  }

  paymentForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const formData = new FormData(paymentForm);
    const payerName = getTrimmed(formData, "payerName");
    const invoiceEmail = getTrimmed(formData, "invoiceEmail");
    const selectedPlan = getSelectedPlanId();

    if (!payerName) {
      feedback.textContent = "Ingresa el nombre del pagador.";
      feedback.classList.remove("ok");
      return;
    }

    if (!invoiceEmail) {
      feedback.textContent = "Ingresa el correo donde debe llegar la factura.";
      feedback.classList.remove("ok");
      return;
    }

    try {
      submitButton?.setAttribute("disabled", "disabled");
      state.billing.selectedPlan = selectedPlan;
      state.billing.status = "pending";
      renderCheckoutSummary();

      if (!(await apiClient.available())) {
        state = await checkoutSubscription({
          selectedPlan,
          method: "wompi",
          payerName,
          invoiceEmail,
        });
        renderCheckoutSummary();
        feedback.textContent = `Pago verificado en modo demo local. Factura ${state.billing.invoiceNumber} lista para ${invoiceEmail}.`;
        feedback.classList.add("ok");
        window.setTimeout(() => {
          window.location.href = "./dashboard.html?payment=success";
        }, 800);
        return;
      }

      const payment = await prepareWompiCheckout({
        selectedPlan,
        payerName,
        invoiceEmail,
      });

      feedback.textContent = payment.redirectUrl
        ? "Se abri? el checkout oficial de Wompi. Completa el pago y volverás aquí para confirmarlo."
        : "Se abri? el checkout oficial de Wompi en modo local. Completa la simulación y confirmaremos el resultado desde la misma página.";
      feedback.classList.remove("ok");

      const checkoutPromise = openWompiCheckout(payment);
      submitButton?.removeAttribute("disabled");
      void checkoutPromise
        .then((result) => {
          const callbackTransactionId = result?.transaction?.id;
          if (callbackTransactionId) {
            void confirmTransaction(callbackTransactionId);
          }
        })
        .catch((error) => {
          feedback.textContent = error.message || "No fue posible abrir el checkout de Wompi.";
          feedback.classList.remove("ok");
        });
    } catch (error) {
      feedback.textContent = error.message || "No fue posible verificar el pago.";
      feedback.classList.remove("ok");
    } finally {
      submitButton?.removeAttribute("disabled");
    }
  });
}
