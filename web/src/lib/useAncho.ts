"use client";
// Ancho real del contenedor: los gráficos se dibujan en píxeles reales para que el texto mantenga su tamaño
// (si el SVG se estira, las etiquetas crecen o se achican con él).
import { useEffect, useRef, useState } from "react";

export function useAncho<T extends HTMLElement>(inicial = 720) {
  const ref = useRef<T>(null);
  const [ancho, setAncho] = useState(inicial);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const medir = () => setAncho(Math.max(240, Math.round(el.clientWidth)));
    medir();
    const obs = new ResizeObserver(medir);
    obs.observe(el);
    return () => obs.disconnect();
  }, []);
  return [ref, ancho] as const;
}
