import pandas as pd
import pytest

from lukas.config import nombres_categorias
from lukas.ml import datos
from lukas.ml.categorizador import Categorizador
from lukas.ml.entrenar import entrenar
from lukas.ml.evaluacion import evaluar_puerta

# Datos ------------------------------------------------------------------------


def test_validar_acepta_datos_correctos(df_crudo):
    datos.validar(df_crudo, min_por_categoria=50)


def test_validar_rechaza_columnas_faltantes(df_crudo):
    with pytest.raises(datos.ErrorDatos, match="Faltan columnas"):
        datos.validar(df_crudo.drop(columns="category"))


def test_validar_rechaza_categorias_desconocidas(df_crudo):
    df_crudo.loc[0, "category"] = "Crypto"
    with pytest.raises(datos.ErrorDatos, match="desconocidas"):
        datos.validar(df_crudo, min_por_categoria=1)


def test_validar_rechaza_pocas_filas(df_crudo):
    with pytest.raises(datos.ErrorDatos, match="menos de"):
        datos.validar(df_crudo.head(70), min_por_categoria=50)


def test_preparar_traduce_y_quita_duplicados(df_crudo):
    df = pd.concat([df_crudo, df_crudo.head(5)])
    preparado = datos.preparar(df)
    assert len(preparado) == len(df_crudo)
    assert set(preparado["categoria"]) == {"Mercado", "Restaurantes", "Ingresos"}


def test_huella_es_estable(df_crudo):
    a = datos.preparar(df_crudo)
    assert datos.huella(a) == datos.huella(a.sample(frac=1, random_state=1))


def test_dividir_es_estratificado_y_sin_fugas():
    df = datos.preparar(datos.cargar("muestra")[0])
    entreno, val, prueba = datos.dividir(df)
    assert len(entreno) + len(val) + len(prueba) == len(df)
    assert not set(entreno["texto"]) & set(prueba["texto"])
    assert set(prueba["categoria"]) == set(nombres_categorias())


def test_muestra_del_repo_cumple_el_contrato():
    crudo, _ = datos.cargar("muestra")
    datos.validar(crudo)


# Categorizador ----------------------------------------------------------------


def test_categorizador_usa_reglas_antes_que_el_modelo(modelo_muestra):
    modelo, _ = modelo_muestra
    r = Categorizador(modelo=modelo).categorizar("COMPRA EN EXITO CALI", -10_000)
    assert (r.categoria, r.fuente, r.confianza) == ("Mercado", "regla", 1.0)


def test_categorizador_usa_el_modelo_sin_regla(modelo_muestra):
    modelo, _ = modelo_muestra
    r = Categorizador(modelo=modelo).categorizar("SHELL OIL 57444", -50_000)
    assert r.fuente == "modelo" and r.categoria in nombres_categorias() and 0 < r.confianza <= 1


def test_categorizador_marca_para_revision_la_baja_confianza(modelo_muestra):
    modelo, _ = modelo_muestra
    r = Categorizador(modelo=modelo, umbral=1.01).categorizar("XYZ DESCONOCIDO", -1)
    assert r.requiere_revision


def test_categorizador_sin_modelo_no_falla():
    r = Categorizador(modelo=None).categorizar("XYZ DESCONOCIDO", -1)
    assert (r.categoria, r.fuente, r.requiere_revision) == ("Sin categoría", "ninguna", True)


# Puerta de calidad y pipeline -------------------------------------------------


def test_puerta_de_calidad():
    puerta = {"f1_macro_min": 0.85, "latencia_p95_ms_max": 200}
    assert evaluar_puerta({"test_f1_macro": 0.9, "latencia_p95_ms": 10}, puerta) == (True, [])
    pasa, motivos = evaluar_puerta({"test_f1_macro": 0.8, "latencia_p95_ms": 300}, puerta)
    assert not pasa and len(motivos) == 2


def test_pipeline_registra_y_promueve_solo_si_pasa_la_puerta():
    from mlflow import MlflowClient

    candidatos = ["nb_palabras", "lr_palabras"]
    puerta_baja = {"f1_macro_min": 0.5, "latencia_p95_ms_max": 1000}

    primero = entrenar("muestra", candidatos=candidatos, puerta=puerta_baja)
    assert primero["puerta_calidad"] == "aprobada"
    assert primero["version_registrada"] == "1" and primero["promovido_a_champion"]

    segundo = entrenar("muestra", candidatos=candidatos, puerta=puerta_baja)
    assert segundo["f1_champion_anterior"] == pytest.approx(segundo["metricas_final"]["test_f1_macro"])
    assert segundo["promovido_a_champion"]  # igual desempeño: se promueve el más reciente

    imposible = entrenar("muestra", candidatos=candidatos, puerta={"f1_macro_min": 1.01, "latencia_p95_ms_max": 1000})
    assert imposible["puerta_calidad"].startswith("rechazada") and imposible["version_registrada"] is None

    alias = MlflowClient().get_model_version_by_alias("lukas-categorizador", "champion")
    assert str(alias.version) == "2"
