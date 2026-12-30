import type { Zona } from "./tipos";

/** Formato peruano de la documentación: miles con espacio fino, decimales con coma (170 988; 1 396,6). */
export function num(n: number | null | undefined, decimales = 0): string {
  if (n == null || Number.isNaN(n)) return "—";
  return n
    .toLocaleString("en-US", { minimumFractionDigits: decimales, maximumFractionDigits: decimales })
    .replaceAll(",", " ")
    .replace(".", ",");
}

export function fecha(iso: string): string {
  const [a, m, d] = iso.split("-");
  return `${d}-${m}-${a}`;
}

export const ZONAS: Record<Exclude<Zona, null>, { texto: string; icono: string; ayuda: string }> = {
  exito: { texto: "Éxito", icono: "▼", ayuda: "por debajo de lo habitual (cuartil 1)" },
  seguridad: { texto: "Seguridad", icono: "■", ayuda: "dentro de lo habitual (entre cuartil 1 y mediana)" },
  alerta: { texto: "Alerta", icono: "●", ayuda: "por encima de la mediana, aún bajo el cuartil 3" },
  epidemia: { texto: "Epidemia", icono: "▲", ayuda: "por encima del cuartil 3 de los años no epidémicos" },
};

/** Clases de incidencia por 100 000 hab. para el mapa (misma escala en todo el sitio). */
export const CORTES_INCIDENCIA = [100, 500, 1000, 2000];
export const ETIQUETAS_INCIDENCIA = ["< 100", "100–499", "500–999", "1 000–1 999", "≥ 2 000"];

export function claseIncidencia(inc: number | null | undefined): number {
  if (inc == null) return -1;
  const i = CORTES_INCIDENCIA.findIndex((c) => inc < c);
  return i === -1 ? CORTES_INCIDENCIA.length : i;
}
