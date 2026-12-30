import type { Metadata, Viewport } from "next";
import { Geist } from "next/font/google";
import Link from "next/link";
import Buscador from "@/components/Buscador";
import Navegacion from "@/components/Navegacion";
import Tema from "@/components/Tema";
import { leerResumen } from "@/lib/datos";
import { fecha, fechaCorta, num, ZONAS } from "@/lib/formato";
import "./globals.css";

const geist = Geist({ subsets: ["latin"], variable: "--fuente", display: "swap" });

export const metadata: Metadata = {
  title: { default: "Dengue en el Perú · tablero de datos abiertos", template: "%s · Dengue en el Perú" },
  description:
    "Casos, fallecidos, canal endémico, mapa por departamento, provincia y distrito, clima y señal del mar. Datos abiertos del CDC-MINSA, actualizados de lunes a viernes.",
  robots: { index: true, follow: true },
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#f6f7f9" },
    { media: "(prefers-color-scheme: dark)", color: "#0b1120" },
  ],
};

// Antes del primer pintado: el tema elegido (localStorage) o, si no hay elección, el del sistema. Sin parpadeo.
const TEMA =
  "try{var t=localStorage.getItem('dengue:tema');if(t!=='light'&&t!=='dark')t=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';document.documentElement.dataset.theme=t}catch(e){document.documentElement.dataset.theme='light'}";

function Logo() {
  return (
    <span className="logo" aria-hidden="true">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
        <ellipse cx="12" cy="13" rx="2.6" ry="5" />
        <path d="M12 8V5M9.5 10.5 5 8M14.5 10.5 19 8M9.5 14 4.5 14.5M14.5 14l5 .5M10 17.5 7 21M14 17.5l3 3.5" />
        <circle cx="12" cy="5" r="1.4" />
      </svg>
    </span>
  );
}

export default async function RootLayout({ children }: LayoutProps<"/">) {
  const r = await leerResumen();
  const mar = r.mar[r.mar.length - 1];
  return (
    <html lang="es" className={geist.variable} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: TEMA }} />
      </head>
      <body>
        <a className="saltar" href="#contenido">Saltar al contenido</a>
        <header className="cabecera">
          <div className="contenedor cab-1">
            <Link prefetch={false} className="marca" href="/">
              <Logo />
              <span>
                <b>Dengue en el Perú</b>
                <small>Tablero de datos abiertos para autoridades y ciudadanía · CDC-MINSA</small>
              </span>
            </Link>
            <Buscador />
            <Tema />
          </div>
          <div className="contenedor cab-2">
            <Navegacion />
            <div className="estado">
              {r.zona && (
                <span className={`chip ${r.zona}`}>
                  {ZONAS[r.zona].icono} {ZONAS[r.zona].texto.toUpperCase()} · SE {r.ultima_firme}
                </span>
              )}
              <span className="chip mar" title="Anomalía de la temperatura del mar, región Niño 1+2 (NOAA)">
                Niño 1+2: {mar[3] > 0 ? "+" : ""}{num(mar[3], 1)} °C
              </span>
              <details className="corte">
                <summary className="chip">Corte {fechaCorta(r.corte)} · Preliminar ▾</summary>
                <div className="panel-corte">
                  <p><b>Año en curso:</b> sala situacional diaria del CDC-MINSA, corte {fecha(r.corte)} a las {r.hora_corte}.</p>
                  <p><b>Histórico:</b> base de vigilancia del CDC, 2000–2025.</p>
                  <p><b>Mar:</b> NOAA, índice Niño 1+2, SE {mar[1]}-{mar[0]}.</p>
                  <p><b>Clima:</b> NASA POWER por provincia. <b>Población:</b> INEI.</p>
                  <p>Casos notificados (confirmados + probables); cifras preliminares que pueden cambiar.</p>
                </div>
              </details>
            </div>
          </div>
        </header>
        {children}
        <footer className="pie">
          <div className="contenedor">
            <div>
              <p>Fuentes: CDC-MINSA (sala diaria; vigilancia de dengue, ODC-By 1.0) · población INEI · límites IGN (CC BY-IGO) · clima NASA POWER · mar NOAA.</p>
              <p>Privacidad: solo agregados; perfiles con 1 a 4 casos ocultos (Ley 29733).</p>
            </div>
            <div>
              <p>Proyecto comunitario independiente, no es un sitio oficial del Estado.</p>
              <p>Código abierto (MIT) · <Link prefetch={false} href="/metodologia/">metodología y limitaciones</Link> ·{" "}
                <a href="https://github.com/RONALDCRUZ99/analisis-dengue-peru" rel="noopener">GitHub</a></p>
            </div>
          </div>
        </footer>
      </body>
    </html>
  );
}
