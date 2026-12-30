"use client";
// Tabla de distritos. Si se llega desde el buscador (?q=distrito), el filtro ya viene puesto.
import { useSyncExternalStore } from "react";
import Tabla from "./Tabla";
import type { Distrito } from "@/lib/tipos";

const sinSuscripcion = () => () => {};

export default function Distritos({ distritos, nombre }: { distritos: Distrito[]; nombre: string }) {
  const q = useSyncExternalStore(sinSuscripcion, () => new URLSearchParams(window.location.search).get("q") ?? "", () => "");
  const filas = distritos.map((x) => ({
    distrito: x.distrito, provincia: x.provincia, casos: x.casos, incidencia: x.incidencia,
    graves: x.graves, defunciones: x.defunciones, letalidad: x.letalidad,
  }));
  return (
    <Tabla key={q} filas={filas} titulo={`Distritos de ${nombre}`} orden="casos" buscarEn={["distrito", "provincia"]} limite={15} textoInicial={q}
      columnas={[
        { clave: "distrito", titulo: "Distrito" },
        { clave: "provincia", titulo: "Provincia" },
        { clave: "casos", titulo: "Casos", numero: true, barra: true },
        { clave: "incidencia", titulo: "x100 mil", numero: true, decimales: 1 },
        { clave: "graves", titulo: "Graves", numero: true },
        { clave: "defunciones", titulo: "Fallec.", numero: true },
        { clave: "letalidad", titulo: "Letalidad %", numero: true, decimales: 2 },
      ]} />
  );
}
