// Lectura de datos en tiempo de compilación (solo servidor): las páginas salen como HTML estático con las cifras.
import "server-only";
import { readFile } from "node:fs/promises";
import path from "node:path";
import type { DatosDepartamento, Resumen } from "./tipos";

const CARPETA = path.join(process.cwd(), "public", "datos");

export async function leerResumen(): Promise<Resumen> {
  return JSON.parse(await readFile(path.join(CARPETA, "resumen.json"), "utf8"));
}

export async function leerDepartamento(ubigeo: string): Promise<DatosDepartamento> {
  if (!/^\d{2}$/.test(ubigeo)) throw new Error(`ubigeo inválido: ${ubigeo}`);
  return JSON.parse(await readFile(path.join(CARPETA, "dep", `${ubigeo}.json`), "utf8"));
}

export async function leerIndiceDescargas(): Promise<{ corte: string; archivos: Record<string, number> }> {
  return JSON.parse(await readFile(path.join(CARPETA, "descargas", "indice.json"), "utf8"));
}
