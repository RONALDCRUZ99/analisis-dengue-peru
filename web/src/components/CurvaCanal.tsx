"use client";
// Curva epidémica semanal sobre el canal endémico (método de cuartiles, OPS). Franjas: éxito (bajo q1),
// seguridad (q1–mediana), alerta (mediana–q3); por encima de q3 = epidemia. Semanas preliminares punteadas.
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

const M = { izq: 52, der: 12, arr: 10, abj: 26 };

export default function CurvaCanal({ semanal, canal, preliminares, titulo, alto = 260 }: Props) {
  const [log, setLog] = useState(false);
  const [caja, A] = useAncho<HTMLDivElement>();
  const [hover, setHover] = useState<number | null>(null);
  const svg = useRef<SVGSVGElement>(null);
  const ultima = Math.max(...semanal.map((s) => s[0]), 1);
  const nSemanas = Math.max(52, ultima);

  const { x, y, ticks, maximo } = useMemo(() => {
    const valores = [...semanal.map((s) => s[1]), ...canal.map((c) => c[3] ?? 0)];
    const maximo = Math.max(...valores, 10) * 1.08;
    const x = (se: number) => M.izq + ((se - 1) / (nSemanas - 1)) * (A - M.izq - M.der);
    const h = alto - M.arr - M.abj;
    const y = log
      ? (v: number) => alto - M.abj - (Math.log10(Math.max(v, 1)) / Math.log10(maximo)) * h
      : (v: number) => alto - M.abj - (v / maximo) * h;
    const ticks = log
      ? [1, 10, 100, 1000, 10000, 100000].filter((t) => t <= maximo)
      : [0, 1, 2, 3, 4].map((i) => (maximo / 1.08 / 4) * i).map((t) => Number(t.toPrecision(2)));
    return { x, y, ticks, maximo };
  }, [semanal, canal, log, alto, nSemanas, A]);

  const banda = (sup: number, inf: number | null) => {
    const pts = canal.filter((c) => c[sup] != null);
    if (!pts.length) return "";
    const arriba = pts.map((c) => `${x(c[0])},${y(c[sup] as number)}`);
    const abajo = [...pts].reverse().map((c) => `${x(c[0])},${y(inf == null ? (log ? 1 : 0) : (c[inf] ?? 0))}`);
    return [...arriba, ...abajo].join(" ");
  };
  const primeraPrel = Math.min(...preliminares, Infinity);
  const firmes = semanal.filter((s) => s[0] < primeraPrel);
  const prel = semanal.filter((s) => s[0] >= primeraPrel - 1);
  const linea = (ss: Semana[]) => ss.map((s) => `${x(s[0])},${y(s[1])}`).join(" ");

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
    ? sh[1] > (ch[3] as number) ? "epidemia" : sh[1] > (ch[2] ?? 0) ? "alerta" : sh[1] > (ch[1] ?? 0) ? "seguridad" : "éxito"
    : null;

  return (
    <div className="grafico" ref={caja}>
      <div className="titulo-con-control">
        <span className="oculto">{titulo}</span>
        <div className="control" role="group" aria-label="Escala del eje vertical">
          <button type="button" aria-pressed={!log} onClick={() => setLog(false)}>Lineal</button>
          <button type="button" aria-pressed={log} onClick={() => setLog(true)}>Logarítmica</button>
        </div>
      </div>
      <svg ref={svg} viewBox={`0 0 ${A} ${alto}`} role="img" aria-label={`${titulo}. Tabla equivalente debajo.`}
        onPointerMove={mover} onPointerLeave={() => setHover(null)}>
        <polygon points={banda(1, null)} fill="var(--exito)" opacity={0.18} />
        <polygon points={banda(2, 1)} fill="var(--seguridad)" opacity={0.22} />
        <polygon points={banda(3, 2)} fill="var(--alerta)" opacity={0.22} />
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
        <line className="base" x1={M.izq} x2={A - M.der} y1={y(log ? 1 : 0)} y2={y(log ? 1 : 0)} />
        <polyline points={linea(firmes)} fill="none" stroke="var(--serie-1)" strokeWidth={2} strokeLinejoin="round" />
        <polyline points={linea(prel)} fill="none" stroke="var(--serie-1)" strokeWidth={2} strokeDasharray="4 4" />
        {hover && sh && (
          <g>
            <line x1={x(hover)} x2={x(hover)} y1={M.arr} y2={alto - M.abj} stroke="var(--tinta-2)" strokeDasharray="2 3" />
            <circle cx={x(hover)} cy={y(sh[1])} r={4.5} fill="var(--serie-1)" stroke="var(--superficie)" strokeWidth={2} />
          </g>
        )}
      </svg>
      {hover && sh && (
        <div className="tooltip" style={{ left: `min(calc(${(x(hover) / A) * 100}% + 12px), calc(100% - 210px))`, top: 30 }}>
          <b>SE {hover}{preliminares.includes(hover) ? " (preliminar)" : ""}</b>
          <div>{num(sh[1])} casos{sh[2] != null ? ` · ${sh[2]} fallecidos` : ""}</div>
          {ch?.[3] != null && <div>Habitual: {num(ch[1])} – {num(ch[3])} (cuartiles 1 a 3)</div>}
          {zonaHover && <div>Zona: <b>{zonaHover}</b></div>}
        </div>
      )}
      <div className="leyenda-serie">
        <span><i style={{ background: "var(--serie-1)" }} />Casos por semana</span>
        <span><i style={{ background: "var(--exito)", opacity: 0.4 }} />Éxito</span>
        <span><i style={{ background: "var(--seguridad)", opacity: 0.5 }} />Seguridad</span>
        <span><i style={{ background: "var(--alerta)", opacity: 0.5 }} />Alerta</span>
        <span>Encima de las franjas: epidemia{preliminares.length ? ` · línea punteada: ${preliminares.length === 1 ? `semana ${preliminares[0]} preliminar` : `semanas ${preliminares.join(" y ")} preliminares`}` : ""}</span>
        {maximo > 0 && !log && <span>¿El canal casi no se ve? Pruebe la escala logarítmica.</span>}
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
