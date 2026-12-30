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
