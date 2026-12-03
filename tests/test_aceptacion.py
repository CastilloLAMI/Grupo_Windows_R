"""Pruebas de aceptación (ATDD) de EmotiContigo.

Cada prueba verifica un criterio de aceptación del Product Backlog
(docs/scrum/product-backlog.md) desde el punto de vista del docente, usando
la API como la usa la página web. Se escriben con la forma:

    Dado    <situación inicial>
    Cuando  <acción del docente>
    Entonces <resultado esperado>

El nombre de cada prueba empieza con el PBI y el número del criterio
(por ejemplo, PBI-14 criterio 1 -> test_pbi14_c1_...). La cámara, el detector
de rostros y el modelo se simulan para que las pruebas no necesiten hardware.
"""

import io
import os
import tempfile
import unittest
from unittest import mock

from PIL import Image

from src import alcance
from src.app import crear_app
from src.camara import DetectorRostros
from src.notificaciones import debe_notificar
from src.preprocess import EMOCIONES


class ModeloFalso:
    """Simula el modelo: siempre ve la misma emoción con 80 % de confianza."""

    def __init__(self, emocion="felicidad"):
        self.emocion = emocion

    def predecir(self, imagen):
        todas = {e: (80.0 if e == self.emocion else round(20 / 6, 2)) for e in EMOCIONES}
        return {"emocion": self.emocion, "confianza": 80.0, "todas": todas}


class AulaFalsa:
    """Simula el clasificador Haar: un rostro cerca de la cámara y otro al fondo (40x40 px)."""

    def detectMultiScale(self, gris, scaleFactor, minNeighbors, minSize):
        cerca = (20, 20, 120, 120)
        lejos = (400, 60, 40, 40)
        # Un rostro solo se detecta si no es más chico que el mínimo configurado
        return [caja for caja in (cerca, lejos) if caja[2] >= minSize[0] and caja[3] >= minSize[1]]


def foto(nombre="foto.jpg", ancho=640, alto=480):
    buffer = io.BytesIO()
    Image.new("RGB", (ancho, alto), (120, 120, 120)).save(buffer, format="JPEG")
    buffer.seek(0)
    return (buffer, nombre)


class BaseAceptacion(unittest.TestCase):
    """El sistema completo (API + base de datos) con la cámara y el modelo simulados."""

    emocion = "felicidad"

    def setUp(self):
        self.carpeta = tempfile.TemporaryDirectory()
        ruta_bd = os.path.join(self.carpeta.name, "aula.db")
        app = crear_app(detector=ModeloFalso(self.emocion), ruta_bd=ruta_bd,
                        detector_rostros=DetectorRostros(AulaFalsa()))
        self.app = app
        self.docente = app.test_client()

    def tearDown(self):
        self.carpeta.cleanup()

    def iniciar_clase(self, curso="Matemática", grado="5.º A"):
        return self.docente.post("/sesiones", json={"curso": curso, "grado_seccion": grado, "docente": "Prof. Ana"})


class TestPBI10SesionesDeClase(BaseAceptacion):
    """PBI-10: Como docente quiero registrar cada clase como una sesión para ver sus resultados por separado."""

    def test_pbi10_c1_iniciar_sesion_con_curso_y_grado(self):
        # Dado que no hay ninguna clase en curso
        # Cuando el docente inicia una sesión con curso y grado
        respuesta = self.iniciar_clase()
        # Entonces la sesión queda abierta con esos datos
        self.assertEqual(respuesta.status_code, 201)
        sesion = respuesta.get_json()
        self.assertEqual((sesion["curso"], sesion["grado_seccion"], sesion["fin"]), ("Matemática", "5.º A", None))

    def test_pbi10_c2_curso_obligatorio(self):
        # Dado el formulario de sesión
        # Cuando el docente intenta iniciar la clase sin curso
        respuesta = self.docente.post("/sesiones", json={"curso": "", "grado_seccion": "5.º A"})
        # Entonces el sistema no la crea y explica el motivo
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("error", respuesta.get_json())

    def test_pbi10_c3_cerrar_sesion(self):
        # Dado una clase en curso
        sesion_id = self.iniciar_clase().get_json()["id"]
        # Cuando el docente la cierra
        respuesta = self.docente.post(f"/sesiones/{sesion_id}/cerrar")
        # Entonces queda cerrada y ya no hay clase en vivo
        self.assertEqual(respuesta.status_code, 200)
        self.assertIsNotNone(respuesta.get_json()["fin"])
        self.assertIsNone(self.docente.get("/en-vivo").get_json()["sesion"])


