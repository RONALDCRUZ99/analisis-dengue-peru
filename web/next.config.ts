import type { NextConfig } from "next";

// Sitio 100 % estático (D-017): `next build` genera HTML en out/; sin servidor ni base de datos expuesta.
// Las cabeceras de seguridad no se aplican en exportación estática: van en vercel.json.
const nextConfig: NextConfig = {
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
  poweredByHeader: false,
};

export default nextConfig;
