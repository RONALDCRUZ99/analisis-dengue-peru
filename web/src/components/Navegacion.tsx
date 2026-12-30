"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

const PESTANAS = [
  { href: "/", texto: "Resumen", activa: (p: string) => p === "/" },
  { href: "/#territorio", texto: "Territorio", activa: (p: string) => p.startsWith("/departamento") },
  { href: "/#canal", texto: "Canal endémico", activa: () => false },
  { href: "/#descargas", texto: "Descargas", activa: () => false },
  { href: "/metodologia/", texto: "Metodología", activa: (p: string) => p.startsWith("/metodologia") },
];

export default function Navegacion() {
  const ruta = usePathname();
  return (
    <nav className="pestanas" aria-label="Secciones">
      {PESTANAS.map((p) => (
        <Link key={p.texto} prefetch={false} href={p.href} className="pill" aria-current={p.activa(ruta) ? "page" : undefined}>
          {p.texto}
        </Link>
      ))}
    </nav>
  );
}
