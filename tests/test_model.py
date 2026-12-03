import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from src.model import (
    MODELO_ID, TAREA, TOP_K, a_porcentaje, DetectorEmociones, elegir_modelo, etiqueta_a_emocion,
)
from src.preprocess import EMOCIONES

RESPUESTA_FALSA = [
    {"label": "LABEL_4", "score": 0.1},
    {"label": "LABEL_3", "score": 0.85},
    {"label": "LABEL_6", "score": 0.05},
]


class TestPorcentajes(unittest.TestCase):

    def test_limites(self):
        self.assertEqual(a_porcentaje(0.0), 0.0)
        self.assertEqual(a_porcentaje(1.0), 100.0)

    def test_redondeo_a_dos_decimales(self):
        self.assertEqual(a_porcentaje(0.1234), 12.34)


class TestEtiquetas(unittest.TestCase):

    def test_traduce_las_siete_etiquetas(self):
        for indice, emocion in enumerate(EMOCIONES):
            with self.subTest(indice=indice):
                self.assertEqual(etiqueta_a_emocion(f"LABEL_{indice}"), emocion)

    def test_etiquetas_desconocidas_no_se_modifican(self):
        self.assertEqual(etiqueta_a_emocion("happy"), "happy")
        self.assertEqual(etiqueta_a_emocion("LABEL_9"), "LABEL_9")
        self.assertEqual(etiqueta_a_emocion("LABEL_x"), "LABEL_x")


class TestDetectorEmociones(unittest.TestCase):

    def test_emocion_principal(self):
        detector = DetectorEmociones(clasificador=lambda img: RESPUESTA_FALSA)
        resultado = detector.predecir("imagen")
        self.assertEqual(resultado["emocion"], "felicidad")
        self.assertEqual(resultado["confianza"], 85.0)

    def test_porcentajes_de_todas_las_clases(self):
        detector = DetectorEmociones(clasificador=lambda img: RESPUESTA_FALSA)
        todas = detector.predecir("imagen")["todas"]
        self.assertEqual(
            todas,
            {"felicidad": 85.0, "tristeza": 10.0, "neutral": 5.0},
        )

    def test_el_clasificador_recibe_la_imagen(self):
        clasificador = mock.Mock(return_value=RESPUESTA_FALSA)
        DetectorEmociones(clasificador=clasificador).predecir("rostro")
        clasificador.assert_called_once_with("rostro")

    def test_sin_resultados(self):
        detector = DetectorEmociones(clasificador=lambda img: [])
        with self.assertRaises(ValueError):
            detector.predecir("imagen")

    def test_carga_modelo_de_hugging_face(self):
        pipeline_falso = mock.Mock(return_value=lambda img: RESPUESTA_FALSA)
        falso = SimpleNamespace(pipeline=pipeline_falso)
        with (
            mock.patch.dict(sys.modules, {"transformers": falso}),
            mock.patch.dict(os.environ, {"EMOTI_MODELO": ""}),
            mock.patch("src.model.RUTA_MODELO_AJUSTADO", "/no/existe"),
        ):
            detector = DetectorEmociones()
            self.assertEqual(detector.predecir("imagen")["emocion"], "felicidad")
        pipeline_falso.assert_called_once_with(
            TAREA, model=MODELO_ID, top_k=TOP_K,
        )

    def test_usa_la_ruta_local_del_modelo(self):
        pipeline_falso = mock.Mock(return_value=lambda img: RESPUESTA_FALSA)
        falso = SimpleNamespace(pipeline=pipeline_falso)
        with tempfile.TemporaryDirectory() as carpeta, mock.patch.dict(sys.modules, {"transformers": falso}):
            open(os.path.join(carpeta, "config.json"), "w").close()
            detector = DetectorEmociones(ruta_modelo=carpeta)
            detector.predecir("imagen")
        pipeline_falso.assert_called_once_with(TAREA, model=carpeta, top_k=TOP_K)

    def test_devuelve_las_siete_emociones(self):
        respuesta = [
            {"label": f"LABEL_{indice}", "score": 1 / 7}
            for indice in range(7)
        ]
        detector = DetectorEmociones(clasificador=lambda img: respuesta)
        todas = detector.predecir("imagen")["todas"]
        self.assertEqual(set(todas), set(EMOCIONES))
        self.assertAlmostEqual(sum(todas.values()), 100.0, delta=0.5)

    def test_empate_conserva_el_orden(self):
        respuesta = [
            {"label": "LABEL_0", "score": 0.5},
            {"label": "LABEL_1", "score": 0.5},
        ]
        detector = DetectorEmociones(clasificador=lambda img: respuesta)
        self.assertEqual(detector.predecir("imagen")["emocion"], "enfado")

    def test_carga_una_sola_vez(self):
        clasificador = mock.Mock(return_value=RESPUESTA_FALSA)
        detector = DetectorEmociones(clasificador=clasificador)
        self.assertIs(detector.cargar(), clasificador)
        self.assertIs(detector.cargar(), clasificador)


class TestElegirModelo(unittest.TestCase):
    """El sistema usa el modelo ajustado si está; si no, el original de Hugging Face."""

    def setUp(self):
        self.carpeta = tempfile.TemporaryDirectory()
        self.ajustado = os.path.join(self.carpeta.name, "modelo_emoticontigo")
        os.makedirs(self.ajustado)
        open(os.path.join(self.ajustado, "config.json"), "w").close()

    def tearDown(self):
        self.carpeta.cleanup()

    def test_usa_el_modelo_ajustado_si_existe(self):
        with mock.patch("src.model.RUTA_MODELO_AJUSTADO", self.ajustado), \
                mock.patch.dict(os.environ, {"EMOTI_MODELO": ""}):
            self.assertEqual(elegir_modelo(), self.ajustado)

    def test_sin_modelo_ajustado_usa_el_original(self):
        with mock.patch("src.model.RUTA_MODELO_AJUSTADO", os.path.join(self.carpeta.name, "no-existe")), \
                mock.patch.dict(os.environ, {"EMOTI_MODELO": ""}):
            self.assertEqual(elegir_modelo(), MODELO_ID)

    def test_la_variable_de_entorno_tiene_prioridad(self):
        otro = os.path.join(self.carpeta.name, "otro")
        os.makedirs(otro)
        open(os.path.join(otro, "config.json"), "w").close()
        with mock.patch("src.model.RUTA_MODELO_AJUSTADO", self.ajustado), \
                mock.patch.dict(os.environ, {"EMOTI_MODELO": otro}):
            self.assertEqual(elegir_modelo(), otro)

    def test_ruta_pedida_que_no_existe_avisa_y_usa_el_original(self):
        with self.assertLogs("src.model", level="WARNING") as registro, \
                mock.patch.dict(os.environ, {"EMOTI_MODELO": ""}):
            self.assertEqual(elegir_modelo("/no/existe"), MODELO_ID)
        self.assertIn("/no/existe", registro.output[0])


if __name__ == "__main__":
    unittest.main()
