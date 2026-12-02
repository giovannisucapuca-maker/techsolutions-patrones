// Logo de TechSolutions (SVG propio).
export default function Logo({ tamano = 32, conTexto = true, claro = false }) {
  return (
    <span className="d-inline-flex align-items-center gap-2">
      <svg width={tamano} height={tamano} viewBox="0 0 32 32" aria-hidden="true">
        <rect width="32" height="32" rx="8" fill={claro ? "#ffffff" : "#1d3557"} />
        <path d="M9 10h14M16 10v13" stroke={claro ? "#1d3557" : "#ffffff"} strokeWidth="3" strokeLinecap="round" />
        <circle cx="23" cy="22" r="3" fill="#e63946" />
      </svg>
      {conTexto && <span className="ts-marca">Tech<b>Solutions</b></span>}
    </span>
  );
}
