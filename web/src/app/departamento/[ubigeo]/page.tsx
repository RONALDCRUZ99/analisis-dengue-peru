import type { Metadata } from "next";
import Link from "next/link";
import Barras from "@/components/Barras";
import { Kpis } from "@/components/Bloques";
import ClimaCasos from "@/components/ClimaCasos";
import CurvaCanal from "@/components/CurvaCanal";
import Distritos from "@/components/Distritos";
import MapaRanking from "@/components/MapaRanking";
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
    title: d.nombre,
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

  const historico = d.historico.map(([a, c, g]) => ({ etiqueta: String(a), valor: c, detalle: `${num(g)} graves` }));
  historico.push({ etiqueta: `${anio}*`, valor: s.casos, detalle: `en curso, hasta el ${fecha(r.corte)}`, tenue: true } as (typeof historico)[number]);

  return (
    <main id="contenido" className="contenedor">
      <nav className="migas" aria-label="Ruta">
        <Link prefetch={false} href="/">Perú</Link> <span aria-hidden="true">›</span>
        <h1>{d.nombre}</h1>
        <Link prefetch={false} className="boton" href="/#territorio" style={{ marginLeft: "auto" }}>← Volver al mapa del Perú</Link>
      </nav>

      <Kpis casos={s.casos} confirmados={s.confirmados} probables={s.probables} incidencia={s.incidencia}
        defunciones={s.defunciones} relacionadas={s.defunciones_relacionadas} investigacion={s.defunciones_en_investigacion}
        letalidad={s.letalidad} graves={s.graves} semanal={d.semanal} ultimaFirme={r.ultima_firme} zona={s.zona} anio={anio}
        incidenciaPeru={r.resumen.incidencia} />

      {e && (
        <section className="card">
          <p className="texto-temporada">
            <b>Temporada típica:</b> en {d.nombre} el dengue suele ir de la <b>SE {e.se_inicio}</b> a la <b>SE {e.se_fin}</b>, con
            pico en la <b>SE {e.se_pico}</b> ({e.anios} años analizados; semanas en que se acumula el 10 % y el 90 % de los casos del año).
          </p>
        </section>
      )}

      <MapaRanking
        regiones={d.provincias.map((p) => ({ ...p }))}
        url={`/datos/mapa/provincias/${ubigeo}.json`} objeto={ubigeo}
        tituloMapa={`Provincias de ${d.nombre}, ${anio}`}
        tituloTabla="Provincias" subTabla="Se ordena con el mapa · los distritos están más abajo"
        nombreColumna="Provincia" metricas={["incidencia", "casos", "defunciones"]} etiquetas alto={500} limite={15}
        nota={<>Fuente: CDC-MINSA, sala diaria (corte {fecha(r.corte)}). Población INEI {anio}.</>} />

      <div className="grid-60">
        <section className="card" aria-labelledby="t-curva">
          <h2 id="t-curva">Casos por semana {anio} sobre su canal endémico</h2>
          <p className="sub">Lo habitual de cada semana en {d.nombre}, en años sin epidemia.</p>
          {d.canal.length ? (
            <CurvaCanal semanal={d.semanal} canal={d.canal} preliminares={r.preliminares}
              titulo={`Casos de dengue por semana en ${d.nombre}, ${anio}, sobre el canal endémico`} />
          ) : (
            <>
              <p className="fuente">Sin canal endémico: pocos años con casos para definir lo habitual.</p>
              <Barras titulo={`Casos por semana en ${d.nombre}`} datos={d.semanal.map((x) => ({ etiqueta: `SE ${x[0]}`, valor: x[1] }))} alto={220} />
            </>
          )}
        </section>
        <section className="card" aria-labelledby="t-hist">
          <h2 id="t-hist">Casos por año</h2>
          <p className="sub">2000–2025 (base CDC) y {anio}* en curso.</p>
          <Barras titulo={`Casos de dengue por año en ${d.nombre}`} datos={historico} alto={240} marcasCada={5} />
        </section>
      </div>

      <section className="card" aria-labelledby="t-clima">
        <h2 id="t-clima">Clima y casos</h2>
        <p className="sub">Semana a semana: casos del departamento y cuánto se apartaron la temperatura y la lluvia de lo normal.</p>
        <ClimaCasos datos={d} anio={anio} mar={mar} />
      </section>

      <section className="card" id="distritos" aria-labelledby="t-dis">
        <div className="cab-card">
          <div>
            <h2 id="t-dis">Distritos de {d.nombre}</h2>
            <p className="sub" style={{ margin: 0 }}>{d.distritos.length} con casos en {anio} · incidencia con población INEI {anio}</p>
          </div>
          <div className="acciones" style={{ margin: 0 }}>
            <a className="boton" href={`/datos/descargas/dengue_${anio}_distritos.csv`} download>↓ CSV</a>
            <a className="boton" href={`/datos/descargas/dengue_${anio}_distritos.xlsx`} download>↓ Excel</a>
          </div>
        </div>
        <Distritos distritos={d.distritos} nombre={d.nombre} />
        <p className="fuente">Las descargas incluyen los distritos de todo el Perú. Fuente: CDC-MINSA, sala diaria (corte {fecha(r.corte)}).</p>
      </section>
    </main>
  );
}
