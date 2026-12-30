import type { Metadata, Viewport } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "Dengue en el Perú · tablero de datos abiertos", template: "%s · Dengue en el Perú" },
  description:
    "Casos, fallecidos, canal endémico, mapa por departamento, provincia y distrito, clima y señal del mar. Datos abiertos del CDC-MINSA, actualizados de lunes a viernes.",
  robots: { index: true, follow: true },
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#ffffff" },
    { media: "(prefers-color-scheme: dark)", color: "#191919" },
  ],
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="es">
      <body>
        <a className="saltar" href="#contenido">Saltar al contenido</a>
        <header className="cabecera">
          <div className="contenedor">
            <Link prefetch={false} className="marca" href="/">
              <b>Dengue en el Perú</b>
              <small>Tablero de datos abiertos para autoridades y ciudadanía</small>
            </Link>
            <nav className="menu" aria-label="Principal">
              <Link prefetch={false} href="/">Perú</Link>
              <Link prefetch={false} href="/#descargas">Descargas</Link>
              <Link prefetch={false} href="/metodologia/">Metodología</Link>
              <a href="https://github.com/RONALDCRUZ99/analisis-dengue-peru" rel="noopener">Código</a>
            </nav>
          </div>
        </header>
        {children}
        <footer className="pie">
          <div className="contenedor">
            <p>
              Fuentes: CDC-MINSA (sala situacional diaria; vigilancia epidemiológica de dengue, ODC-By 1.0) · población INEI ·
              límites IGN (CC BY-IGO) · clima NASA POWER · mar NOAA. Casos notificados: confirmados + probables; cifras preliminares.
            </p>
            <p>
              Proyecto comunitario independiente, no es un sitio oficial del Estado. Código abierto (MIT) ·{" "}
              <Link prefetch={false} href="/metodologia/">metodología y limitaciones</Link>.
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}
