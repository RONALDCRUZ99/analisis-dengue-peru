"""Pruebas del ETL: cada caso raro que encontramos en los datos reales queda como prueba."""
import duckdb
import pytest

from etl.limpiar import PASOS
from etl.reparar import partir


def test_fila_normal():
    fila, distinta = partir('PIURA,PIURA,CASTILLA,"EL BOSQUE","DENGUE GRAVE",2023,12,A97.2,C,20,200104,,34,A,F')
    assert fila[:3] == ["PIURA", "PIURA", "CASTILLA"]
    assert fila[3:] == ["DENGUE GRAVE", "2023", "12", "A97.2", "C", "20", "200104", "", "34", "A", "F"]
    assert not distinta


def test_localidad_con_comilla_mal_cerrada():
    # caso real, línea 44 765 del CSV oficial
    linea = 'LORETO,MAYNAS,PUNCHANA,"PSJE. VICTORIA N"51","DENGUE SIN SIGNOS DE ALARMA",2004,39,A97.0,P,16,160108,,21,A,M'
    fila, _ = partir(linea)
    assert fila[2] == "PUNCHANA" and fila[9] == "160108" and fila[-1] == "M"


def test_localidad_con_comas():
    fila, _ = partir('LIMA,LIMA,ATE,"MZ. A, LT. 5, HUAYCAN","DENGUE SIN SIGNOS DE ALARMA",2024,8,A97.0,C,15,150103,,40,A,M')
    assert fila[2] == "ATE" and fila[3] == "DENGUE SIN SIGNOS DE ALARMA" and fila[9] == "150103"


@pytest.mark.parametrize("anio, inicio", [
    (2009, "2009-01-04"),  # 1 de enero jueves → la SE 1 empieza el domingo siguiente
    (2020, "2019-12-29"),  # 1 de enero miércoles → empieza el domingo anterior
    (2023, "2023-01-01"),  # 1 de enero domingo → empieza ese día
])
def test_inicio_semana_epidemiologica(anio, inicio):
    con = duckdb.connect()
    con.execute(PASOS[0])
    assert str(con.execute("SELECT inicio_se1(?)", [anio]).fetchone()[0]) == inicio


def test_ubigeo_del_ign():
    from etl.geografia import EQUIVALENCIAS, _ubigeo
    assert _ubigeo("PE200104") == "200104"  # Castilla, Piura
    assert _ubigeo("207") is None           # código del país, no es ubigeo
    assert EQUIVALENCIAS["120606"] == "120699"  # Pangoa → «Mazamari - Pangoa»


def test_nivel_del_ubigeo_inei():
    from etl.poblacion import nivel
    assert nivel("000000") == "pais"
    assert nivel("200000") == "departamento"   # Piura
    assert nivel("200100") == "provincia"      # Piura
    assert nivel("200104") == "distrito"       # Castilla


# --- Capa oro: lo que se publica (data/public/oro) ---
import json  # noqa: E402
from pathlib import Path  # noqa: E402

ORO = Path(__file__).resolve().parent.parent / "data" / "public" / "oro"
PROHIBIDAS = {"localidad", "localcod", "edad", "edad_anios", "_edad", "diresa"}


def _cargar(nombre):
    return json.loads((ORO / nombre).read_text(encoding="utf-8"))


@pytest.mark.parametrize("archivo", ["anual.json", "semanal_departamento.json", "semanal_provincia.json",
                                     "perfil_departamento.json"])
def test_oro_sin_campos_personales(archivo):
    assert not PROHIBIDAS & set(_cargar(archivo)["columnas"])


def test_oro_suprime_celdas_pequenas():
    p = _cargar("perfil_departamento.json")
    i_casos, i_sup = p["columnas"].index("casos"), p["columnas"].index("suprimido")
    for fila in p["filas"]:
        if fila[i_sup]:
            assert fila[i_casos] is None          # oculto
        else:
            assert fila[i_casos] >= 5             # nada visible por debajo del umbral


def test_oro_concilia_con_la_plata():
    controles = _cargar("metadatos.json")["conciliacion"]
    assert len(set(controles.values())) == 1


# --- Sala situacional (PDF del CDC): frases y filas reales de la SE 47-2026 ---
from etl.sala import FILA, FRASE_RESUMEN, FRASE_SEMANA  # noqa: E402


def test_sala_lee_fila_de_departamento():
    fila = FILA.findall("PIURA 22742 1403 1036,12 18768 82,53 3880 17,06 94 0,41 13 10 23 0,10")[0]
    assert fila[0] == "PIURA" and fila[1] == "22742" and fila[12] == "23"   # casos y fallecidos totales


def test_sala_lee_fila_peru_y_nombres_compuestos():
    texto = ("MADRE DE DIOS 3817 76 1793,07 3244 84,99 547 14,33 26 0,68 11 0 11 0,29\n"
             "Perú 136679 9069 394,52 117268 85,80 18857 13,80 553 0,40 147 47 194 0,14")
    filas = FILA.findall(texto)
    assert [f[0] for f in filas] == ["MADRE DE DIOS", "Perú"]


