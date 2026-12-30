import type { Metadata } from "next";
import { leerResumen } from "@/lib/datos";
import { fecha } from "@/lib/formato";

export const metadata: Metadata = {
  title: "Metodología",
  description: "Fuentes, definiciones, métodos (canal endémico, incidencia, anomalías de clima) y limitaciones del tablero.",
};

const REPO = "https://github.com/RONALDCRUZ99/analisis-dengue-peru/blob/main/docs";

export default async function Metodologia() {
  const r = await leerResumen();
  return (
    <main id="contenido" className="contenedor">
      <article className="card prosa">
        <h1>Metodología y limitaciones</h1>
        <p>
          Proyecto comunitario independiente con datos abiertos. Todo el proceso (descarga, limpieza, validación, análisis) es
          código abierto y reproducible: <a href="https://github.com/RONALDCRUZ99/analisis-dengue-peru">ver el repositorio</a>.
        </p>

        <h2>Fuentes y fechas de corte</h2>
        <ul>
          <li><b>Año en curso:</b> sala situacional diaria del CDC-MINSA, corte {fecha(r.corte)} a las {r.hora_corte}. Se descarga
            de lunes a viernes; si las tablas no cuadran entre sí, no se publica y se conserva el último corte bueno.</li>
          <li><b>Histórico 2000–2025:</b> base de vigilancia epidemiológica de dengue del CDC-MINSA (datos abiertos, ODC-By 1.0).</li>
          <li><b>Población:</b> proyecciones del INEI por distrito, 2018–2026 (por eso la incidencia histórica empieza en 2018).</li>
          <li><b>Mapa:</b> límites del Instituto Geográfico Nacional (COD-AB, CC BY-IGO), simplificados.</li>
          <li><b>Clima:</b> NASA POWER por provincia (modelo, celdas de ~50 km). <b>Mar:</b> índice Niño 1+2 de la NOAA.</li>
        </ul>

        <h2>Definiciones</h2>
        <ul>
          <li><b>Casos:</b> notificados, confirmados + probables. Cifras preliminares: pueden cambiar.</li>
          <li><b>Fallecidos:</b> según vigilancia del CDC, relacionados a dengue + en investigación. No es el registro de defunciones
            SINADEF, que cuenta certificados y suele dar cifras mayores.</li>
          <li><b>Incidencia:</b> casos por 100 000 habitantes. Puede diferir un poco de la del CDC por la población usada.</li>
          <li><b>Letalidad:</b> fallecidos / casos × 100.</li>
          <li><b>Semana epidemiológica:</b> de domingo a sábado; la SE 1 es la que tiene al menos 4 días de enero. Las 2 últimas
            semanas son preliminares porque siguen llegando notificaciones.</li>
          <li><b>Lima:</b> DIRIS Lima Norte, Sur, Centro y Este + Lima Región.</li>
        </ul>

        <h2>Canal endémico (semáforo)</h2>
        <p>
          Método de cuartiles de la OPS: para cada semana se toman los 7 años previos sin epidemia (ampliando hasta 10 si faltan) y se
          calculan el cuartil 1, la mediana y el cuartil 3. Zonas: <b>éxito</b> (bajo el cuartil 1), <b>seguridad</b> (hasta la mediana),
          <b> alerta</b> (hasta el cuartil 3) y <b>epidemia</b> (encima). Los años epidémicos se detectan con una regla reproducible que
          identifica exactamente 2017, 2023 y 2024 a nivel nacional (<a href={`${REPO}/DECISIONES.md`}>D-015</a>).
          Donde el dengue es reciente (p. ej. Lima), lo «habitual» es bajo y un aumento moderado sale como epidemia.
        </p>

        <h2>Clima y casos</h2>
        <p>
          Se comparan <b>anomalías</b> (diferencia con el promedio de la misma semana en otros años), no valores crudos: si no, todo
          parece relacionado porque todo sube en verano. En 71 provincias con 500 casos o más (2018–2025), la temperatura sobre lo
          normal se asocia a más casos (correlación ~0,30); la lluvia, solo débilmente en la costa norte; el mar caliente (Niño 1+2) es la
          señal más fuerte en Tumbes, Piura, Lambayeque y La Libertad (0,34 a 0,50, unas 6 a 11 semanas después). <b>Asociación, no
          causa; señal, no pronóstico.</b> Detalle en <a href={`${REPO}/HALLAZGOS.md`}>los hallazgos</a>.
        </p>

        <h2>Privacidad</h2>
        <p>
          El tablero publica solo agregados. Los microdatos caso por caso nunca se publican; la localidad se elimina en la limpieza y
          los perfiles por edad y sexo con 1 a 4 casos se ocultan («&lt;5»), conforme a la Ley 29733.
        </p>

        <h2>Documentación</h2>
        <ul>
          <li><a href={`${REPO}/ARQUITECTURA.md`}>Arquitectura</a> · <a href={`${REPO}/DICCIONARIO.md`}>diccionario de datos</a> ·{" "}
            <a href={`${REPO}/CALIDAD.md`}>calidad</a> · <a href={`${REPO}/CONTRASTE.md`}>contraste con fuentes externas</a> ·{" "}
            <a href={`${REPO}/DECISIONES.md`}>decisiones</a></li>
        </ul>
      </article>
    </main>
  );
}
