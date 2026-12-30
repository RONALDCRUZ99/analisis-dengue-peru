"use client";
// Clima y casos alineados por semana (sin doble eje): 1) casos del departamento, 2) anomalía de temperatura,
// 3) anomalía de lluvia de la provincia elegida. Anomalía = diferencia con el promedio de esa misma semana en
// los otros años. La frase usa la correlación medida en el plan 2 (rezago_clima): asociación, no causa.
import { useState } from "react";
import Barras from "./Barras";
import type { DatosDepartamento } from "@/lib/tipos";
import { num } from "@/lib/formato";

interface Props {
  datos: DatosDepartamento;
  anio: number;
  mar?: { rezago: number; anomalia: number | null; semana: string } | null;
}

function fuerza(r: number | undefined): string {
  if (r == null) return "";
  if (r >= 0.3) return "moderada";
  if (r >= 0.2) return "débil";
  return "sin relación clara";
}

export default function ClimaCasos({ datos, anio, mar }: Props) {
  const provincias = datos.provincias.filter((p) => datos.clima[p.ubigeo]?.length);
  const [prov, setProv] = useState(provincias[0]?.ubigeo ?? "");
  const serie = datos.clima[prov] ?? [];
  if (!provincias.length) return <p className="fuente">Sin datos de clima para este departamento.</p>;

  const casosPorSemana = new Map(datos.semanal.map((s) => [s[0], s[1]]));
  const etiqueta = (a: number, se: number) => (a === anio ? `SE ${se}` : `SE ${se}-${String(a).slice(2)}`);
  const casos = serie.map(([a, se]) => ({ etiqueta: etiqueta(a, se), valor: a === anio ? (casosPorSemana.get(se) ?? null) : null }));
  const temp = serie.map(([a, se, t, , at]) => ({ etiqueta: etiqueta(a, se), valor: at, detalle: `Temperatura media ${num(t, 1)} °C` }));
  const lluvia = serie.map(([a, se, , ll, , al]) => ({ etiqueta: etiqueta(a, se), valor: al, detalle: `Lluvia ${num(ll, 1)} mm en la semana` }));

  const rz = datos.rezago_clima.filter((r) => r.ubigeo === prov);
  const rt = rz.find((r) => r.variable === "temp_media");
  const rl = rz.find((r) => r.variable === "lluvia_mm");
  const nombre = datos.provincias.find((p) => p.ubigeo === prov)?.nombre ?? "";
  const ultimas8 = serie.slice(-8).map((s) => s[4]).filter((v): v is number => v != null);
  const promedio8 = ultimas8.length ? ultimas8.reduce((a, b) => a + b, 0) / ultimas8.length : null;

  return (
    <div>
      <div className="acciones">
        <label htmlFor="prov-clima">Provincia:</label>
        <select id="prov-clima" className="boton" value={prov} onChange={(e) => setProv(e.target.value)}>
          {provincias.map((p) => <option key={p.ubigeo} value={p.ubigeo}>{p.nombre}</option>)}
        </select>
      </div>
      <p className="frase-clima">
        {promedio8 != null && (
          <>En las últimas 8 semanas, {nombre} estuvo en promedio <b>{num(Math.abs(promedio8), 1)} °C {promedio8 >= 0 ? "más cálida" : "más fría"}</b> de lo normal. </>
        )}
        {rt ? (
          <>En 2018–2025, cuando aquí hizo más calor de lo normal, los casos tendieron a subir: relación <b>{fuerza(rt.r)}</b> (r = {num(rt.r, 2)}).
            {rl && <> Con la lluvia: <b>{fuerza(rl.r)}</b> (r = {num(rl.r, 2)}, a {rl.rezago} semanas).</>}</>
        ) : (
          <>Esta provincia tuvo menos de 500 casos en 2018–2025: no alcanza para medir la relación con el clima.</>
        )}
        {mar && mar.anomalia != null && (
          <> <b>Señal del mar:</b> hace {mar.rezago} semanas ({mar.semana}) el mar frente al norte estaba {num(mar.anomalia, 1)} °C sobre lo normal; en esta región el mar caliente suele anticipar casos en unas {mar.rezago} semanas.</>
        )}
      </p>
      <h3>Casos por semana en {datos.nombre}</h3>
      <Barras datos={casos} titulo={`Casos por semana en ${datos.nombre}`} alto={130} marcasCada={4} />
      <h3>Temperatura: diferencia con lo normal (°C) · {nombre}</h3>
      <Barras datos={temp} titulo={`Anomalía de temperatura en ${nombre}`} unidad=" °C" decimales={1} alto={120}
        divergente colorPos="var(--calido)" colorNeg="var(--frio)" marcasCada={4} />
      <h3>Lluvia: diferencia con lo normal (mm por semana) · {nombre}</h3>
      <Barras datos={lluvia} titulo={`Anomalía de lluvia en ${nombre}`} unidad=" mm" decimales={1} alto={120}
        divergente colorPos="var(--frio)" colorNeg="var(--serie-2)" marcasCada={4} />
      <p className="fuente">
        Rojo = más cálido · azul = más frío o más lluvioso · naranja = más seco que el promedio de esa semana en otros años.
        Clima: NASA POWER (modelo, celdas de ~50 km), no estaciones. <b>Asociación, no causa.</b>
      </p>
    </div>
  );
}
