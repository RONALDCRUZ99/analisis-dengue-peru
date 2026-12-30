"use client";
// Barras verticales con resumen al pasar el mouse. `divergente`: positivo y negativo en dos colores
// (cálido/frío o más/menos), con la línea de cero como referencia.
import { useState } from "react";
import { num } from "@/lib/formato";
import { useAncho } from "@/lib/useAncho";

export interface Barra {
  etiqueta: string;
  valor: number | null;
  detalle?: string;
  tenue?: boolean;
  etiqueta_valor?: boolean;
}

interface Props {
  datos: Barra[];
  titulo: string;
  unidad?: string;
  decimales?: number;
  alto?: number;
  divergente?: boolean;
  colorPos?: string;
  colorNeg?: string;
  marcasCada?: number;
  referencias?: { valor: number; texto: string; color?: string }[];
}


export default function Barras({
  datos, titulo, unidad = "", decimales = 0, alto = 180, divergente = false,
  colorPos = "var(--serie)", colorNeg = "var(--frio)", marcasCada = 4, referencias = [],
}: Props) {
  const [hover, setHover] = useState<number | null>(null);
  const [caja, A] = useAncho<HTMLDivElement>();
  const M = { izq: 46, der: 8, arr: datos.some((d) => d.etiqueta_valor) ? 22 : 10, abj: 22 };
  const valores = datos.map((d) => d.valor ?? 0);
  const max = Math.max(...valores, ...referencias.map((r) => r.valor), 0);
  const min = divergente ? Math.min(...valores, 0) : 0;
  const rango = max - min || 1;
  const h = alto - M.arr - M.abj;
  const y = (v: number) => M.arr + ((max - v) / rango) * h;
  const paso = (A - M.izq - M.der) / datos.length;
  const ticks = divergente && min < -rango * 0.05 ? [min, 0, max] : [0, max / 2, max];
  const cada = Math.max(marcasCada, Math.ceil(56 / paso));
  const fmt = (v: number) => `${v > 0 && divergente ? "+" : ""}${num(Math.abs(v) < 10 ** -decimales / 2 ? 0 : v, decimales)}${unidad}`;

  return (
    <div className="grafico" ref={caja}>
      <svg viewBox={`0 0 ${A} ${alto}`} role="img" aria-label={titulo} onPointerLeave={() => setHover(null)}>
        <g className="eje">
          {ticks.map((t, i) => (
            <g key={i}>
              <line x1={M.izq} x2={A - M.der} y1={y(t)} y2={y(t)} />
              <text x={M.izq - 6} y={y(t) + 4} textAnchor="end">{fmt(Number(t.toPrecision(3)))}</text>
            </g>
          ))}
          {datos.map((d, i) =>
            i % cada === 0 ? (
              <text key={i} x={M.izq + i * paso + paso / 2} y={alto - 6} textAnchor="middle">{d.etiqueta}</text>
            ) : null,
          )}
        </g>
        <defs>
          <pattern id="rayado" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <rect width="6" height="6" fill={colorPos} opacity={0.35} /><line x1="0" y1="0" x2="0" y2="6" stroke={colorPos} strokeWidth="3" />
          </pattern>
        </defs>
        <line className="base" x1={M.izq} x2={A - M.der} y1={y(0)} y2={y(0)} />
        {referencias.map((r) => (
          <g key={r.texto}>
            <line x1={M.izq} x2={A - M.der} y1={y(r.valor)} y2={y(r.valor)} stroke={r.color ?? "var(--text-3)"} strokeDasharray="5 4" strokeWidth={1.2} />
            <text x={M.izq + 6} y={y(r.valor) - 5} className="etq-ref" style={{ fill: r.color ?? "var(--text-2)" }}>{r.texto}</text>
          </g>
        ))}
        {datos.map((d, i) => {
          if (d.valor == null) return null;
          const top = y(Math.max(d.valor, 0));
          const alto_ = Math.max(Math.abs(y(d.valor) - y(0)), 1);
          return (
            <g key={i} onPointerEnter={() => setHover(i)} onFocus={() => setHover(i)} onBlur={() => setHover(null)} tabIndex={-1}>
              <rect x={M.izq + i * paso} y={M.arr} width={paso} height={h} fill="transparent" />
              <rect
                x={M.izq + i * paso + paso * 0.12}
                y={top}
                width={Math.max(paso * 0.76, 1)}
                height={alto_}
                rx={Math.min(3, paso * 0.3)}
                fill={d.tenue ? "url(#rayado)" : d.valor >= 0 ? colorPos : colorNeg}
                opacity={hover === null || hover === i ? 1 : 0.55}
              />
              {d.etiqueta_valor && paso >= 28 && (
                <text x={M.izq + i * paso + paso / 2} y={top - 6} textAnchor="middle" className="etq-dato">{num(d.valor)}</text>
              )}
            </g>
          );
        })}
      </svg>
      {hover !== null && datos[hover] && (
        <div className="tooltip" style={{ left: `min(calc(${((M.izq + hover * paso) / A) * 100}% + 10px), calc(100% - 200px))`, top: 4 }}>
          <b>{datos[hover].etiqueta}</b>
          <div>{datos[hover].valor == null ? "sin dato" : fmt(datos[hover].valor as number)}</div>
          {datos[hover].detalle && <div className="ayuda">{datos[hover].detalle}</div>}
        </div>
      )}
      <details className="ver-tabla">
        <summary>Ver tabla</summary>
        <div className="tabla-envoltura">
          <table>
            <tbody>
              {datos.map((d, i) => (
                <tr key={i}><td>{d.etiqueta}</td><td className="n">{d.valor == null ? "—" : fmt(d.valor)}</td><td>{d.detalle ?? ""}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </div>
  );
}
