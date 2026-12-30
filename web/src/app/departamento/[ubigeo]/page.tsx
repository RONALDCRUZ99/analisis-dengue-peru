import type { Metadata } from "next";
import Link from "next/link";
import { FranjaCorte, Indicadores } from "@/components/Bloques";
import ClimaCasos from "@/components/ClimaCasos";
import CurvaCanal from "@/components/CurvaCanal";
import Mapa from "@/components/Mapa";
import Tabla from "@/components/Tabla";
import Barras from "@/components/Barras";
import { leerDepartamento, leerResumen } from "@/lib/datos";
import { fecha, num } from "@/lib/formato";

export const dynamicParams = false;

export async function generateStaticParams() {
  const r = await leerResumen();
  return r.departamentos.map((d) => ({ ubigeo: d.ubigeo }));
}

export async function generateMetadata({ params }: PageProps<"/departamento/[ubigeo]">): Promise<Metadata> {
  const { ubigeo } = await params;
  const d = await leerDepartamento(ubigeo);
  return {
    title: `${d.nombre}`,
    description: `Dengue en ${d.nombre}: ${num(d.resumen.casos)} casos y ${d.resumen.defunciones} fallecidos; provincias, distritos, canal endémico y clima.`,
  };
}

export default async function PaginaDepartamento({ params }: PageProps<"/departamento/[ubigeo]">) {
  const { ubigeo } = await params;
  const [r, d] = await Promise.all([leerResumen(), leerDepartamento(ubigeo)]);
  const s = d.resumen;
  const anio = r.anio;
  const e = d.estacionalidad;

  // Señal del mar para la costa norte: anomalía de hace «rezago» semanas (rezago medido en el plan 2).
  const rn = r.rezago_nino.find((x) => x.ubigeo === ubigeo);
  const marPasado = rn ? r.mar[r.mar.length - 1 - rn.rezago] : null;
  const mar = rn && marPasado ? { rezago: rn.rezago, anomalia: marPasado[3], semana: `SE ${marPasado[1]}-${marPasado[0]}` } : null;

  const valores = Object.fromEntries(
    d.provincias.map((p) => [
      p.ubigeo,
      {
        incidencia: p.incidencia,
        lineas: [`${num(p.casos)} casos · ${num(p.incidencia, 1)} por 100 000`, `Graves: ${num(p.graves)} · fallecidos: ${p.defunciones}`],
      },
    ]),
  );

  const distritos = d.distritos.map((x) => ({
    distrito: x.distrito, provincia: x.provincia, casos: x.casos, incidencia: x.incidencia,
    graves: x.graves, defunciones: x.defunciones, letalidad: x.letalidad,
  }));
  const historico = d.historico.map(([a, c, g]) => ({ etiqueta: String(a), valor: c, detalle: `${num(g)} graves` }));
  historico.push({ etiqueta: `${anio}*`, valor: s.casos, detalle: `hasta el ${fecha(r.corte)}` });

  return (
    <>
      <FranjaCorte r={r} />
      <main id="contenido" className="contenedor">
        <nav className="migas" aria-label="Ruta">
          <Link prefetch={false} href="/">Perú</Link> <span aria-hidden="true">›</span> <h1 style={{ fontSize: 20 }}>{d.nombre}</h1>
          <Link prefetch={false} className="boton" href="/">← Volver al Perú</Link>
        </nav>

        <Indicadores
          zona={s.zona}
          semana={r.ultima_firme}
          nota="frente a sus años base"
          kpis={[
            { titulo: `Casos ${anio}`, valor: num(s.casos), detalle: `${num(s.confirmados)} confirmados · ${num(s.probables)} probables` },
            { titulo: "Incidencia", valor: num(s.incidencia, 1), detalle: "por 100 000 habitantes" },
            { titulo: "Fallecidos", valor: num(s.defunciones), detalle: `${s.defunciones_relacionadas} relacionados · ${s.defunciones_en_investigacion} en investigación` },
            { titulo: "Letalidad", valor: `${num(s.letalidad, 2)} %`, detalle: "fallecidos / casos" },
            { titulo: "Graves", valor: num(s.graves), detalle: "dengue grave" },
          ]}
        />

        {e && (
          <p className="texto-temporada">
            <b>Temporada típica:</b> en {d.nombre} el dengue suele ir de la <b>SE {e.se_inicio}</b> a la <b>SE {e.se_fin}</b>, con
            pico en la <b>SE {e.se_pico}</b> ({e.anios} años analizados, 10 % y 90 % de los casos del año).
          </p>
        )}

        <div className="fila">
          <section className="panel" aria-labelledby="t-prov">
            <h2 id="t-prov">Provincias · incidencia {anio}</h2>
            <p className="sub">Pase el mouse o toque una provincia para ver su resumen.</p>
            <Mapa url={`/datos/mapa/provincias/${ubigeo}.json`} objeto={ubigeo} valores={valores} etiquetas alto={520}
              titulo={`Mapa de ${d.nombre} por provincia, incidencia de dengue ${anio}`} />
            <Tabla filas={d.provincias.map((p) => ({ nombre: p.nombre, casos: p.casos, incidencia: p.incidencia, graves: p.graves, defunciones: p.defunciones }))}
              titulo={`Provincias de ${d.nombre}`} ordenInicial="casos" limite={8}
              columnas={[
                { clave: "nombre", titulo: "Provincia" },
                { clave: "casos", titulo: "Casos", numero: true },
                { clave: "incidencia", titulo: "x100 mil", numero: true, decimales: 1 },
                { clave: "graves", titulo: "Graves", numero: true },
                { clave: "defunciones", titulo: "Fallec.", numero: true },
              ]} />
          </section>
          <section className="panel" aria-labelledby="t-curva">
            <h2 id="t-curva">Casos por semana, {anio}, sobre su canal endémico</h2>
            <p className="sub">Lo habitual de cada semana en {d.nombre}, en años sin epidemia.</p>
            {d.canal.length ? (
              <CurvaCanal semanal={d.semanal} canal={d.canal} preliminares={r.preliminares}
                titulo={`Casos de dengue por semana en ${d.nombre}, ${anio}, sobre el canal endémico`} />
            ) : (
              <>
                <p className="fuente">Sin canal endémico: pocos años con casos para definir lo habitual.</p>
                <Barras titulo={`Casos por semana en ${d.nombre}`} datos={d.semanal.map((x) => ({ etiqueta: `SE ${x[0]}`, valor: x[1] }))} alto={200} />
              </>
            )}
            <h3>Casos por año</h3>
            <Barras titulo={`Casos de dengue por año en ${d.nombre}`} datos={historico} alto={150} marcasCada={5} />
          </section>
        </div>

        <section className="panel" aria-labelledby="t-clima">
          <h2 id="t-clima">Clima y casos</h2>
          <p className="sub">Semana a semana: casos del departamento y cuánto se apartaron la temperatura y la lluvia de lo normal.</p>
          <ClimaCasos datos={d} anio={anio} mar={mar} />
        </section>

        <section className="panel" aria-labelledby="t-dis">
          <h2 id="t-dis">Distritos de {d.nombre} ({d.distritos.length} con casos en {anio})</h2>
          <p className="sub">Busque su distrito. Incidencia con población INEI {anio}.</p>
          <Tabla filas={distritos} titulo={`Distritos de ${d.nombre}`} ordenInicial="casos" buscarEn={["distrito", "provincia"]} limite={15}
            columnas={[
              { clave: "distrito", titulo: "Distrito" },
              { clave: "provincia", titulo: "Provincia" },
              { clave: "casos", titulo: "Casos", numero: true },
              { clave: "incidencia", titulo: "x100 mil", numero: true, decimales: 1 },
              { clave: "graves", titulo: "Graves", numero: true },
              { clave: "defunciones", titulo: "Fallec.", numero: true },
              { clave: "letalidad", titulo: "Letalidad %", numero: true, decimales: 2 },
            ]}
            descargas={{ csv: `/datos/descargas/dengue_${anio}_distritos.csv`, xlsx: `/datos/descargas/dengue_${anio}_distritos.xlsx` }} />
          <p className="fuente">Las descargas incluyen los distritos de todo el Perú. Fuente: CDC-MINSA, sala diaria (corte {fecha(r.corte)}).</p>
        </section>
      </main>
    </>
  );
}
