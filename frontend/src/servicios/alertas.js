// Mensajes visuales con SweetAlert2 (éxito, error, confirmación y avisos).
import Swal from "sweetalert2";

const COLOR_PRIMARIO = "#1d3557";

export const toast = Swal.mixin({
  toast: true,
  position: "top-end",
  showConfirmButton: false,
  timer: 2500,
  timerProgressBar: true,
});

export function exito(mensaje, titulo = "¡Listo!") {
  return Swal.fire({ icon: "success", title: titulo, text: mensaje, confirmButtonColor: COLOR_PRIMARIO });
}

export function error(mensaje, titulo = "Ocurrió un problema") {
  return Swal.fire({ icon: "error", title: titulo, text: mensaje, confirmButtonColor: COLOR_PRIMARIO });
}

export function accesoDenegado(mensaje) {
  return Swal.fire({ icon: "warning", title: "Acceso denegado", text: mensaje, confirmButtonColor: COLOR_PRIMARIO });
}

export async function confirmar(mensaje, titulo = "¿Estás seguro?", textoBoton = "Sí, continuar") {
  const resultado = await Swal.fire({
    icon: "question",
    title: titulo,
    text: mensaje,
    showCancelButton: true,
    confirmButtonText: textoBoton,
    cancelButtonText: "Cancelar",
    confirmButtonColor: COLOR_PRIMARIO,
    cancelButtonColor: "#6c757d",
    reverseButtons: true,
  });
  return resultado.isConfirmed;
}
