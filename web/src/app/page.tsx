import Barras from "@/components/Barras";
import { Descargas, FranjaCorte, Indicadores, Perfil } from "@/components/Bloques";
import CurvaCanal from "@/components/CurvaCanal";
import Mapa from "@/components/Mapa";
import Tabla from "@/components/Tabla";
import { leerResumen } from "@/lib/datos";
import { fecha, num, ZONAS } from "@/lib/formato";

export default async function Inicio() {
  const r = await leerResumen();
  const s = r.resumen;
  const semanaFirme = r.semanal.find((x) => x[0] === r.ultima_firme);
  const mar = r.mar.slice(-52);
  const ultMar = mar[mar.length - 1];
  const anio = r.anio;

  const valores = Object.fromEntries(
    r.departamentos.map((d) => [
      d.ubigeo,
      {
        incidencia: d.incidencia,
        href: `/departamento/${d.ubigeo}/`,
        lineas: [
          `${num(d.casos)} casos · ${num(d.incidencia, 1)} por 100 000`,
          `${d.defunciones} fallecidos · letalidad ${num(d.letalidad, 2)} %`,
          `Graves: ${num(d.graves)}${d.zona ? ` · Canal: ${ZONAS[d.zona].icono} ${ZONAS[d.zona].texto}` : ""}`,
        ],
      },
    ]),
  );

  const filas = r.departamentos.map((d) => ({
    nombre: d.nombre, casos: d.casos, incidencia: d.incidencia, graves: d.graves, defunciones: d.defunciones,
    zona: d.zona ? `${ZONAS[d.zona].icono} ${ZONAS[d.zona].texto}` : "—", _href: `/departamento/${d.ubigeo}/`,
  }));

  const historico = [
    ...r.historico.map(([a, c]) => ({ etiqueta: String(a), valor: c, detalle: "año completo" })),
    { etiqueta: `${anio}*`, valor: s.casos, detalle: `hasta el ${fecha(r.corte)} (sala diaria)`, tenue: true },
  ];

  return (
    <>
      <FranjaCorte r={r} />
      <main id="contenido" className="contenedor">
        <h1 className="oculto">Dengue en el Perú, {anio}</h1>
        <Indicadores
          zona={r.zona}
          semana={r.ultima_firme}
          nota="Perú"
          kpis={[
            { titulo: `Casos ${anio}`, valor: num(s.casos), detalle: `${num(s.confirmados)} confirmados · ${num(s.probables)} probables` },
            { titulo: "Incidencia", valor: num(s.incidencia, 1), detalle: "casos por 100 000 habitantes" },
            { titulo: "Fallecidos", valor: num(s.defunciones), detalle: `${s.defunciones_relacionadas} relacionados · ${s.defunciones_en_investigacion} en investigación` },
            { titulo: "Letalidad", valor: `${num(s.letalidad, 2)} %`, detalle: "fallecidos / casos" },
            { titulo: `SE ${r.ultima_firme} (última completa)`, valor: num(semanaFirme?.[1]), detalle: "casos en la semana" },
          ]}
        />

        <div className="fila">
          <section className="panel" aria-labelledby="t-mapa">
            <h2 id="t-mapa">Mapa · incidencia por departamento, {anio}</h2>
            <p className="sub">Pase el mouse (o toque) para ver el resumen; clic para ver sus provincias y distritos.</p>
            <Mapa url="/datos/mapa/departamentos.json" objeto="departamentos" valores={valores}
              titulo={`Mapa del Perú por departamento, incidencia de dengue ${anio}`} />
            <p className="fuente">Fuente: CDC-MINSA, sala diaria (corte {fecha(r.corte)}). Población: INEI {anio}. Límites: IGN.</p>
          </section>
          <section className="panel" aria-labelledby="t-rank">
            <h2 id="t-rank">Departamentos</h2>
            <p className="sub">Ordene por cualquier columna. Es la misma información del mapa.</p>
            <Tabla filas={filas} titulo={`Casos de dengue por departamento, ${anio}`} ordenInicial="casos" limite={10}
              columnas={[
                { clave: "nombre", titulo: "Departamento" },
                { clave: "casos", titulo: "Casos", numero: true, barra: true },
                { clave: "incidencia", titulo: "x100 mil", numero: true, decimales: 1 },
                { clave: "defunciones", titulo: "Fallec.", numero: true },
                { clave: "zona", titulo: "Canal" },
              ]}
              descargas={{ csv: `/datos/descargas/dengue_${anio}_departamentos.csv`, xlsx: `/datos/descargas/dengue_${anio}_departamentos.xlsx` }} />
            <h3>Perfil de los casos {anio}</h3>
            <Perfil r={r} />
            <p className="fuente">Proporción de casos, no riesgo: falta la población por edad.</p>
          </section>
        </div>

        <div className="fila curva">
          <section className="panel" aria-labelledby="t-curva">
            <h2 id="t-curva">Casos por semana, {anio}, sobre el canal endémico</h2>
            <p className="sub">Las franjas muestran lo habitual de cada semana en años sin epidemia (método de cuartiles, OPS).
              {r.en_curso && <> La SE {r.en_curso.semana} está en curso ({num(r.en_curso.casos)} casos hasta el corte) y no se grafica.</>}</p>
            <CurvaCanal semanal={r.semanal} canal={r.canal} preliminares={r.preliminares}
              titulo={`Casos de dengue por semana epidemiológica en el Perú, ${anio}, sobre el canal endémico`} />
          </section>
          <section className="panel" aria-labelledby="t-mar">
            <h2 id="t-mar">Señal del mar · Niño costero</h2>
            <p className="sub">Diferencia de temperatura del mar frente a Piura y Tumbes (región Niño 1+2) con lo normal.</p>
            <Barras titulo="Anomalía semanal de la temperatura del mar, región Niño 1+2, últimas 52 semanas" unidad=" °C" decimales={1}
              divergente colorPos="var(--calido)" colorNeg="var(--frio)" alto={170} marcasCada={13}
              datos={mar.map(([a, se, t, an]) => ({ etiqueta: `SE ${se}-${String(a).slice(2)}`, valor: an, detalle: `Mar a ${num(t, 1)} °C` }))} />
            <p className="fuente">
              Última: <b>{ultMar[3] > 0 ? "+" : ""}{num(ultMar[3], 1)} °C</b> (SE {ultMar[1]}-{ultMar[0]}). En 2017 (+2,3 °C) y 2023 (+3,5 °C)
              el mar caliente precedió epidemias en la costa norte, unas 6 a 11 semanas después. <b>Es una señal, no un pronóstico.</b> Fuente: NOAA.
            </p>
          </section>
        </div>

        <section className="panel" aria-labelledby="t-hist">
          <h2 id="t-hist">Casos por año, 2000–{anio}</h2>
          <p className="sub">2017, 2023 y 2024 fueron años epidémicos. {anio}* va hasta el corte de la sala diaria.</p>
          <Barras titulo="Casos de dengue por año en el Perú" datos={historico} alto={200} marcasCada={3} />
        </section>

        <section className="panel" id="descargas" aria-labelledby="t-desc">
          <h2 id="t-desc">Descargas</h2>
          <p className="sub">Las tablas finales del tablero, en CSV (UTF-8) y Excel. Cada Excel incluye una hoja «Léeme» con fuentes, notas y licencias.</p>
          <Descargas anio={anio} />
        </section>
      </main>
    </>
  );
}
