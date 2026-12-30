"use client";
// Curva epidémica semanal sobre el canal endémico (método de cuartiles, OPS). Franjas: éxito (bajo q1),
// seguridad (q1–mediana), alerta (mediana–q3) y zona de epidemia (sobre q3, tono rojo). Las semanas
// preliminares llevan sombreado «en consolidación» y línea punteada. Tres vistas: lineal, logarítmica y
// «zoom al canal» (recorta la curva para ver bien las franjas).
import { useMemo, useRef, useState } from "react";
import type { Canal, Semana } from "@/lib/tipos";
import { num } from "@/lib/formato";
import { useAncho } from "@/lib/useAncho";

interface Props {
  semanal: Semana[];
  canal: Canal[];
  preliminares: number[];
  titulo: string;
  alto?: number;
}

type Vista = "lineal" | "log" | "canal";
const M = { izq: 52, der: 14, arr: 14, abj: 26 };

export default function CurvaCanal({ semanal, canal, preliminares, titulo, alto = 280 }: Props) {
  const [vista, setVista] = useState<Vista>("lineal");
  const [hover, setHover] = useState<number | null>(null);
  const [caja, A] = useAncho<HTMLDivElement>();
  const svg = useRef<SVGSVGElement>(null);
  const ultima = Math.max(...semanal.map((s) => s[0]), 1);
  const nSemanas = Math.max(52, ultima);
  const log = vista === "log";

  const { x, y, ticks } = useMemo(() => {
    const maxCanal = Math.max(...canal.map((c) => c[3] ?? 0), 10);
    const maximo = vista === "canal" ? maxCanal * 1.6 : Math.max(...semanal.map((s) => s[1]), maxCanal, 10) * 1.1;
    const x = (se: number) => M.izq + ((se - 1) / (nSemanas - 1)) * (A - M.izq - M.der);
    const h = alto - M.arr - M.abj;
    const y = log
      ? (v: number) => alto - M.abj - (Math.log10(Math.max(v, 1)) / Math.log10(maximo)) * h
      : (v: number) => alto - M.abj - (Math.min(v, maximo) / maximo) * h;
    const ticks = log
      ? [1, 10, 100, 1000, 10000, 100000].filter((t) => t <= maximo)
      : [0, 1, 2, 3, 4].map((i) => Number(((maximo / 1.1 / 4) * i).toPrecision(2)));
    return { x, y, ticks };
  }, [semanal, canal, vista, log, alto, nSemanas, A]);

  const banda = (sup: number | "top", inf: number | null) => {
    const pts = canal.filter((c) => sup === "top" || c[sup] != null);
    if (!pts.length) return "";
    const arriba = pts.map((c) => `${x(c[0])},${sup === "top" ? M.arr : y(c[sup] as number)}`);
    const abajo = [...pts].reverse().map((c) => `${x(c[0])},${y(inf == null ? (log ? 1 : 0) : (c[inf] ?? 0))}`);
    return [...arriba, ...abajo].join(" ");
  };
  const primeraPrel = Math.min(...preliminares, Infinity);
  const firmes = semanal.filter((s) => s[0] < primeraPrel);
  const prel = semanal.filter((s) => s[0] >= primeraPrel - 1);
  const linea = (ss: Semana[]) => ss.map((s) => `${x(s[0])},${y(s[1])}`).join(" ");
  const pico = firmes.reduce<Semana | null>((m, s) => (!m || s[1] > m[1] ? s : m), null);

  const mover = (e: React.PointerEvent) => {
    const b = svg.current?.getBoundingClientRect();
    if (!b) return;
    const px = ((e.clientX - b.left) / b.width) * A;
    const se = Math.round(((px - M.izq) / (A - M.izq - M.der)) * (nSemanas - 1) + 1);
    setHover(se >= 1 && se <= ultima ? se : null);
  };
  const sh = hover ? semanal.find((s) => s[0] === hover) : null;
  const ch = hover ? canal.find((c) => c[0] === hover) : null;
  const zonaHover = sh && ch?.[3] != null
    ? sh[1] > (ch[3] as number) ? "epidemia" : sh[1] > (ch[2] ?? 0) ? "alerta" : sh[1] > (ch[1] ?? 0) ? "seguridad" : "exito"
    : null;
  const textoZona: Record<string, string> = { epidemia: "▲ Epidemia", alerta: "● Alerta", seguridad: "■ Seguridad", exito: "▼ Éxito" };

  return (
    <div className="grafico" ref={caja}>
      <div className="segmentado" role="group" aria-label="Vista del gráfico" style={{ marginBottom: 8 }}>
        {(["lineal", "log", "canal"] as Vista[]).map((v) => (
          <button key={v} type="button" className="pill chica" aria-pressed={vista === v} onClick={() => setVista(v)}>
            {v === "lineal" ? "Lineal" : v === "log" ? "Logarítmica" : "Zoom al canal"}
          </button>
        ))}
      </div>
      <svg ref={svg} viewBox={`0 0 ${A} ${alto}`} role="img" aria-label={`${titulo}. Tabla equivalente debajo.`}
        onPointerMove={mover} onPointerLeave={() => setHover(null)}>
        <defs>
          <clipPath id="recorte-curva"><rect x={M.izq} y={M.arr} width={A - M.izq - M.der} height={alto - M.arr - M.abj} /></clipPath>
        </defs>
        <polygon points={banda("top", 3)} fill="var(--epi-epidemia)" opacity={0.08} />
        <polygon points={banda(3, 2)} fill="var(--epi-alerta)" opacity={0.2} />
        <polygon points={banda(2, 1)} fill="var(--epi-seguridad)" opacity={0.22} />
        <polygon points={banda(1, null)} fill="var(--epi-exito)" opacity={0.2} />
        {preliminares.length > 0 && (
          <rect x={x(primeraPrel) - 6} y={M.arr} width={x(ultima) - x(primeraPrel) + 12} height={alto - M.arr - M.abj}
            fill="var(--text-3)" opacity={0.1} />
        )}
        <g className="eje">
          {ticks.map((t) => (
            <g key={t}>
              <line x1={M.izq} x2={A - M.der} y1={y(t)} y2={y(t)} />
              <text x={M.izq - 6} y={y(t) + 4} textAnchor="end">{num(t)}</text>
            </g>
          ))}
          {(A < 420 ? [1, 13, 26, 39, 52] : [1, 10, 20, 30, 40, 52]).map((se) => (
            <text key={se} x={x(se)} y={alto - 8} textAnchor="middle">SE {se}</text>
          ))}
        </g>
        <text x={M.izq + 8} y={M.arr + 16} className="etq-ref" style={{ fill: "var(--epi-epidemia)" }}>Zona de epidemia</text>
        <line className="base" x1={M.izq} x2={A - M.der} y1={y(log ? 1 : 0)} y2={y(log ? 1 : 0)} />
        <g clipPath="url(#recorte-curva)">
          <polyline points={linea(firmes)} fill="none" stroke="var(--serie)" strokeWidth={2.2} strokeLinejoin="round" />
          <polyline points={linea(prel)} fill="none" stroke="var(--serie)" strokeWidth={2.2} strokeDasharray="4 4" />
        </g>
        {pico && vista !== "canal" && (
          <g>
            <circle cx={x(pico[0])} cy={y(pico[1])} r={4} fill="var(--serie)" stroke="var(--surface)" strokeWidth={2} />
            <text x={x(pico[0]) - 8} y={y(pico[1]) - 8} textAnchor="end" className="etq-dato">SE {pico[0]}: {num(pico[1])}</text>
          </g>
        )}
        {preliminares.length > 0 && (
          <text x={x(ultima)} y={alto - M.abj - 8} textAnchor="end" className="etq-ref" style={{ fill: "var(--text-3)" }}>en consolidación</text>
        )}
        {hover && sh && (
          <g>
            <line x1={x(hover)} x2={x(hover)} y1={M.arr} y2={alto - M.abj} stroke="var(--text-3)" strokeDasharray="2 3" />
            <circle cx={x(hover)} cy={y(sh[1])} r={4.5} fill="var(--serie)" stroke="var(--surface)" strokeWidth={2} />
          </g>
        )}
      </svg>
      {hover && sh && (
        <div className="tooltip" style={{ left: Math.min(x(hover) + 12, A - 230), top: 40 }}>
          <b>SE {hover}{preliminares.includes(hover) ? " · preliminar" : ""}</b>
          <div>{num(sh[1])} casos{sh[2] != null ? ` · ${sh[2]} fallecidos` : ""}</div>
          {ch?.[3] != null && <div>Habitual: {num(ch[1])} – {num(ch[3])} (cuartiles 1 a 3)</div>}
          {zonaHover && <div><span className={`badge ${zonaHover}`}>{textoZona[zonaHover]}</span></div>}
        </div>
      )}
      <div className="leyenda-serie">
        <span><i style={{ background: "var(--serie)" }} />Casos por semana</span>
        <span><i style={{ background: "var(--epi-exito)", opacity: 0.5 }} />Éxito</span>
        <span><i style={{ background: "var(--epi-seguridad)", opacity: 0.5 }} />Seguridad</span>
        <span><i style={{ background: "var(--epi-alerta)", opacity: 0.5 }} />Alerta</span>
        <span><i style={{ background: "var(--epi-epidemia)", opacity: 0.25 }} />Epidemia</span>
        {preliminares.length > 0 && <span><i style={{ background: "var(--text-3)", opacity: 0.25 }} />SE {preliminares.join(", ")} en consolidación (notificación tardía)</span>}
      </div>
      <details className="ver-tabla">
        <summary>Ver tabla</summary>
        <div className="tabla-envoltura">
          <table>
            <thead><tr><th>Semana</th><th className="n">Casos</th><th className="n">Cuartil 1</th><th className="n">Mediana</th><th className="n">Cuartil 3</th></tr></thead>
            <tbody>
              {semanal.map((s) => {
                const c = canal.find((k) => k[0] === s[0]);
                return (
                  <tr key={s[0]}>
                    <td>SE {s[0]}{preliminares.includes(s[0]) ? " (prel.)" : ""}</td>
                    <td className="n">{num(s[1])}</td><td className="n">{num(c?.[1])}</td>
                    <td className="n">{num(c?.[2])}</td><td className="n">{num(c?.[3])}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </details>
    </div>
  );
}
