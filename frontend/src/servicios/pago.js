// Diálogo de pago reutilizable (Adapter en la interfaz).
// Muestra solo las pasarelas habilitadas por el administrador (RF2) y pide
// el dato que necesita cada una. El MONTO no se envía: lo calcula el servidor.
// Tarjeta (Mercado Pago): el formulario oficial (Card Payment Brick) envía los datos
// de la tarjeta directo a Mercado Pago y nos devuelve un TOKEN; nuestro servidor
// nunca ve el número de la tarjeta.
import Swal from "sweetalert2";

import { api } from "./api";
import { soles } from "./formato";

const AYUDA = {
  YAPE: { campo: "celular", etiqueta: "Celular Yape (9 dígitos)", ejemplo: "987654321", icono: "📱", limite: 500 },
  PLIN: { campo: "celular", etiqueta: "Celular Plin (9 dígitos)", ejemplo: "912345678", icono: "📲" },
  PAYPAL: { campo: "email", etiqueta: "Correo de tu cuenta PayPal", ejemplo: "cliente@correo.com", icono: "🅿️" },
  MERCADOPAGO: { tarjeta: true, icono: "💳", detalle: "Visa, Mastercard, Amex · pago seguro" },
};

// ---------- SDK de Mercado Pago (se carga solo cuando se elige tarjeta) ----------
function cargarSdkMercadoPago() {
  if (window.MercadoPago) return Promise.resolve();
  return new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = "https://sdk.mercadopago.com/js/v2";
    s.onload = resolve;
    s.onerror = () => reject(new Error("No se pudo cargar Mercado Pago. Revisa tu conexión a internet."));
    document.head.appendChild(s);
  });
}

async function montarFormularioTarjeta(publicKey, monto, alEnviar) {
  await cargarSdkMercadoPago();
  const mp = new window.MercadoPago(publicKey, { locale: "es-PE" });
  return mp.bricks().create("cardPayment", "mp-tarjeta", {
    initialization: { amount: Number(monto) },
    customization: { visual: { style: { theme: "default" } }, paymentMethods: { maxInstallments: 1 } },
    callbacks: {
      onReady: () => document.getElementById("mp-cargando")?.remove(),
      onSubmit: (formData) => { alEnviar(formData); return Promise.resolve(); },
      onError: (e) => console.error("Mercado Pago:", e),
    },
  });
}

export async function pedirDatosPago(total) {
  const pasarelas = (await api.get("/pagos/pasarelas/")).filter((p) => p.habilitada);
  if (pasarelas.length === 0) throw new Error("No hay pasarelas de pago habilitadas.");

  // Una pasarela con límite por operación (ej. Yape S/ 500) se desactiva si el monto lo supera
  const superaLimite = (p) => AYUDA[p.codigo]?.limite && Number(total) > AYUDA[p.codigo].limite;
  const primera = pasarelas.find((p) => !superaLimite(p));
  if (!primera) throw new Error("El monto supera el límite de las pasarelas habilitadas.");

  const opciones = pasarelas.map((p) => {
    const a = AYUDA[p.codigo] || {};
    const nota = a.limite ? `hasta ${soles(a.limite)} por operación` : a.detalle || "";
    return `
    <label class="d-flex align-items-center gap-2 border rounded-3 p-2 mb-2 ${superaLimite(p) ? "opacity-50" : ""}"
           style="cursor:${superaLimite(p) ? "not-allowed" : "pointer"}">
      <input type="radio" name="sw-pasarela" value="${p.codigo}" ${p === primera ? "checked" : ""}
             ${superaLimite(p) ? "disabled" : ""}>
      <span>${a.icono || "💰"} <b>${p.nombre}</b>${nota ? `<small class="text-muted"> · ${nota}</small>` : ""}</span>
    </label>`;
  }).join("");

  let datosTarjeta = null;      // lo llena el Brick al pulsar su botón "Pagar"
  let formulario = null;        // controlador del Brick (para desmontarlo al cerrar)

  const { value } = await Swal.fire({
    title: `Pagar ${soles(total)}`,
    width: 600,
    html: `
      <div class="text-start">
        <div class="small text-muted mb-2">Elige cómo pagar</div>
        ${opciones}
        <div id="sw-simple">
          <label id="sw-etiqueta" class="small text-muted mt-2 mb-1"></label>
          <input id="sw-dato" class="form-control">
        </div>
        <div id="sw-tarjeta" style="display:none">
          <div id="mp-cargando" class="text-center text-muted small py-3">
            <span class="spinner-border spinner-border-sm me-2"></span>Cargando formulario seguro de Mercado Pago…
          </div>
          <div id="mp-tarjeta"></div>
        </div>
      </div>`,
    showCancelButton: true, confirmButtonText: "Pagar ahora", cancelButtonText: "Cancelar",
    confirmButtonColor: "#1d4ed8",
    didOpen: () => {
      const actualizar = async () => {
        const codigo = document.querySelector("input[name=sw-pasarela]:checked").value;
        const ayuda = AYUDA[codigo] || { etiqueta: "Dato de pago", ejemplo: "" };
        Swal.resetValidationMessage();
        // Con tarjeta se usa el botón propio del formulario de Mercado Pago
        document.getElementById("sw-simple").style.display = ayuda.tarjeta ? "none" : "";
        document.getElementById("sw-tarjeta").style.display = ayuda.tarjeta ? "" : "none";
        Swal.getConfirmButton().style.display = ayuda.tarjeta ? "none" : "";
        if (!ayuda.tarjeta) {
          document.getElementById("sw-etiqueta").textContent = ayuda.etiqueta;
          document.getElementById("sw-dato").placeholder = `Ej. ${ayuda.ejemplo}`;
          return;
        }
        if (formulario) return;
        const publicKey = pasarelas.find((p) => p.codigo === codigo)?.datos_publicos?.public_key;
        try {
          formulario = await montarFormularioTarjeta(publicKey, total, (formData) => {
            datosTarjeta = formData;
            Swal.clickConfirm();
          });
        } catch (e) {
          Swal.showValidationMessage(e.message);
        }
      };
      document.querySelectorAll("input[name=sw-pasarela]").forEach((r) => r.addEventListener("change", actualizar));
      actualizar();
    },
    willClose: () => formulario?.unmount(),
    preConfirm: () => {
      const pasarela = document.querySelector("input[name=sw-pasarela]:checked").value;
      if (AYUDA[pasarela]?.tarjeta) {
        if (!datosTarjeta) return Swal.showValidationMessage("Completa los datos de la tarjeta");
        return { pasarela, ...datosTarjeta };       // token, payment_method_id, installments, payer...
      }
      const dato = document.getElementById("sw-dato").value.trim();
      if (!dato) return Swal.showValidationMessage("Completa el dato de pago");
      const campo = AYUDA[pasarela]?.campo || "celular";
      if (campo === "celular" && !/^9\d{8}$/.test(dato)) {
        return Swal.showValidationMessage("El celular debe tener 9 dígitos y empezar con 9");
      }
      return { pasarela, [campo]: dato };
    },
  });
  return value || null;
}
