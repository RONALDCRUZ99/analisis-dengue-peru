// Bloques de servidor (sin JavaScript en el navegador): franja de corte, indicadores, semáforo, perfil, descargas.
import type { Resumen, Zona } from "@/lib/tipos";
import { fecha, num, ZONAS } from "@/lib/formato";

export function FranjaCorte({ r }: { r: Resumen }) {
  const mar = r.mar[r.mar.length - 1];
  return (
    <div className="corte" role="note" aria-label="Fechas de corte de los datos">
      <div className="contenedor">
        <span><b>Año en curso:</b> sala diaria del CDC · corte {fecha(r.corte)}, {r.hora_corte}</span>
        <span><b>Histórico:</b> base CDC 2000–2025</span>
        <span><b>Mar:</b> NOAA Niño 1+2, SE {mar[1]}-{mar[0]}</span>
        <span className="aviso">⚠ Casos notificados · cifras preliminares</span>
      </div>
    </div>
  );
}

export function Semaforo({ zona, semana, nota }: { zona: Zona; semana: number; nota: string }) {
  if (!zona) {
    return (
      <div className="kpi">
        <small>Canal endémico · SE {semana}</small>
        <b style={{ fontSize: 16 }}>Sin canal</b>
        <span>pocos años con casos para definir lo habitual</span>
      </div>
    );
  }
  const z = ZONAS[zona];
  return (
    <div className={`kpi semaforo zona-${zona}`}>
      <small>Canal endémico · SE {semana}</small>
      <b><span className="icono-zona" aria-hidden="true">{z.icono}</span>{z.texto}</b>
      <span>{z.ayuda} · {nota}</span>
    </div>
  );
}

export function ChipZona({ zona }: { zona: Zona }) {
  if (!zona) return <span>—</span>;
  const z = ZONAS[zona];
  return (
    <span className={`chip-zona zona-${zona}`}>
      <span className="icono-zona" aria-hidden="true">{z.icono}</span>{z.texto}
    </span>
  );
}

interface Kpi {
  titulo: string;
  valor: string;
  detalle: string;
}

export function Indicadores({ kpis, zona, semana, nota }: { kpis: Kpi[]; zona: Zona; semana: number; nota: string }) {
  return (
    <section className="kpis" aria-label="Indicadores principales">
      {kpis.map((k) => (
        <div className="kpi" key={k.titulo}>
          <small>{k.titulo}</small>
          <b>{k.valor}</b>
          <span>{k.detalle}</span>
        </div>
      ))}
      <Semaforo zona={zona} semana={semana} nota={nota} />
    </section>
  );
}

export function Perfil({ r }: { r: Resumen }) {
  const total = r.resumen.casos;
  const max = Math.max(...r.perfil.map((p) => p.casos));
  return (
    <div className="tabla-envoltura">
      <table>
        <caption className="oculto">Casos por curso de vida y sexo, {r.anio}</caption>
        <thead><tr><th>Grupo</th><th className="n">Casos</th><th aria-hidden="true" style={{ width: "40%" }} /><th className="n">%</th></tr></thead>
        <tbody>
          {r.perfil.map((p) => (
            <tr key={p.categoria}>
              <td>{p.categoria}</td>
              <td className="n">{num(p.casos)}</td>
              <td aria-hidden="true"><div className="barra" style={{ width: `${(p.casos / max) * 100}%` }} /></td>
              <td className="n">{num((100 * p.casos) / total, 1)} %</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function Descargas({ anio }: { anio: number }) {
  const items = [
    { archivo: `dengue_${anio}_departamentos`, titulo: `${anio} por departamento`, nota: "casos, incidencia, graves, fallecidos, letalidad, zona" },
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
          <span className="fuente" style={{ margin: 0 }}>{i.nota}</span>
          <div>
            <a className="boton" href={`/datos/descargas/${i.archivo}.csv`} download>CSV</a>
            <a className="boton" href={`/datos/descargas/${i.archivo}.xlsx`} download>Excel</a>
          </div>
        </div>
      ))}
      <div className="descarga">
        <b>Todo en un libro de Excel</b>
        <span className="fuente" style={{ margin: 0 }}>todas las tablas + hoja «Léeme» con fuentes y licencias</span>
        <div><a className="boton" href="/datos/descargas/dengue_peru.xlsx" download>Excel completo</a></div>
      </div>
    </div>
  );
}