class TestPBI02AnalizarImagen(BaseAceptacion):
    """PBI-02: Como docente quiero analizar una foto para conocer la expresión que muestra."""

    def test_pbi02_c1_foto_valida_muestra_emocion_y_porcentajes(self):
        # Dado una clase en curso
        self.iniciar_clase()
        # Cuando el docente sube una foto jpg
        respuesta = self.docente.post("/predecir", data={"imagen": foto()})
        # Entonces ve la emoción principal y el porcentaje de las 7 emociones
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.get_json()
        self.assertEqual(datos["emocion"], "felicidad")
        self.assertEqual(set(datos["todas"]), set(EMOCIONES))

    def test_pbi02_c2_archivo_que_no_es_imagen(self):
        # Dado un archivo de texto
        archivo = (io.BytesIO(b"no soy una imagen"), "notas.txt")
        # Cuando el docente lo sube como foto
        respuesta = self.docente.post("/predecir", data={"imagen": archivo})
        # Entonces recibe un mensaje de error claro y el sistema sigue funcionando
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("error", respuesta.get_json())
        self.assertEqual(self.docente.get("/salud").status_code, 200)

    def test_pbi02_c3_el_resultado_queda_en_el_historial(self):
        # Dado una clase en curso
        self.iniciar_clase()
        # Cuando el docente analiza una foto
        self.docente.post("/predecir", data={"imagen": foto()})
        # Entonces el análisis aparece en el historial
        historial = self.docente.get("/historial").get_json()
        self.assertEqual(len(historial), 1)
        self.assertEqual(historial[0]["emocion"], "felicidad")


class TestPBI14CamaraEnVivo(BaseAceptacion):
    """PBI-14: Como docente quiero usar la cámara desde la página del contenedor para ver al grupo en vivo."""

    def test_pbi14_c1_cuadro_con_recuadros_y_resumen(self):
        # Dado una clase en curso y la cámara encendida
        self.iniciar_clase()
        # Cuando llega un cuadro de la cámara
        respuesta = self.docente.post("/analizar-cuadro", data={"imagen": foto("camara1.jpg")})
        # Entonces ve un recuadro por rostro, la emoción predominante y la distribución del grupo
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.get_json()
        self.assertEqual(datos["total_rostros"], len(datos["rostros"]))
        self.assertTrue(all(len(rostro["caja"]) == 4 for rostro in datos["rostros"]))
        self.assertEqual(datos["predominante"], "felicidad")
        self.assertAlmostEqual(sum(datos["distribucion"].values()), 100.0, places=0)

    def test_pbi14_c2_sin_sesion_no_analiza(self):
        # Dado que no hay una clase en curso
        # Cuando llega un cuadro de la cámara
        respuesta = self.docente.post("/analizar-cuadro", data={"imagen": foto()})
        # Entonces el sistema pide iniciar la sesión primero
        self.assertEqual(respuesta.status_code, 409)
        self.assertIn("sesión", respuesta.get_json()["error"])

    def test_pbi14_c3_no_se_guardan_imagenes(self):
        # Dado una clase en curso
        self.iniciar_clase()
        # Cuando se analiza un cuadro de la cámara
        self.docente.post("/analizar-cuadro", data={"imagen": foto()})
        # Entonces el historial guarda solo emociones y porcentajes, nunca la imagen
        registro = self.docente.get("/historial").get_json()[0]
        self.assertFalse(any("imagen" in clave or "foto" in clave for clave in registro))


class TestPBI15DosCamarasYObservador(BaseAceptacion):
    """PBI-15: Como docente quiero usar 2 cámaras y seguir la clase desde mi PC (observación del docente)."""

    def test_pbi15_c1_dos_camaras_son_una_lectura_del_aula(self):
        # Dado una clase en curso con 2 cámaras
        sesion_id = self.iniciar_clase().get_json()["id"]
        # Cuando llega un cuadro de cada cámara
        respuesta = self.docente.post("/analizar-cuadro", data={"imagen": [foto("camara1.jpg"), foto("camara2.jpg")]})
        # Entonces los rostros de ambas se suman en una sola lectura, cada uno con su cámara
        datos = respuesta.get_json()
        por_camara = [cuadro["total_rostros"] for cuadro in datos["cuadros"]]
        self.assertEqual(datos["total_rostros"], sum(por_camara))
        self.assertEqual({rostro["camara"] for rostro in datos["rostros"]}, {0, 1})
        self.assertEqual(self.docente.get(f"/estadisticas?sesion_id={sesion_id}").get_json()["lecturas"], 1)

    def test_pbi15_c2_maximo_dos_camaras(self):
        # Dado una clase en curso
        self.iniciar_clase()
        # Cuando llegan 3 cuadros a la vez
        respuesta = self.docente.post("/analizar-cuadro", data={"imagen": [foto(), foto(), foto()]})
        # Entonces el sistema lo rechaza con un mensaje claro
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("hasta 2", respuesta.get_json()["error"])

    def test_pbi15_c3_observador_ve_el_resumen_sin_video(self):
        # Dado una clase en curso con lecturas de la cámara del aula
        self.iniciar_clase()
        self.docente.post("/analizar-cuadro", data={"imagen": foto()})
        # Cuando el docente entra desde otra PC (modo observador)
        datos = self.docente.get("/en-vivo").get_json()
        # Entonces ve la sesión y la última lectura del grupo, sin ninguna imagen
        self.assertEqual(datos["sesion"]["curso"], "Matemática")
        ultima = datos["lecturas"][0]
        self.assertEqual(ultima["predominante"], "felicidad")
        self.assertNotIn("imagen", ultima)


