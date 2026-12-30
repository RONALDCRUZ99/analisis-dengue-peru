// Forma de los archivos que genera scripts/preparar-datos.mjs (public/datos).

export type Zona = "exito" | "seguridad" | "alerta" | "epidemia" | null;

export interface Departamento {
  ubigeo: string;
  nombre: string;
  casos: number;
  confirmados: number;
  probables: number;
  incidencia: number | null;
  graves: number;
  defunciones: number;
  defunciones_relacionadas: number;
  defunciones_en_investigacion: number;
  letalidad: number | null;
  zona: Zona;
}

/** [semana, casos, defunciones] */
export type Semana = [number, number, number | null];
/** [semana, q1, mediana, q3] */
export type Canal = [number, number | null, number | null, number | null];

export interface Resumen {
  corte: string;
  hora_corte: string;
  anio: number;
  fuente: string;
  url: string;
  resumen: {
    casos: number;
    confirmados: number;
    probables: number;
    defunciones: number;
    defunciones_relacionadas: number;
    defunciones_en_investigacion: number;
    incidencia: number;
    letalidad: number;
    graves: number;
  };
  ultima_semana: number;
  ultima_firme: number;
  preliminares: number[];
  en_curso: { semana: number; casos: number } | null;
  zona: Zona;
  departamentos: Departamento[];
  notas: string[];
  perfil: { dimension: string; categoria: string; confirmados: number; probables: number; casos: number }[];
  semanal: Semana[];
  canal: Canal[];
  /** [anio, semana, temperatura del mar °C, anomalía °C] */
  mar: [number, number, number, number][];
  rezago_nino: { ubigeo: string; rezago: number; r: number }[];
  /** [anio, casos] 2000–2025 */
  historico: [number, number][];
}

export interface Provincia {
  ubigeo: string;
  nombre: string;
  casos: number;
  graves: number;
  defunciones: number;
  poblacion: number | null;
  incidencia: number | null;
}

export interface Distrito {
  ubigeo: string | null;
  ubigeo_prov: string;
  distrito: string;
  provincia: string;
  casos: number;
  incidencia: number | null;
  sin_alarma: number;
  con_alarma: number;
  graves: number;
  defunciones: number;
  letalidad: number | null;
}

export interface DatosDepartamento {
  ubigeo: string;
  nombre: string;
  resumen: Departamento;
  estacionalidad: { anios: number; se_inicio: number; se_mitad: number; se_fin: number; se_pico: number } | null;
  semanal: Semana[];
  canal: Canal[];
  provincias: Provincia[];
  distritos: Distrito[];
  /** [anio, casos, graves, incidencia] */
  historico: [number, number, number, number | null][];
  /** [ubigeo, anio, casos, incidencia, incidencia_suavizada] */
  historico_distritos: [string, number, number, number | null, number | null][];
  /** provincia → [anio, semana, temp °C, lluvia mm, anomalía temp, anomalía lluvia] */
  clima: Record<string, [number, number, number, number, number | null, number | null][]>;
  rezago_clima: { ubigeo: string; variable: string; rezago: number; r: number; casos: number }[];
}
