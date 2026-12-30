"use client";
// Tabla ordenable con buscador opcional y «ver todos». Los números usan cifras tabulares alineadas a la derecha.
import Link from "next/link";
import { useMemo, useState } from "react";
import { num } from "@/lib/formato";

export interface Columna {
  clave: string;
  titulo: string;
  numero?: boolean;
  decimales?: number;
  barra?: boolean;
}

type Fila = Record<string, string | number | null> & { _href?: string };

interface Props {
  filas: Fila[];
  columnas: Columna[];
  titulo: string;
  ordenInicial: string;
  buscarEn?: string[];
  limite?: number;
  descargas?: { csv: string; xlsx: string };
}

const normal = (s: string) => s.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();

export default function Tabla({ filas, columnas, titulo, ordenInicial, buscarEn, limite = 10, descargas }: Props) {
  const [orden, setOrden] = useState<{ clave: string; asc: boolean }>({ clave: ordenInicial, asc: false });
  const [texto, setTexto] = useState("");
  const [todos, setTodos] = useState(false);

  const visibles = useMemo(() => {
    const q = normal(texto.trim());
    const filtradas = q && buscarEn ? filas.filter((f) => buscarEn.some((c) => normal(String(f[c] ?? "")).includes(q))) : filas;
    return [...filtradas].sort((a, b) => {
      const va = a[orden.clave], vb = b[orden.clave];
      const r = typeof va === "number" && typeof vb === "number" ? va - vb : String(va ?? "").localeCompare(String(vb ?? ""), "es");
      return orden.asc ? r : -r;
    });
  }, [filas, texto, orden, buscarEn]);

  const mostradas = todos || texto ? visibles : visibles.slice(0, limite);
  const maxBarra = Math.max(...filas.map((f) => Number(f[columnas.find((c) => c.barra)?.clave ?? ""] ?? 0)), 1);
  const primera = columnas[0].clave;

  return (
    <div>
      {(buscarEn || descargas) && (
        <div className="acciones">
          {buscarEn && (
            <input className="buscador" type="search" placeholder="Buscar…" aria-label={`Buscar en ${titulo}`}
              value={texto} onChange={(e) => setTexto(e.target.value)} />
          )}
          {descargas && (
            <>
              <a className="boton" href={descargas.csv} download>Descargar CSV</a>
              <a className="boton" href={descargas.xlsx} download>Descargar Excel</a>
            </>
          )}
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
                  <button type="button" onClick={() => setOrden({ clave: c.clave, asc: orden.clave === c.clave ? !orden.asc : !c.numero })}>
                    {c.titulo}{orden.clave === c.clave ? (orden.asc ? " ▲" : " ▼") : ""}
                  </button>
                </th>
              ))}
              {columnas.some((c) => c.barra) && <th className="col-barra" aria-hidden="true" style={{ width: "22%" }} />}
            </tr>
          </thead>
          <tbody>
            {mostradas.map((f, i) => (
              <tr key={`${f[primera]}-${i}`}>
                {columnas.map((c, j) => (
                  <td key={c.clave} className={c.numero ? "n" : ""}>
                    {j === 0 && f._href ? <Link prefetch={false} href={f._href}>{String(f[c.clave])}</Link>
                      : c.numero ? num(f[c.clave] as number | null, c.decimales ?? 0) : String(f[c.clave] ?? "—")}
                  </td>
                ))}
                {columnas.some((c) => c.barra) && (
                  <td className="col-barra" aria-hidden="true">
                    <div className="barra" style={{ width: `${(Number(f[columnas.find((c) => c.barra)!.clave] ?? 0) / maxBarra) * 100}%` }} />
                  </td>
                )}
              </tr>
            ))}
            {!mostradas.length && <tr><td colSpan={columnas.length}>Sin resultados para «{texto}».</td></tr>}
          </tbody>
        </table>
      </div>
      {!texto && visibles.length > limite && (
        <p className="fuente">
          {todos ? `Mostrando los ${visibles.length}.` : `Mostrando ${limite} de ${visibles.length}.`}{" "}
          <button type="button" className="boton" onClick={() => setTodos(!todos)}>{todos ? "Ver menos" : "Ver todos"}</button>
        </p>
      )}
    </div>
  );
}
