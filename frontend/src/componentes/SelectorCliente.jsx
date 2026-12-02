// Selector del cliente al que se le vende (solo personal de ventas).
// - Escribe un DNI (8 dígitos): si el cliente ya existe se selecciona; si no,
//   se consulta el servicio de DNI (Adapter + Proxy en el backend) y se
//   registra con sus nombres en un clic.
// - Escribe un nombre: busca entre los clientes registrados.
import { useState } from "react";
import Swal from "sweetalert2";

import { error, toast } from "../servicios/alertas";
import { api } from "../servicios/api";

export default function SelectorCliente({ cliente, onCambiar }) {
  const [texto, setTexto] = useState("");
  const [resultados, setResultados] = useState(null);
  const [buscando, setBuscando] = useState(false);

  function elegir(c) {
    onCambiar(c);
    setTexto("");
    setResultados(null);
    toast.fire({ icon: "success", title: `Cliente: ${c.nombre}` });
  }

  async function registrar(persona, fuente) {
    const { value, isConfirmed } = await Swal.fire({
      title: "Registrar cliente",
      html: `
        <div class="text-start">
          <div class="border rounded-3 p-3 mb-3 bg-light">
            <div class="small text-muted">DNI ${persona.dni} · Fuente: ${fuente}</div>
            <div class="fs-5 fw-semibold">${persona.nombre_completo}</div>
          </div>
          <label class="small text-muted mb-1" for="sw-correo">Correo (opcional, para enviarle su boleta)</label>
          <input id="sw-correo" type="email" class="form-control" placeholder="cliente@correo.com">
        </div>`,
      showCancelButton: true, confirmButtonText: "Registrar y seleccionar", cancelButtonText: "Cancelar",
      confirmButtonColor: "#1d4ed8",
      preConfirm: () => {
        const correo = document.getElementById("sw-correo").value.trim();
        if (correo && !/^\S+@\S+\.\S+$/.test(correo)) return Swal.showValidationMessage("Correo no válido");
        return correo;
      },
    });
    if (!isConfirmed) return;
    try {
      elegir(await api.post("/clientes/", { dni: persona.dni, email: value || "" }));
    } catch (e) {
      error(e.message, "No se pudo registrar");
    }
  }

  async function buscar(e) {
    e?.preventDefault();
    const q = texto.trim();
    if (!q) return;
    setBuscando(true);
    try {
      if (/^\d{8}$/.test(q)) {
        const r = await api.get(`/clientes/dni/${q}/`);
        if (r.registrado) elegir(r.cliente);
        else await registrar(r.persona, r.fuente);
      } else if (/^\d+$/.test(q)) {
        error("El DNI debe tener 8 dígitos.");
      } else {
        setResultados(await api.get(`/clientes/?q=${encodeURIComponent(q)}`));
      }
    } catch (err) {
      error(err.message, err.status === 404 ? "DNI no encontrado" : "No se pudo buscar");
    } finally {
      setBuscando(false);
    }
  }

  if (cliente) {
    return (
      <div className="border rounded-3 p-2 mb-3 d-flex justify-content-between align-items-center bg-primary-subtle">
        <div className="small">
          <div className="text-muted">Cliente</div>
          <div className="fw-semibold">{cliente.nombre}</div>
          <div className="text-muted">{cliente.dni ? `DNI ${cliente.dni}` : "Sin DNI"}</div>
        </div>
        <button className="btn btn-sm btn-outline-primary" onClick={() => onCambiar(null)}>Cambiar</button>
      </div>
    );
  }

  return (
    <div className="mb-3">
      <label className="form-label small fw-semibold" htmlFor="buscar-cliente">
        <i className="bi bi-person-vcard me-1"></i>Cliente (DNI o nombre)
      </label>
      <form className="input-group input-group-sm" onSubmit={buscar}>
        <input id="buscar-cliente" className="form-control" placeholder="Ej. 70000002 o Rosa" value={texto}
               maxLength={60} onChange={(e) => { setTexto(e.target.value); setResultados(null); }} />
        <button className="btn btn-primary" disabled={buscando || !texto.trim()}>
          {buscando ? <span className="spinner-border spinner-border-sm"></span> : <i className="bi bi-search"></i>}
        </button>
      </form>
      <div className="form-text">Con el DNI se completan los nombres automáticamente.</div>
      {resultados && (
        <div className="list-group list-group-flush border rounded-3 mt-2">
          {resultados.length === 0 && <div className="list-group-item small text-muted">Sin coincidencias. Prueba con el DNI.</div>}
          {resultados.map((c) => (
            <button key={c.id} type="button" className="list-group-item list-group-item-action small" onClick={() => elegir(c)}>
              <b>{c.nombre}</b> <span className="text-muted">{c.dni ? `· DNI ${c.dni}` : ""}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
