// Diálogo de pago reutilizable (Adapter en la interfaz).
// Muestra solo las pasarelas habilitadas por el administrador (RF2) y pide
// el dato que necesita cada una. El MONTO no se envía: lo calcula el servidor.
import Swal from "sweetalert2";

import { api } from "./api";
import { soles } from "./formato";

const AYUDA = {
  YAPE: { campo: "celular", etiqueta: "Celular Yape (9 dígitos)", ejemplo: "987654321", icono: "📱", limite: 500 },
  PLIN: { campo: "celular", etiqueta: "Celular Plin (9 dígitos)", ejemplo: "912345678", icono: "📲" },
  PAYPAL: { campo: "email", etiqueta: "Correo de tu cuenta PayPal", ejemplo: "cliente@correo.com", icono: "💳" },
};

export async function pedirDatosPago(total) {
  const pasarelas = (await api.get("/pagos/pasarelas/")).filter((p) => p.habilitada);
  if (pasarelas.length === 0) throw new Error("No hay pasarelas de pago habilitadas.");

  // Una pasarela con límite por operación (ej. Yape S/ 500) se desactiva si el monto lo supera
  const superaLimite = (p) => AYUDA[p.codigo]?.limite && Number(total) > AYUDA[p.codigo].limite;
  const primera = pasarelas.find((p) => !superaLimite(p));
  if (!primera) throw new Error("El monto supera el límite de las pasarelas habilitadas.");

  const opciones = pasarelas.map((p) => `
    <label class="d-flex align-items-center gap-2 border rounded-3 p-2 mb-2 ${superaLimite(p) ? "opacity-50" : ""}"
           style="cursor:${superaLimite(p) ? "not-allowed" : "pointer"}">
      <input type="radio" name="sw-pasarela" value="${p.codigo}" ${p === primera ? "checked" : ""}
             ${superaLimite(p) ? "disabled" : ""}>
      <span>${AYUDA[p.codigo]?.icono || "💰"} <b>${p.nombre}</b>
        ${AYUDA[p.codigo]?.limite ? `<small class="text-muted"> · hasta ${soles(AYUDA[p.codigo].limite)} por operación</small>` : ""}
      </span>
    </label>`).join("");

  const { value } = await Swal.fire({
    title: `Pagar ${soles(total)}`,
    html: `
      <div class="text-start">
        <div class="small text-muted mb-2">Elige cómo pagar</div>
        ${opciones}
        <label id="sw-etiqueta" class="small text-muted mt-2 mb-1"></label>
        <input id="sw-dato" class="form-control">
      </div>`,
    showCancelButton: true, confirmButtonText: "Pagar ahora", cancelButtonText: "Cancelar",
    confirmButtonColor: "#1d4ed8",
    didOpen: () => {
      const actualizar = () => {
        const codigo = document.querySelector("input[name=sw-pasarela]:checked").value;
        const ayuda = AYUDA[codigo] || { etiqueta: "Dato de pago", ejemplo: "" };
        document.getElementById("sw-etiqueta").textContent = ayuda.etiqueta;
        document.getElementById("sw-dato").placeholder = `Ej. ${ayuda.ejemplo}`;
      };
      document.querySelectorAll("input[name=sw-pasarela]").forEach((r) => r.addEventListener("change", actualizar));
      actualizar();
    },
    preConfirm: () => {
      const pasarela = document.querySelector("input[name=sw-pasarela]:checked").value;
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