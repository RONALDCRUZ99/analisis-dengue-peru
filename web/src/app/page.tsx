import Barras from "@/components/Barras";
import { Descargas, Kpis, Perfil } from "@/components/Bloques";
import CurvaCanal from "@/components/CurvaCanal";
import MapaRanking from "@/components/MapaRanking";
import { leerIndiceDescargas, leerResumen } from "@/lib/datos";
import { fecha, num } from "@/lib/formato";

const EPIDEMICOS = new Set([2017, 2023, 2024]);

export default async function Inicio() {
  const [r, indice] = await Promise.all([leerResumen(), leerIndiceDescargas()]);
  const s = r.resumen;
  const anio = r.anio;
  const mar = r.mar.slice(-52);
  const ultMar = mar[mar.length - 1];

  const historico = [
    ...r.historico.map(([a, c]) => ({ etiqueta: String(a), valor: c, detalle: EPIDEMICOS.has(a) ? "año epidémico" : "año completo", etiqueta_valor: EPIDEMICOS.has(a) })),
    { etiqueta: `${anio}*`, valor: s.casos, detalle: `en curso, hasta el ${fecha(r.corte)}`, tenue: true, etiqueta_valor: true },
  ];

  return (
    <main id="contenido" className="contenedor">
      <h1 className="oculto">Dengue en el Perú, {anio}: resumen</h1>
      <Kpis casos={s.casos} confirmados={s.confirmados} probables={s.probables} incidencia={s.incidencia}
        defunciones={s.defunciones} relacionadas={s.defunciones_relacionadas} investigacion={s.defunciones_en_investigacion}
        letalidad={s.letalidad} graves={s.graves} semanal={r.semanal} ultimaFirme={r.ultima_firme} zona={r.zona} anio={anio} />

      <div id="territorio">
        <MapaRanking
          regiones={r.departamentos.map((d) => ({ ...d, href: `/departamento/${d.ubigeo}/` }))}
          url="/datos/mapa/departamentos.json" objeto="departamentos"
          tituloMapa={`Mapa por departamento, ${anio}`}
          tituloTabla="Departamentos" subTabla="Clic en un nombre para ver provincias y distritos · se ordena con el mapa"
          nombreColumna="Departamento" metricas={["incidencia", "casos", "defunciones", "zona"]}
          descargas={{ csv: `/datos/descargas/dengue_${anio}_departamentos.csv`, xlsx: `/datos/descargas/dengue_${anio}_departamentos.xlsx` }}
          nota={<>Fuente: CDC-MINSA, sala diaria (corte {fecha(r.corte)}). Población INEI {anio}. Límites IGN.</>} />
      </div>

      <Perfil r={r} />

      <div className="grid-60" id="canal">
        <section className="card" aria-labelledby="t-curva">
          <h2 id="t-curva">Casos por semana {anio} sobre el canal endémico</h2>
          <p className="sub">
            Las franjas muestran lo habitual de cada semana en años sin epidemia (método de cuartiles, OPS).
            {r.en_curso && <> La SE {r.en_curso.semana} está en curso ({num(r.en_curso.casos)} casos hasta el corte) y no se grafica.</>}
          </p>
          <CurvaCanal semanal={r.semanal} canal={r.canal} preliminares={r.preliminares}
            titulo={`Casos de dengue por semana epidemiológica en el Perú, ${anio}, sobre el canal endémico`} />
        </section>
        <section className="card" aria-labelledby="t-mar">
          <h2 id="t-mar">Señal del mar · Niño costero</h2>
          <p className="sub">
            <span className="dato-grande rojo">{ultMar[3] > 0 ? "+" : ""}{num(ultMar[3], 1)} °C</span>{" "}
            sobre lo normal frente a Piura y Tumbes (región Niño 1+2), SE {ultMar[1]}-{ultMar[0]}. Máximo reciente:
            +{num(Math.max(...mar.map((m) => m[3])), 1)} °C, el más alto de la serie desde 2000.
          </p>
          <Barras titulo="Anomalía semanal de la temperatura del mar, región Niño 1+2, últimas 52 semanas" unidad=" °C" decimales={1}
            divergente colorPos="var(--calido)" colorNeg="var(--frio)" alto={200} marcasCada={13}
            referencias={[
              { valor: 3.5, texto: "+3,5 °C · antes de la epidemia de 2023", color: "var(--epi-alerta)" },
              { valor: 2.3, texto: "+2,3 °C · antes de la epidemia de 2017", color: "var(--epi-seguridad)" },
            ]}
            datos={mar.map(([a, se, t, an]) => ({ etiqueta: `SE ${se}-${String(a).slice(2)}`, valor: an, detalle: `Mar a ${num(t, 1)} °C` }))} />
          <p className="fuente">
            El mar caliente precedió las epidemias de la costa norte en 6 a 11 semanas. <b>Es una señal, no un pronóstico.</b> Fuente: NOAA.
          </p>
        </section>
      </div>

      <section className="card" aria-labelledby="t-hist">
        <h2 id="t-hist">Casos por año, 2000–{anio}</h2>
        <p className="sub">2017, 2023 y 2024 fueron años epidémicos. {anio}* (rayado) va hasta el corte de la sala diaria.</p>
        <Barras titulo="Casos de dengue por año en el Perú" datos={historico} alto={220} marcasCada={2} />
      </section>

      <section className="card" id="descargas" aria-labelledby="t-desc">
        <h2 id="t-desc">Descargas</h2>
        <p className="sub">Las tablas finales del tablero en CSV (UTF-8) y Excel. Cada Excel incluye una hoja «Léeme» con fuentes, notas y licencias.</p>
        <Descargas anio={anio} corte={indice.corte} archivos={indice.archivos} />
      </section>
    </main>
  );
}
