// Bloques de servidor (sin JavaScript en el navegador): indicadores bento, perfil, descargas.
import type { Resumen, Semana, Zona } from "@/lib/tipos";
import { fecha, kb, num, ZONAS } from "@/lib/formato";

function Spark({ datos, ancho = 110, alto = 34 }: { datos: number[]; ancho?: number; alto?: number }) {
  if (datos.length < 2) return null;
  const max = Math.max(...datos, 1);
  const pts = datos.map((v, i) => `${(i / (datos.length - 1)) * ancho},${alto - (v / max) * (alto - 4) - 2}`);
  return (
    <svg className="spark" width={ancho} height={alto} viewBox={`0 0 ${ancho} ${alto}`} aria-hidden="true">
      <polygon points={`0,${alto} ${pts.join(" ")} ${ancho},${alto}`} fill="currentColor" opacity={0.12} />
      <polyline points={pts.join(" ")} fill="none" stroke="currentColor" strokeWidth={2} strokeLinejoin="round" />
    </svg>
  );
}

function Badge({ zona }: { zona: Zona }) {
  if (!zona) return null;
  const z = ZONAS[zona];
  return <span className={`badge ${zona} grande`}><span aria-hidden="true">{z.icono}</span>{z.texto}</span>;
}

interface DatosKpi {
  casos: number;
  confirmados: number;
  probables: number;
  incidencia: number | null;
  defunciones: number;
  relacionadas: number;
  investigacion: number;
  letalidad: number | null;
  graves: number;
  semanal: Semana[];
  ultimaFirme: number;
  zona: Zona;
  anio: number;
  incidenciaPeru?: number;
}

export function Kpis(k: DatosKpi) {
  const sem = k.semanal.filter((s) => s[0] <= k.ultimaFirme);
  const ultima = sem.find((s) => s[0] === k.ultimaFirme)?.[1];
  const previa = sem.find((s) => s[0] === k.ultimaFirme - 1)?.[1];
  const cambio = ultima != null && previa ? ((ultima - previa) / previa) * 100 : null;
  const pConf = (100 * k.confirmados) / (k.casos || 1);
  return (
    <section className="kpis" aria-label="Indicadores principales">
      <div className="card kpi">
        <span className="etq">Casos {k.anio}</span>
        <span className="valor">{num(k.casos)}</span>
        <span className="det">{num(k.confirmados)} confirmados · {num(k.probables)} probables</span>
        <div className="microbarra" role="img" aria-label={`${num(pConf, 1)} % confirmados`} style={{ maxWidth: "60%" }}>
          <span style={{ width: `${pConf}%`, background: "var(--serie)" }} />
          <span style={{ width: `${100 - pConf}%`, background: "var(--serie-soft)" }} />
        </div>
        <Spark datos={sem.slice(-26).map((s) => s[1])} />
      </div>
      <div className="card kpi">
        <span className="etq">Incidencia</span>
        <span className="valor">{num(k.incidencia, 1)}</span>
        <span className="det">casos por 100 000 habitantes{k.incidenciaPeru != null && <> · Perú: {num(k.incidenciaPeru, 1)}</>}</span>
        <span className="det">Graves: <b>{num(k.graves)}</b></span>
      </div>
      <div className="card kpi">
        <span className="etq">Fallecidos y letalidad</span>
        <span className="valor"><span className="roja">{num(k.defunciones)}</span><small>· {num(k.letalidad, 2)} % letalidad</small></span>
        <span className="det">{num(k.relacionadas)} relacionados · {num(k.investigacion)} en investigación</span>
        <span className="det">Vigilancia del CDC (no SINADEF)</span>
      </div>
      <div className="card kpi">
        <span className="etq">SE {k.ultimaFirme} (última completa)</span>
        <span className="valor">{num(ultima)} <Badge zona={k.zona} /></span>
        <span className="det">
          casos en la semana
          {cambio != null && <> · <b style={{ color: cambio > 0 ? "var(--epi-epidemia)" : "var(--epi-exito)" }}>{cambio > 0 ? "▲ +" : "▼ "}{num(cambio, 1)} %</b> vs SE {k.ultimaFirme - 1}</>}
        </span>
        {k.zona && <span className="det">Canal endémico: {ZONAS[k.zona].ayuda}</span>}
      </div>
    </section>
  );
}

