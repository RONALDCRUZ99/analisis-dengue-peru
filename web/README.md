# Tablero web · Dengue en el Perú

Sitio estático (Next.js 16, `output: "export"`) que publica la capa oro de `../data/public`.

```bash
npm install
npm run dev     # http://localhost:3200 (prepara public/datos antes de arrancar)
npm run build   # genera out/ (HTML estático + datos + descargas CSV/Excel)
```

- `scripts/preparar-datos.mjs`: lee la capa oro y escribe `public/datos/` (resumen, un archivo por departamento,
  mapas TopoJSON y descargas CSV/Excel). Fuera de git: se regenera en cada compilación.
- Despliegue: Vercel, *Root Directory* = `web`. Cabeceras de seguridad en `vercel.json` (la exportación estática no
  aplica las de `next.config`). Cada commit de la tarea diaria dispara una compilación nueva.
- Accesibilidad: cada mapa y gráfico tiene su tabla equivalente; el semáforo usa ícono + texto.
