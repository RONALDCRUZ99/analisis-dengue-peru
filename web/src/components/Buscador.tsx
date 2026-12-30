"use client";
// Buscador de departamento o distrito. El índice (~50 KB) se descarga solo al enfocar el campo.
// Un distrito lleva a su departamento con el filtro de la tabla ya puesto (?q=).
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import { num } from "@/lib/formato";

interface Entrada {
  n: string;
  d: string;
  c: number;
  t: "dep" | "dis";
  p?: string;
  dn?: string;
}

const normal = (s: string) => s.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();

export default function Buscador() {
  const [indice, setIndice] = useState<Entrada[] | null>(null);
  const [texto, setTexto] = useState("");
  const [abierto, setAbierto] = useState(false);
  const [sel, setSel] = useState(0);
  const router = useRouter();
  const caja = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const atajo = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        caja.current?.focus();
      }
    };
    window.addEventListener("keydown", atajo);
    return () => window.removeEventListener("keydown", atajo);
  }, []);

  const cargar = () => {
    if (!indice) fetch("/datos/buscar.json").then((r) => r.json()).then(setIndice).catch(() => setIndice([]));
  };

  const resultados = useMemo(() => {
    const q = normal(texto.trim());
    if (!q || !indice) return [];
    return indice
      .filter((e) => normal(e.n).includes(q))
      .sort((a, b) => (normal(a.n).startsWith(q) ? 0 : 1) - (normal(b.n).startsWith(q) ? 0 : 1) || (a.t === "dep" ? 0 : 1) - (b.t === "dep" ? 0 : 1) || b.c - a.c)
      .slice(0, 8);
  }, [texto, indice]);

  const href = (e: Entrada) => (e.t === "dep" ? `/departamento/${e.d}/` : `/departamento/${e.d}/?q=${encodeURIComponent(e.n)}#distritos`);
  const ir = (e: Entrada) => {
    setAbierto(false);
    setTexto("");
    router.push(href(e));
  };

  return (
    <div className="buscar" role="search">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
        <circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" />
      </svg>
      <input
        ref={caja}
        type="search"
        placeholder="Buscar departamento o distrito…  (Ctrl K)"
        aria-label="Buscar departamento o distrito"
        role="combobox"
        aria-expanded={abierto && resultados.length > 0}
        aria-controls="resultados-busqueda"
        value={texto}
        onFocus={() => { cargar(); setAbierto(true); }}
        onBlur={() => setTimeout(() => setAbierto(false), 150)}
        onChange={(e) => { setTexto(e.target.value); setSel(0); setAbierto(true); }}
        onKeyDown={(e) => {
          if (e.key === "ArrowDown") { e.preventDefault(); setSel((s) => Math.min(s + 1, resultados.length - 1)); }
          if (e.key === "ArrowUp") { e.preventDefault(); setSel((s) => Math.max(s - 1, 0)); }
          if (e.key === "Enter" && resultados[sel]) ir(resultados[sel]);
          if (e.key === "Escape") setAbierto(false);
        }}
      />
      {abierto && resultados.length > 0 && (
        <ul className="resultados" id="resultados-busqueda" role="listbox">
          {resultados.map((e, i) => (
            <li key={`${e.t}-${e.d}-${e.n}-${e.p}`} role="option" aria-selected={i === sel}>
              <a href={href(e)} data-sel={i === sel} onMouseDown={(ev) => { ev.preventDefault(); ir(e); }}>
                <span>{e.n} <small>{e.t === "dep" ? "departamento" : `${e.p}, ${e.dn}`}</small></span>
                <small>{num(e.c)} casos</small>
              </a>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
