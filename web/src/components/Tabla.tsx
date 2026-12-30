"use client";
// Tabla ordenable con buscador opcional y «ver todos». Cifras tabulares a la derecha; la columna marcada como
// `barra` lleva una barra sutil detrás de la cifra; la columna `zona` se muestra como insignia de estado.
import Link from "next/link";
import { useMemo, useState } from "react";
import { num, ZONAS } from "@/lib/formato";
import type { Zona } from "@/lib/tipos";

export interface Columna {
  clave: string;
  titulo: string;
  numero?: boolean;
  decimales?: number;
  barra?: boolean;
  zona?: boolean;
}

type Fila = { [clave: string]: string | number | null | undefined; _href?: string };

interface Props {
  filas: Fila[];
  columnas: Columna[];
  titulo: string;
  orden: string;
  buscarEn?: string[];
  limite?: number;
  numerada?: boolean;
  textoInicial?: string;
}

const normal = (s: string) => s.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();
const PESO: Record<string, number> = { exito: 0, seguridad: 1, alerta: 2, epidemia: 3 };

export function Insignia({ zona, grande = false }: { zona: Zona; grande?: boolean }) {
  if (!zona) return <span className="fuente" style={{ margin: 0 }}>sin canal</span>;
  const z = ZONAS[zona];
  return <span className={`badge ${zona}${grande ? " grande" : ""}`}><span aria-hidden="true">{z.icono}</span>{z.texto}</span>;
}

export default function Tabla({ filas, columnas, titulo, orden: ordenInicial, buscarEn, limite = 10, numerada = false, textoInicial = "" }: Props) {
  const [orden, setOrden] = useState<{ clave: string; asc: boolean }>({ clave: ordenInicial, asc: false });
  const [texto, setTexto] = useState(textoInicial);
  const [todos, setTodos] = useState(false);

  const visibles = useMemo(() => {
    const q = normal(texto.trim());
    const filtradas = q && buscarEn ? filas.filter((f) => buscarEn.some((c) => normal(String(f[c] ?? "")).includes(q))) : filas;
    const esZona = columnas.find((c) => c.clave === orden.clave)?.zona;
    const valor = (f: Fila) => (esZona ? PESO[String(f[orden.clave])] ?? -1 : f[orden.clave]);
    return [...filtradas].sort((a, b) => {
      const va = valor(a), vb = valor(b);
      const r = typeof va === "number" && typeof vb === "number" ? va - vb : String(va ?? "").localeCompare(String(vb ?? ""), "es");
      return orden.asc ? r : -r;
    });
  }, [filas, texto, orden.clave, orden.asc, buscarEn, columnas]);

  const ordenar = (c: Columna) => {
    const asc = orden.clave === c.clave ? !orden.asc : !(c.numero || c.zona);
    setOrden({ clave: c.clave, asc });
  };

  const mostradas = todos || texto ? visibles : visibles.slice(0, limite);
  const colBarra = columnas.find((c) => c.barra)?.clave;
  const maxBarra = colBarra ? Math.max(...filas.map((f) => Number(f[colBarra] ?? 0)), 1) : 1;

  return (
    <div>
      {buscarEn && (
        <div className="acciones">
          <input className="campo" type="search" placeholder="Buscar distrito o provincia…" aria-label={`Buscar en ${titulo}`}
            value={texto} onChange={(e) => setTexto(e.target.value)} />
        </div>
      )}
      <div className="tabla-envoltura">
        <table>
          <caption className="oculto">{titulo}</caption>
          <thead>
            <tr>
              {columnas.map((c) => (
                <th key={c.clave} className={c.numero ? "n" : ""}
                  aria-sort={orden.clave === c.clave ? (orden.asc ? "ascending" : "descending") : "none"}>
                  <button type="button" onClick={() => ordenar(c)}>
                    {c.titulo}{orden.clave === c.clave ? (orden.asc ? " ↑" : " ↓") : ""}
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {mostradas.map((f, i) => (
              <tr key={`${f[columnas[0].clave]}-${i}`}>
                {columnas.map((c, j) => {
                  const v = f[c.clave];
                  if (c.zona) return <td key={c.clave}><Insignia zona={(v as Zona) ?? null} /></td>;
                  if (j === 0) {
                    return (
                      <td key={c.clave}>
                        {numerada && <span className="rank">{i + 1}.</span>}
                        {f._href ? <Link prefetch={false} href={f._href}>{String(v)}</Link> : String(v ?? "—")}
                      </td>
                    );
                  }
                  if (c.barra) {
                    return (
                      <td key={c.clave} className="n celda-barra">
                        <div className="fondo col-barra" style={{ width: `${(Number(v ?? 0) / maxBarra) * 100}%` }} aria-hidden="true" />
                        <span>{num(v as number | null, c.decimales ?? 0)}</span>
                      </td>
                    );
                  }
                  return <td key={c.clave} className={c.numero ? "n" : ""}>{c.numero ? num(v as number | null, c.decimales ?? 0) : String(v ?? "—")}</td>;
                })}
              </tr>
            ))}
            {!mostradas.length && <tr><td colSpan={columnas.length}>Sin resultados para «{texto}».</td></tr>}
          </tbody>
        </table>
      </div>
      {!texto && visibles.length > limite && (
        <p className="mas">
          {todos ? `Mostrando los ${visibles.length}` : `Mostrando ${limite} de ${visibles.length}`} ·{" "}
          <button type="button" onClick={() => setTodos(!todos)}>{todos ? "Ver menos ▴" : "Ver todos ▾"}</button>
        </p>
      )}
    </div>
  );
}