class TestPBI16MasRostros(BaseAceptacion):
    """PBI-16: Como docente quiero que capte más rostros a la vez, también los del fondo del aula."""

    def test_pbi16_c1_detecta_rostros_lejanos(self):
        # Dado un aula con un estudiante cerca de la cámara y otro al fondo (rostro de 40x40 px)
        self.iniciar_clase()
        # Cuando se analiza el cuadro
        datos = self.docente.post("/analizar-cuadro", data={"imagen": foto()}).get_json()
        # Entonces se detectan los dos
        self.assertEqual(datos["total_rostros"], 2)


class TestPBI03EstadisticasEHistorial(BaseAceptacion):
    """PBI-03: Como docente quiero ver estadísticas e historial para observar tendencias del grupo."""

    def test_pbi03_c1_estadisticas_de_la_sesion(self):
        # Dado una clase con 2 lecturas de la cámara
        sesion_id = self.iniciar_clase().get_json()["id"]
        for _ in range(2):
            self.docente.post("/analizar-cuadro", data={"imagen": foto()})
        # Cuando el docente consulta las estadísticas de la sesión
        datos = self.docente.get(f"/estadisticas?sesion_id={sesion_id}").get_json()
        # Entonces ve el total de detecciones, las lecturas y el conteo por emoción
        self.assertEqual((datos["total"], datos["lecturas"]), (4, 2))
        self.assertEqual(datos["por_emocion"]["felicidad"], 4)

    def test_pbi03_c2_historial_con_limite_valido(self):
        # Dado el historial
        # Cuando se piden más de 100 registros de una vez
        respuesta = self.docente.get("/historial?limite=1000")
        # Entonces el sistema lo rechaza para no saturar la API
        self.assertEqual(respuesta.status_code, 400)


class TestPBI01AlcanceEtico(BaseAceptacion):
    """PBI-01: Como institución queremos que el sistema apoye al docente sin evaluar a los estudiantes."""

    def test_pbi01_c1_solo_rutas_del_alcance(self):
        # Dado el sistema en funcionamiento
        # Cuando se revisan todas sus rutas
        violaciones = alcance.validar_rutas(self.app)
        # Entonces ninguna sale del alcance aprobado (no hay rutas de notas ni de evaluación)
        self.assertEqual(violaciones, [])

    def test_pbi01_c2_no_emite_diagnosticos(self):
        # Dado una respuesta que afirma que un estudiante "no aprendió"
        # Cuando el sistema la valida
        violaciones = alcance.validar_respuesta("El estudiante no aprendió la lección")
        # Entonces la marca como fuera de alcance
        self.assertTrue(violaciones)


class TestPBI13AvisosTelegram(BaseAceptacion):
    """PBI-13: Como docente quiero recibir un aviso si se observa tristeza, miedo o enfado."""

    def test_pbi13_c1_avisa_solo_emociones_de_alerta_con_alta_confianza(self):
        # Dado una detección con alta confianza
        # Cuando la emoción es tristeza, miedo o enfado, entonces se avisa; si es felicidad, no
        self.assertTrue(all(debe_notificar(emocion, 80) for emocion in ("tristeza", "miedo", "enfado")))
        self.assertFalse(debe_notificar("felicidad", 99))
        # y con baja confianza tampoco se avisa
        self.assertFalse(debe_notificar("tristeza", 40))


class TestPBI13AvisoAlDetectar(BaseAceptacion):
    emocion = "tristeza"

    @mock.patch("src.notificaciones.notificar_deteccion", return_value=True)
    def test_pbi13_c2_la_camara_dispara_un_solo_aviso_por_lectura(self, aviso):
        # Dado una clase en curso donde la cámara ve 2 rostros tristes
        self.iniciar_clase()
        # Cuando se analiza el cuadro
        self.docente.post("/analizar-cuadro", data={"imagen": foto()})
        # Entonces se envía un único aviso, sin imágenes
        aviso.assert_called_once()
        self.assertEqual(aviso.call_args.args[0], "tristeza")


if __name__ == "__main__":
    unittest.main()
