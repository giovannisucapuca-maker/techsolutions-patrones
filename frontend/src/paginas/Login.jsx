import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";

import Logo from "../componentes/Logo";
import { useAuth } from "../context/AuthContext";
import { error, toast } from "../servicios/alertas";

const USUARIOS_DEMO = ["admin", "gerente", "contador", "compras", "vendedor", "cliente"];

export default function Login() {
  const { usuario, login } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [verClave, setVerClave] = useState(false);
  const [enviando, setEnviando] = useState(false);

  if (usuario) return <Navigate to="/" replace />;

  async function enviar(e) {
    e.preventDefault();
    setEnviando(true);
    try {
      const u = await login(username, password);
      toast.fire({ icon: "success", title: `Bienvenido(a), ${u.nombre}` });
      navigate("/");
    } catch (err) {
      error(err.message, "No se pudo iniciar sesión");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="ts-login d-flex align-items-center justify-content-center p-3">
      <div className="card ts-tarjeta p-4" style={{ maxWidth: 400, width: "100%" }}>
        <div className="text-center mb-4">
          <Logo tamano={48} conTexto={false} />
          <h1 className="h4 mt-3 mb-0">Tech<b>Solutions</b></h1>
          <small className="text-muted">Plataforma de gestión empresarial para pymes</small>
        </div>

        <form onSubmit={enviar}>
          <div className="mb-3">
            <label className="form-label" htmlFor="usuario">Usuario</label>
            <div className="input-group">
              <span className="input-group-text"><i className="bi bi-person"></i></span>
              <input id="usuario" className="form-control" value={username}
                     onChange={(e) => setUsername(e.target.value)} required autoFocus />
            </div>
          </div>
          <div className="mb-4">
            <label className="form-label" htmlFor="clave">Contraseña</label>
            <div className="input-group">
              <span className="input-group-text"><i className="bi bi-lock"></i></span>
              <input id="clave" type={verClave ? "text" : "password"} className="form-control" value={password}
                     onChange={(e) => setPassword(e.target.value)} required />
              <button type="button" className="btn btn-outline-secondary" onClick={() => setVerClave((v) => !v)}
                      title={verClave ? "Ocultar contraseña" : "Mostrar contraseña"}
                      aria-label={verClave ? "Ocultar contraseña" : "Mostrar contraseña"}>
                <i className={`bi ${verClave ? "bi-eye-slash" : "bi-eye"}`}></i>
              </button>
            </div>
          </div>
          <button className="btn btn-primary w-100" disabled={enviando}>
            {enviando ? <span className="spinner-border spinner-border-sm"></span> : "Ingresar"}
          </button>
        </form>

        <hr />
        <small className="text-muted d-block mb-2">Usuarios de prueba (clave: <b>demo12345</b>):</small>
        <div className="d-flex flex-wrap gap-1">
          {USUARIOS_DEMO.map((u) => (
            <button key={u} type="button" className="btn btn-outline-secondary btn-sm"
                    onClick={() => { setUsername(u); setPassword("demo12345"); }}>
              {u}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