def test_sala_lee_frases_del_resumen():
    texto = ("Hasta la SE 47 del 2026, se han notificado 136679 casos de dengue en el país, se reportó 194 "
             "defunciones (147 relacionadas a dengue y 47 en investigación). En la SE 47 - 2026 se han reportado "
             "en el Perú 9069 casos siendo el acumulado 136679.")
    assert FRASE_RESUMEN.search(texto).groups() == ("47", "2026", "136679", "194", "147", "47")
    assert FRASE_SEMANA.search(texto).groups() == ("47", "2026", "9069", "136679")


# --- Clima: días → semanas epidemiológicas ---
@pytest.mark.parametrize("dia, anio, semana", [
    ("2023-01-01", 2023, 1),   # domingo 1 de enero: empieza la SE 1
    ("2009-01-01", 2008, 53),  # jueves: pertenece a la SE 53 de 2008
    ("2020-12-31", 2020, 53),  # 2020 tuvo 53 semanas
    ("2024-12-31", 2025, 1),   # martes: su miércoles cae en 2025 → SE 1 de 2025
])
def test_clima_semana_epidemiologica(dia, anio, semana):
    from etl.clima import SEMANAL
    con = duckdb.connect()
    con.execute(PASOS[0])
    con.execute("CREATE TABLE diario AS SELECT '2001' ubigeo_prov, CAST(? AS DATE) fecha, 1.0 lluvia_mm, "
                "25.0 temp_media, 30.0 temp_max, 20.0 temp_min, 70.0 humedad", [dia])
    fila = con.execute(f"SELECT anio, semana FROM ({SEMANAL})").fetchone()
    assert fila == (anio, semana)


# --- Plan 2: indicadores ---
def test_anios_epidemicos_nacionales_coinciden_con_los_registrados():
    from analisis.indicadores import anios_epidemicos, series_semanales
    epid = anios_epidemicos(series_semanales()["00"])
    assert [a for a, e in epid.items() if e] == [2017, 2023, 2024]


def test_canal_endemico_zonas_coherentes():
    from analisis.indicadores import cargar
    for r in cargar("canal_endemico.json"):
        assert r["q1"] <= r["mediana"] <= r["q3"]
        if r["casos"] is not None and r["casos"] > r["q3"]:
            assert r["zona"] == "epidemia"


def test_suavizado_entre_cruda_y_departamento():
    from analisis.indicadores import cargar
    for r in cargar("incidencia_suavizada.json"):
        assert 0 <= r["peso_propio"] <= 1


# --- Sala diaria (D-018) ---------------------------------------------------------------------------
def _xlsx(ruta, filas):
    import openpyxl
    libro = openpyxl.Workbook()
    for fila in filas:
        libro.active.append(fila)
    libro.save(ruta)


def _sala_diaria(carpeta, casos_piura=10):
    cab = ("N°", "DIRIS/GERESA/DIRESA", "Confirmados", "Probables", "Total de casos", "%", "Incidencia x 100 mil",
           "En investigación", "Relacionados a dengue", "Total de fallecidos", "% de fallecidos", "Letalidad (%)")
    _xlsx(carpeta / "indicadores.xlsx", [cab,
          (1, "PIURA", 6, 4, 10, 0, 0, 1, 1, 2, 0, 0),
          (2, "DIRIS LIMA NORTE****", 3, 2, 5, 0, 0, 0, 1, 1, 0, 0),
          (3, "LIMA REGIÓN****", 1, 1, 2, 0, 0, 0, 0, 0, 0, 0),
          (4, "TOTAL", 10, 7, 17, 0, 0, 1, 2, 3, 0, 0)])
    _xlsx(carpeta / "casos_por_semana.xlsx", [("Departamento", "1", "2", "Total"),
          ("PIURA", 4, casos_piura - 4, casos_piura), ("LIMA", 3, 4, 7), ("Total", 7, casos_piura + 0, casos_piura + 7)])


def test_sala_diaria_suma_lima_y_valida(tmp_path):
    from etl.sala_diaria import leer
    _sala_diaria(tmp_path)
    leido = leer(tmp_path)
    assert leido["departamentos"]["15"]["casos"] == 7  # DIRIS + Lima Región = Lima
    assert leido["departamentos"]["20"]["defunciones"] == 2
    assert [u["marca_cdc"] for u in leido["unidades"]] == [False, True, True]


def test_sala_diaria_rechaza_lo_que_no_cuadra(tmp_path):
    from etl.sala_diaria import ErrorValidacion, leer
    _sala_diaria(tmp_path, casos_piura=11)  # la semanal dice 11 y los indicadores 10
    with pytest.raises(ErrorValidacion):
        leer(tmp_path)


@pytest.mark.parametrize("anio", [2009, 2020, 2023, 2026])
def test_sala_diaria_semana_igual_que_el_etl(anio):
    from etl.sala_diaria import inicio_semana
    con = duckdb.connect()
    con.execute(PASOS[0])
    assert inicio_semana(anio, 1) == con.execute("SELECT inicio_se1(?)", [anio]).fetchone()[0]
