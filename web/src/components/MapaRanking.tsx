"use client";
// Mapa + ranking sincronizados: el control segmentado (Incidencia · Casos · Fallecidos · Canal) cambia el color
// del mapa y el orden de la tabla. Rampa cálida para magnitudes; colores de estado (con ícono) para el canal.
import { useState, type ReactNode } from "react";
import Mapa from "./Mapa";
import Tabla, { Insignia, type Columna } from "./Tabla";
import { colorEscala, colorZona, etiquetasEscala, METRICAS, num, ZONAS, type Metrica } from "@/lib/formato";
import type { Zona } from "@/lib/tipos";

export interface RegionDatos {
  ubigeo: string;
  nombre: string;
  casos: number;
  incidencia: number | null;
  defunciones: number;
  graves: number;
  letalidad?: number | null;
  zona?: Zona;
  href?: string;
}

interface Props {
  regiones: RegionDatos[];
  url: string;
  objeto: string;
  tituloMapa: string;
  tituloTabla: string;
  subTabla: string;
  nombreColumna: string;
  metricas: Metrica[];
  descargas?: { csv: string; xlsx: string };
  etiquetas?: boolean;
  alto?: number;
  nota?: ReactNode;
  limite?: number;
}

export default function MapaRanking({
  regiones, url, objeto, tituloMapa, tituloTabla, subTabla, nombreColumna, metricas, descargas, etiquetas, alto, nota, limite = 10,
}: Props) {
  const [metrica, setMetrica] = useState<Metrica>("incidencia");
  const m = METRICAS[metrica];

  const valores = Object.fromEntries(
    regiones.map((r) => [
      r.ubigeo,
      {
        color: metrica === "zona" ? colorZona(r.zona ?? null) : colorEscala(r[metrica] as number | null, m.cortes),
        href: r.href,
        lineas: [
          `${num(r.casos)} casos · ${r.defunciones} fallecidos`,
          `Incidencia: ${num(r.incidencia, 1)} por 100 000`,
          <>Graves: {num(r.graves)}{r.zona !== undefined && <> · Canal: <Insignia zona={r.zona ?? null} /></>}</>,
        ],
      },
    ]),
  );

  const leyenda = metrica === "zona"
    ? (Object.keys(ZONAS) as Exclude<Zona, null>[]).map((z) => ({ color: colorZona(z), texto: `${ZONAS[z].icono} ${ZONAS[z].texto}` }))
        .concat({ color: "var(--r-nd)", texto: "sin canal" })
    : etiquetasEscala(m.cortes).map((t, i) => ({ color: `var(--r${i})`, texto: t })).concat({ color: "var(--r-nd)", texto: "sin datos" });

  const columnas: Columna[] = [
    { clave: "nombre", titulo: nombreColumna },
    { clave: "casos", titulo: "Casos", numero: true, barra: metrica === "casos" },
    { clave: "incidencia", titulo: "x100 mil", numero: true, decimales: 1, barra: metrica === "incidencia" },
    { clave: "defunciones", titulo: "Fallec.", numero: true, barra: metrica === "defunciones" },
    ...(metricas.includes("zona") ? [{ clave: "zona", titulo: "Canal", zona: true }] : [{ clave: "graves", titulo: "Graves", numero: true }]),
  ];
  const filas = regiones.map((r) => ({
    nombre: r.nombre, casos: r.casos, incidencia: r.incidencia, defunciones: r.defunciones, graves: r.graves,
    zona: r.zona ?? null, _href: r.href,
  }));

  return (
    <div className="grid-2">
      <section className="card" aria-labelledby="t-mapa">
        <div className="cab-card">
          <h2 id="t-mapa">{tituloMapa}</h2>
        </div>
        <div className="segmentado" role="group" aria-label="Qué muestra el mapa">
          {metricas.map((k) => (
            <button key={k} type="button" className="pill chica" aria-pressed={metrica === k} onClick={() => setMetrica(k)}>
              {METRICAS[k].corto}
            </button>
          ))}
        </div>
        <Mapa url={url} objeto={objeto} valores={valores} titulo={`${tituloMapa}: ${m.titulo}`} leyenda={leyenda}
          tituloLeyenda={m.titulo} etiquetas={etiquetas} alto={alto} nota={nota} />
      </section>
      <section className="card" aria-labelledby="t-rank">
        <div className="cab-card">
          <div>
            <h2 id="t-rank">{tituloTabla}</h2>
            <p className="sub" style={{ margin: 0 }}>{subTabla}</p>
          </div>
          {descargas && (
            <div className="acciones" style={{ margin: 0 }}>
              <a className="boton" href={descargas.csv} download>↓ CSV</a>
              <a className="boton" href={descargas.xlsx} download>↓ Excel</a>
            </div>
          )}
        </div>
        {/* key: al cambiar la métrica la tabla se reordena por ella */}
        <Tabla key={metrica} filas={filas} columnas={columnas} titulo={tituloTabla} numerada limite={limite} orden={metrica} />
      </section>
    </div>
  );
}
