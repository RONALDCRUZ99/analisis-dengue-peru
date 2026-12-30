// Prepara los datos del tablero a partir de la capa oro (../data/public). Corre antes de `next build` y `next dev`.
// Salida en public/datos/ (fuera de git, se regenera en cada compilación):
//   resumen.json          portada: corte, Perú, departamentos, curva nacional, mar, perfil
//   dep/<ubigeo>.json     un departamento: curva, canal, provincias, distritos, histórico, clima
//   mapa/                 copia de los TopoJSON del IGN simplificados
//   descargas/            tablas finales en CSV (UTF-8 con BOM) y Excel, con hoja «Léeme»
import { cp, mkdir, readFile, readdir, rm, stat, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import ExcelJS from "exceljs";

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const DATOS = path.resolve(AQUI, "../../data/public");
const ORO = path.join(DATOS, "oro");
const SALIDA = path.resolve(AQUI, "../public/datos");
const REPO = "https://github.com/RONALDCRUZ99/analisis-dengue-peru";

const leer = async (archivo) => JSON.parse(await readFile(path.join(ORO, archivo), "utf8"));
const filas = (d) => d.filas.map((f) => Object.fromEntries(d.columnas.map((c, i) => [c, f[i]])));
const r1 = (x) => (x == null ? null : Math.round(x * 10) / 10);
const r2 = (x) => (x == null ? null : Math.round(x * 100) / 100);

function zona(casos, c) {
  if (casos == null || !c || c.q3 == null) return null;
  if (casos > c.q3) return "epidemia";
  if (casos > c.mediana) return "alerta";
  if (casos > c.q1) return "seguridad";
  return "exito";
}

async function csvPoblacion() {
  const texto = await readFile(path.join(DATOS, "poblacion.csv"), "utf8");
  return texto.trim().split(/\r?\n/).slice(1).map((l) => {
    const [ubigeo, nivel, nombre, anio, poblacion] = l.split(",");
    return { ubigeo, nivel, nombre, anio: +anio, poblacion: +poblacion };
  });
}

async function main() {
  await rm(SALIDA, { recursive: true, force: true });
  await mkdir(path.join(SALIDA, "dep"), { recursive: true });
  await mkdir(path.join(SALIDA, "descargas"), { recursive: true });
  await cp(path.join(DATOS, "mapa"), path.join(SALIDA, "mapa"), { recursive: true });

  const sala = await leer("sala_diaria.json");
  const anio = sala.anio;
  const semanal = filas(await leer("sala_diaria_semanal.json"));
  const distritos = filas(await leer("sala_diaria_distrito.json"));
  const canal = filas(await leer("canal_endemico.json")).filter((c) => c.anio === anio);
  const estac = Object.fromEntries(filas(await leer("estacionalidad.json")).map((e) => [e.ubigeo_dep, e]));
  const nino = filas(await leer("nino12_semanal.json"));
  const rezagoNino = filas(await leer("rezago_nino.json"));
  const anual = filas(await leer("anual.json"));
  const suav = filas(await leer("incidencia_suavizada.json"));
  const clima = filas(await leer("clima_semanal_provincia.json"));
  const rezagoClima = filas(await leer("rezago_clima.json"));
  const poblacion = await csvPoblacion();

  const ultimaFirme = Math.min(...sala.semanas_preliminares) - 1;
  // Semana en curso: termina (sábado) después del corte → incompleta, no se dibuja en las curvas.
  const finSemana = (se) => { const s = semanal.find((x) => x.ubigeo_dep === "00" && x.semana === se); return s ? new Date(Date.parse(s.inicio) + 6 * 864e5).toISOString().slice(0, 10) : null; };
  const enCurso = finSemana(sala.ultima_semana) > sala.corte ? sala.ultima_semana : null;
  const canalDe = (ub) => canal.filter((c) => c.ubigeo_dep === ub).map((c) => [c.semana, c.q1, c.mediana, c.q3]);
  const semanalDe = (ub) => semanal.filter((s) => s.ubigeo_dep === ub && s.semana !== enCurso).map((s) => [s.semana, s.casos, s.defunciones]);
  const zonaDe = (ub) => {
    const s = semanal.find((x) => x.ubigeo_dep === ub && x.semana === ultimaFirme);
    return zona(s?.casos, canal.find((c) => c.ubigeo_dep === ub && c.semana === ultimaFirme));
  };

  // Graves por departamento = suma de la tabla por distrito (la de indicadores no los trae).
  const graves = {};
  for (const d of distritos) graves[d.ubigeo_prov.slice(0, 2)] = (graves[d.ubigeo_prov.slice(0, 2)] ?? 0) + d.graves;

  const departamentos = sala.departamentos.map((d) => ({
    ubigeo: d.ubigeo_dep, nombre: d.departamento, casos: d.casos, confirmados: d.confirmados, probables: d.probables,
    incidencia: d.incidencia, graves: graves[d.ubigeo_dep] ?? 0, defunciones: d.defunciones,
    defunciones_relacionadas: d.defunciones_relacionadas, defunciones_en_investigacion: d.defunciones_en_investigacion,
    letalidad: d.letalidad, zona: zonaDe(d.ubigeo_dep),
  }));

  const mar = nino.slice(-104).map((n) => [n.anio, n.semana, n.nino12_sst, n.nino12_anomalia]);
  const historicoPeru = {};
  for (const a of anual) if (a.nivel === "departamento") historicoPeru[a.anio] = (historicoPeru[a.anio] ?? 0) + a.casos;

  const resumen = {
    corte: sala.corte, hora_corte: sala.hora_corte, anio, fuente: sala.fuente, url: sala.url,
    resumen: { ...sala.resumen, graves: Object.values(graves).reduce((a, b) => a + b, 0) },
    ultima_semana: sala.ultima_semana, ultima_firme: ultimaFirme,
    preliminares: sala.semanas_preliminares.filter((s) => s !== enCurso),
    en_curso: enCurso ? { semana: enCurso, casos: semanal.find((x) => x.ubigeo_dep === "00" && x.semana === enCurso)?.casos ?? 0 } : null,
    zona: zonaDe("00"), departamentos, notas: sala.notas, perfil: sala.perfil_nacional,
    semanal: semanalDe("00"), canal: canalDe("00"),
    mar, rezago_nino: rezagoNino.map((r) => ({ ubigeo: r.ubigeo_dep, rezago: r.mejor_rezago, r: r.r })),
    historico: Object.entries(historicoPeru).map(([a, c]) => [+a, c]),
    lima_por_unidad: sala.lima_por_unidad,
  };
  await writeFile(path.join(SALIDA, "resumen.json"), JSON.stringify(resumen));

  // Por departamento.
  const pobProv = Object.fromEntries(poblacion.filter((p) => p.nivel === "provincia" && p.anio === anio)
    .map((p) => [p.ubigeo.slice(0, 4), p.poblacion]));
  const nombreProv = Object.fromEntries(anual.filter((a) => a.nivel === "provincia").map((a) => [a.ubigeo, a.nombre]));
  const climaPorProv = {};
  for (const c of clima) (climaPorProv[c.ubigeo_prov] ??= []).push(c);

  for (const d of departamentos) {
    const ub = d.ubigeo;
    const dis = distritos.filter((x) => x.ubigeo_prov.startsWith(ub));
    const prov = {};
    for (const x of dis) {
      const p = (prov[x.ubigeo_prov] ??= { ubigeo: x.ubigeo_prov, nombre: nombreProv[x.ubigeo_prov] ?? x.provincia,
        casos: 0, graves: 0, defunciones: 0 });
      p.casos += x.casos; p.graves += x.graves; p.defunciones += x.defunciones;
    }
    const provincias = Object.values(prov).map((p) => ({
      ...p, poblacion: pobProv[p.ubigeo] ?? null,
      incidencia: pobProv[p.ubigeo] ? r1((100000 * p.casos) / pobProv[p.ubigeo]) : null,
    })).sort((a, b) => b.casos - a.casos);

    // Clima: anomalías semanales (frente al promedio de la misma semana en los otros años) de las últimas 26 semanas.
    const climaDep = {};
    for (const p of Object.keys(climaPorProv).filter((k) => k.startsWith(ub))) {
      const serie = climaPorProv[p];
      const normal = {};
      for (const c of serie) {
        if (c.anio === anio) continue;
        const n = (normal[c.semana] ??= { t: 0, ll: 0, n: 0 });
        n.t += c.temp_media; n.ll += c.lluvia_mm; n.n += 1;
      }
      climaDep[p] = serie.slice(-27, -1).map((c) => {
        const n = normal[c.semana];
        return [c.anio, c.semana, c.temp_media, c.lluvia_mm,
          n ? r2(c.temp_media - n.t / n.n) : null, n ? r1(c.lluvia_mm - n.ll / n.n) : null];
      });
    }
    const rezago = rezagoClima.filter((r) => r.ubigeo_prov.startsWith(ub))
      .map((r) => ({ ubigeo: r.ubigeo_prov, variable: r.variable, rezago: r.mejor_rezago, r: r.r, casos: r.casos }));

    const dep = {
      ubigeo: ub, nombre: d.nombre, resumen: d, estacionalidad: estac[ub] ?? null,
      semanal: semanalDe(ub), canal: canalDe(ub), provincias,
      distritos: dis.map((x) => ({
        ubigeo: x.ubigeo, ubigeo_prov: x.ubigeo_prov, distrito: x.distrito, provincia: x.provincia,
        casos: x.casos, incidencia: x.incidencia, sin_alarma: x.sin_alarma, con_alarma: x.con_alarma,
        graves: x.graves, defunciones: x.defunciones, letalidad: x.letalidad,
      })).sort((a, b) => b.casos - a.casos),
      historico: anual.filter((a) => a.nivel === "departamento" && a.ubigeo.startsWith(ub))
        .map((a) => [a.anio, a.casos, a.graves, a.incidencia]),
      historico_distritos: suav.filter((s) => s.ubigeo.startsWith(ub) && s.casos > 0)
        .map((s) => [s.ubigeo, s.anio, s.casos, s.incidencia, s.incidencia_suavizada]),
      clima: climaDep, rezago_clima: rezago,
    };
    await writeFile(path.join(SALIDA, "dep", `${ub}.json`), JSON.stringify(dep));
  }

  // Índice del buscador: departamentos y distritos con casos en el año (se carga al enfocar el buscador).
  const nombreDep = Object.fromEntries(departamentos.map((d) => [d.ubigeo, d.nombre]));
  const titulo = (t) => t.toLowerCase().replace(/(^|[\s-])\p{L}/gu, (m) => m.toUpperCase());
  const indice = [
    ...departamentos.map((d) => ({ n: d.nombre, d: d.ubigeo, c: d.casos, t: "dep" })),
    ...distritos.map((x) => ({ n: titulo(x.distrito), p: titulo(x.provincia), d: x.ubigeo_prov.slice(0, 2),
      dn: nombreDep[x.ubigeo_prov.slice(0, 2)], c: x.casos, t: "dis" })),
  ];
  await writeFile(path.join(SALIDA, "buscar.json"), JSON.stringify(indice));

  await descargas(sala, departamentos, distritos, semanal, anual);
  const archivos = {};
  for (const a of await readdir(path.join(SALIDA, "descargas"))) archivos[a] = (await stat(path.join(SALIDA, "descargas", a))).size;
  await writeFile(path.join(SALIDA, "descargas", "indice.json"), JSON.stringify({ corte: sala.corte, archivos }));
  console.log(`✓ public/datos: corte ${sala.corte}, ${departamentos.length} departamentos, descargas CSV y Excel`);
}

// --- Descargas -----------------------------------------------------------------------------------------
async function descargas(sala, departamentos, distritos, semanal, anual) {
  const hist = filas(await leer("semanal_departamento.json"));
  const canalTodo = filas(await leer("canal_endemico.json"));
  const fSala = `CDC-MINSA, sala situacional diaria de dengue, corte ${sala.corte} 08:00`;
  const fHist = "CDC-MINSA, Vigilancia epidemiológica de dengue (datos abiertos, ODC-By 1.0); población INEI";
  const tablas = [
    { archivo: `dengue_${sala.anio}_departamentos`, hoja: `${sala.anio} departamentos`, filas: departamentos, fuente: fSala,
      nota: "Lima = DIRIS Lima Norte, Sur, Centro y Este + Lima Región. Incidencia por 100 000 hab. (INEI). zona = canal endémico en la última semana completa." },
    { archivo: `dengue_${sala.anio}_distritos`, hoja: `${sala.anio} distritos`, filas: distritos, fuente: fSala,
      nota: "ubigeo vacío = distrito creado después del mapa del IGN (se agrega en su provincia)." },
    { archivo: `dengue_${sala.anio}_semanal`, hoja: `${sala.anio} semanal`, filas: semanal, fuente: fSala,
      nota: "ubigeo_dep 00 = Perú. preliminar = semana que aún crece por notificación tardía." },
    { archivo: "dengue_historico_anual", hoja: "Histórico anual", filas: anual, fuente: fHist,
      nota: "2000–2025 por departamento, provincia y distrito. Incidencia desde 2018. Casos notificados: confirmados + probables." },
    { archivo: "dengue_historico_semanal", hoja: "Histórico semanal", filas: hist, fuente: fHist,
      nota: "Por departamento y semana epidemiológica (domingo a sábado). 00 = Perú." },
    { archivo: "canal_endemico", hoja: "Canal endémico", filas: canalTodo, fuente: "Cálculo propio (método de cuartiles, OPS)",
      nota: "q1, mediana, q3 = límites éxito / seguridad / alerta; encima de q3 = epidemia. Sin años epidémicos (D-015)." },
  ];

  const leeme = (libro, lista) => {
    const h = libro.addWorksheet("Léeme", { properties: { tabColor: { argb: "FF257DE0" } } });
    h.addRows([
      ["Dengue en el Perú · datos abiertos"],
      [`Año en curso: sala diaria del CDC, corte ${sala.corte}. Histórico: 2000–2025.`],
      ["Casos notificados (confirmados + probables); cifras preliminares que pueden cambiar."],
      ["Fallecidos según vigilancia del CDC (relacionados y en investigación); no es el registro SINADEF."],
      ["Licencias: CDC-MINSA (ODC-By 1.0) · INEI · límites IGN (CC BY-IGO) · código MIT."],
      [`Metodología y diccionario: ${REPO}`],
      [],
      ["Hoja", "Fuente", "Nota", "Columnas"],
      ...lista.map((t) => [t.hoja, t.fuente, t.nota, Object.keys(t.filas[0] ?? {}).join(", ")]),
    ]);
    h.getRow(1).font = { bold: true, size: 14 };
    h.getRow(8).font = { bold: true };
    h.columns = [{ width: 22 }, { width: 60 }, { width: 80 }, { width: 80 }];
    libro.worksheets.unshift(libro.worksheets.pop());
  };
  const hoja = (libro, t) => {
    const columnas = Object.keys(t.filas[0] ?? {});
    const h = libro.addWorksheet(t.hoja.slice(0, 31), { views: [{ state: "frozen", ySplit: 1 }] });
    h.columns = columnas.map((c) => ({ header: c, key: c, width: Math.max(10, Math.min(28, c.length + 2)) }));
    h.addRows(t.filas);
    h.getRow(1).font = { bold: true };
  };
  const completo = new ExcelJS.Workbook();
  for (const t of tablas) {
    const columnas = Object.keys(t.filas[0] ?? {});
    const celda = (v) => (v == null ? "" : /[",\n]/.test(String(v)) ? `"${String(v).replaceAll('"', '""')}"` : String(v));
    const csv = [columnas.join(","), ...t.filas.map((f) => columnas.map((c) => celda(f[c])).join(","))].join("\r\n");
    await writeFile(path.join(SALIDA, "descargas", `${t.archivo}.csv`), "﻿" + csv, "utf8");
    const libro = new ExcelJS.Workbook();
    hoja(libro, t);
    leeme(libro, [t]);
    await libro.xlsx.writeFile(path.join(SALIDA, "descargas", `${t.archivo}.xlsx`));
    hoja(completo, t);
  }
  leeme(completo, tablas);
  await completo.xlsx.writeFile(path.join(SALIDA, "descargas", "dengue_peru.xlsx"));
}

main().catch((e) => {
  console.error("✗ preparar-datos:", e);
  process.exit(1);
});
