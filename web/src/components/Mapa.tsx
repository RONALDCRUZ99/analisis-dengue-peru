"use client";
// Mapa coroplético de incidencia (d3-geo sobre TopoJSON del IGN). Pasar el mouse o enfocar con teclado muestra el
// resumen; clic o Enter abre la región (si tiene enlace). En pantallas táctiles el primer toque muestra el resumen
// con un botón para abrirla. La tabla que acompaña al mapa es su equivalente accesible.
import { geoMercator, geoPath } from "d3-geo";
import { feature } from "topojson-client";
import type { Topology, GeometryCollection } from "topojson-specification";
import type { Feature, FeatureCollection, Geometry } from "geojson";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import { claseIncidencia, ETIQUETAS_INCIDENCIA } from "@/lib/formato";

export interface ValorRegion {
  incidencia: number | null;
  lineas: string[];
  href?: string;
}

interface Props {
  url: string;
  objeto: string;
  valores: Record<string, ValorRegion>;
  titulo: string;
  etiquetas?: boolean;
  alto?: number;
}

type Region = Feature<Geometry, { ubigeo: string; nombre: string }>;

export default function Mapa({ url, objeto, valores, titulo, etiquetas = false, alto = 620 }: Props) {
  const [regiones, setRegiones] = useState<Region[] | null>(null);
  const [error, setError] = useState(false);
  const [activo, setActivo] = useState<{ ub: string; x: number; y: number; w: number; fijo: boolean } | null>(null);
  const caja = useRef<HTMLDivElement>(null);
  const router = useRouter();
  const ancho = 560;

  useEffect(() => {
    let vigente = true;
    fetch(url)
      .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
      .then((t: Topology) => {
        const fc = feature(t, t.objects[objeto] as GeometryCollection) as unknown as FeatureCollection<Geometry, Region["properties"]>;
        if (vigente) setRegiones(fc.features as Region[]);
      })
      .catch(() => vigente && setError(true));
    return () => {
      vigente = false;
    };
  }, [url, objeto]);

  const { rutas, centros } = useMemo(() => {
    if (!regiones) return { rutas: [], centros: [] };
    const proyeccion = geoMercator().fitSize([ancho, alto], { type: "FeatureCollection", features: regiones });
    const generador = geoPath(proyeccion);
    return {
      rutas: regiones.map((r) => ({ ub: r.properties.ubigeo, nombre: r.properties.nombre, d: generador(r) ?? "" })),
      centros: regiones.map((r) => ({ ub: r.properties.ubigeo, nombre: r.properties.nombre, c: generador.centroid(r) })),
    };
  }, [regiones, alto]);

  const posicion = (e: { clientX: number; clientY: number }) => {
    const b = caja.current?.getBoundingClientRect();
    return b ? { x: e.clientX - b.left, y: e.clientY - b.top, w: b.width } : { x: 0, y: 0, w: ancho };
  };

  const info = activo ? valores[activo.ub] : null;
  const nombreActivo = activo ? rutas.find((r) => r.ub === activo.ub)?.nombre : "";

  return (
    <div className="mapa" ref={caja} onPointerLeave={() => activo && !activo.fijo && setActivo(null)}>
      {error && <p className="fuente">No se pudo cargar el mapa. Los mismos datos están en la tabla.</p>}
      {!regiones && !error && <div style={{ aspectRatio: `${ancho} / ${alto}` }} aria-hidden="true" />}
      {regiones && (
        <svg viewBox={`0 0 ${ancho} ${alto}`} role="group" aria-label={titulo}>
          {rutas.map((r) => {
            const v = valores[r.ub];
            const ir = () => v?.href && router.push(v.href);
            return (
              <path
                key={r.ub}
                d={r.d}
                className={`inc-${claseIncidencia(v?.incidencia)}`}
                data-activo={activo?.ub === r.ub}
                tabIndex={0}
                role={v?.href ? "link" : "img"}
                aria-label={`${r.nombre}: ${v?.lineas.join(". ") ?? "sin datos"}`}
                onPointerMove={(e) => e.pointerType !== "touch" && setActivo({ ub: r.ub, ...posicion(e), fijo: false })}
                onClick={(e) => {
                  if ((e.nativeEvent as PointerEvent).pointerType === "touch" && activo?.ub !== r.ub) {
                    setActivo({ ub: r.ub, ...posicion(e), fijo: true });
                    return;
                  }
                  ir();
                }}
                onFocus={(e) => {
                  const b = (e.target as SVGPathElement).getBoundingClientRect();
                  const c = caja.current?.getBoundingClientRect();
                  if (c) setActivo({ ub: r.ub, x: b.left - c.left + b.width / 2, y: b.top - c.top + b.height / 2, w: c.width, fijo: false });
                }}
                onBlur={() => setActivo(null)}
                onKeyDown={(e) => e.key === "Enter" && ir()}
              />
            );
          })}
          {etiquetas &&
            centros.map((c) => (
              <text key={c.ub} x={c.c[0]} y={c.c[1]} className="etiqueta-mapa">
                {c.nombre}
              </text>
            ))}
        </svg>
      )}
      {activo && info && (
        <div
          className={`tooltip${activo.fijo ? " fijo" : ""}`}
          style={{ left: Math.min(Math.max(activo.x + 14, 0), activo.w - 230), top: activo.y + 14 }}
          role="status"
        >
          <b>{nombreActivo}</b>
          {info.lineas.map((l) => (
            <div key={l}>{l}</div>
          ))}
          {info.href &&
            (activo.fijo ? (
              <Link prefetch={false} className="boton" href={info.href} style={{ marginTop: 6 }}>
                Ver {nombreActivo} →
              </Link>
            ) : (
              <div className="ayuda">Clic para ver el detalle →</div>
            ))}
        </div>
      )}
      <div className="leyenda" aria-hidden="true">
        <span className="titulo">Incidencia por 100 000 habitantes</span>
        {ETIQUETAS_INCIDENCIA.map((e, i) => (
          <span key={e}>
            <i className={`inc-${i}`} style={{ background: `var(--inc-${i})` }} />
            {e}
          </span>
        ))}
        <span>
          <i style={{ background: "var(--inc-nd)" }} />
          sin casos
        </span>
      </div>
    </div>
  );
}