export function Perfil({ r }: { r: Resumen }) {
  const total = r.resumen.casos;
  const edades = r.perfil.filter((p) => p.dimension.toLowerCase().startsWith("curso")).sort((a, b) => b.casos - a.casos);
  const sexo = r.perfil.filter((p) => p.dimension.toLowerCase().startsWith("sexo"));
  const max = Math.max(...edades.map((e) => e.casos), 1);
  const f = sexo.find((s) => s.categoria.toLowerCase().startsWith("fem"));
  const m = sexo.find((s) => s.categoria.toLowerCase().startsWith("mas"));
  const pf = f ? (100 * f.casos) / total : 0;
  return (
    <section className="card" aria-labelledby="t-perfil">
      <h2 id="t-perfil">Perfil de los casos {r.anio}</h2>
      <p className="sub">Distribución por curso de vida y sexo. Es proporción de casos, no riesgo: falta la población por edad.</p>
      <div className="grid-60" style={{ alignItems: "start" }}>
        <div className="edades">
          {edades.map((e) => (
            <div className="edad" key={e.categoria}>
              <span>{e.categoria}<b>{num(e.casos)} · {num((100 * e.casos) / total, 1)} %</b></span>
              <div className="pista"><i style={{ width: `${(e.casos / max) * 100}%` }} /></div>
            </div>
          ))}
        </div>
        {f && m && (
          <div>
            <h3 style={{ marginTop: 0 }}>Sexo</h3>
            <div className="sexo" role="img" aria-label={`Femenino ${num(pf, 1)} %, masculino ${num(100 - pf, 1)} %`}>
              <span style={{ width: `${pf}%`, background: "var(--mujer)" }} />
              <span style={{ width: `${100 - pf}%`, background: "var(--hombre)" }} />
            </div>
            <div className="sexo-leyenda">
              <span><b style={{ color: "var(--mujer)" }}>●</b> Femenino {num(f.casos)} ({num(pf, 1)} %)</span>
              <span><b style={{ color: "var(--hombre)" }}>●</b> Masculino {num(m.casos)} ({num(100 - pf, 1)} %)</span>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}

export function Descargas({ anio, corte, archivos }: { anio: number; corte: string; archivos: Record<string, number> }) {
  const items = [
    { archivo: `dengue_${anio}_departamentos`, titulo: `${anio} por departamento`, nota: "casos, incidencia, graves, fallecidos, letalidad, canal" },
    { archivo: `dengue_${anio}_distritos`, titulo: `${anio} por distrito`, nota: "formas clínicas, casos, incidencia, fallecidos" },
    { archivo: `dengue_${anio}_semanal`, titulo: `${anio} por semana`, nota: "casos y fallecidos por departamento y semana" },
    { archivo: "dengue_historico_anual", titulo: "Histórico anual 2000–2025", nota: "departamento, provincia y distrito" },
    { archivo: "dengue_historico_semanal", titulo: "Histórico semanal 2000–2025", nota: "por departamento" },
    { archivo: "canal_endemico", titulo: "Canal endémico", nota: "cuartiles por semana (método OPS)" },
  ];
  return (
    <div className="descargas">
      {items.map((i) => (
        <div className="descarga" key={i.archivo}>
          <b>{i.titulo}</b>
          <span className="meta">{i.nota}</span>
          <span className="meta">Corte {fecha(corte)} · CSV {kb(archivos[`${i.archivo}.csv`])} · Excel {kb(archivos[`${i.archivo}.xlsx`])}</span>
          <div className="botones">
            <a className="boton" href={`/datos/descargas/${i.archivo}.csv`} download>↓ CSV</a>
            <a className="boton" href={`/datos/descargas/${i.archivo}.xlsx`} download>↓ Excel</a>
          </div>
        </div>
      ))}
      <div className="descarga completa">
        <div>
          <b>Todo en un libro de Excel</b>
          <div className="meta">Las 6 tablas + hoja «Léeme» con fuentes, notas y licencias · {kb(archivos["dengue_peru.xlsx"])}</div>
        </div>
        <a className="boton primario" href="/datos/descargas/dengue_peru.xlsx" download>↓ Descargar Excel completo</a>
      </div>
    </div>
  );
}
