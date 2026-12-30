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

const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "set", "oct", "nov", "dic"];
export function fechaCorta(iso: string): string {
  const [, m, d] = iso.split("-");
  return `${+d} ${MESES[+m - 1]}`;
}

export function kb(bytes: number | undefined): string {
  if (!bytes) return "";
  return bytes < 1024 * 1024 ? `${num(bytes / 1024)} KB` : `${num(bytes / 1024 / 1024, 1)} MB`;
}

export const ZONAS: Record<Exclude<Zona, null>, { texto: string; icono: string; ayuda: string }> = {
  exito: { texto: "Éxito", icono: "▼", ayuda: "por debajo de lo habitual (cuartil 1)" },
  seguridad: { texto: "Seguridad", icono: "■", ayuda: "dentro de lo habitual (cuartil 1 a mediana)" },
  alerta: { texto: "Alerta", icono: "●", ayuda: "sobre la mediana, aún bajo el cuartil 3" },
  epidemia: { texto: "Epidemia", icono: "▲", ayuda: "sobre el cuartil 3 de los años sin epidemia" },
};

/** Métricas del mapa: misma escala en todo el sitio. Rampa cálida r0 (bajo) → r4 (alto). */
export type Metrica = "incidencia" | "casos" | "defunciones" | "zona";

export const METRICAS: Record<Metrica, { titulo: string; corto: string; cortes: number[]; decimales: number }> = {
  incidencia: { titulo: "Incidencia por 100 000 habitantes", corto: "Incidencia x 100 mil", cortes: [100, 500, 1000, 2000], decimales: 1 },
  casos: { titulo: "Casos notificados", corto: "Casos", cortes: [500, 2000, 5000, 15000], decimales: 0 },
  defunciones: { titulo: "Fallecidos (relacionados + en investigación)", corto: "Fallecidos", cortes: [1, 10, 30, 80], decimales: 0 },
  zona: { titulo: "Canal endémico, última semana completa", corto: "Canal endémico", cortes: [], decimales: 0 },
};

export function etiquetasEscala(cortes: number[]): string[] {
  return [
    `< ${num(cortes[0])}`,
    ...cortes.slice(0, -1).map((c, i) => `${num(c)}–${num(cortes[i + 1] - 1)}`),
    `≥ ${num(cortes[cortes.length - 1])}`,
  ];
}

export function colorEscala(valor: number | null | undefined, cortes: number[]): string {
  if (valor == null) return "var(--r-nd)";
  const i = cortes.findIndex((c) => valor < c);
  return `var(--r${i === -1 ? cortes.length : i})`;
}

export function colorZona(z: Zona): string {
  return z ? `var(--epi-${z})` : "var(--r-nd)";
}
