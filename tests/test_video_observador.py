"""Pruebas del video opcional para el docente que observa desde otra PC.

La PC del aula decide si comparte el video. El cuadro vive solo en memoria,
nunca se guarda en la base de datos y deja de mostrarse a los 30 s o al
cerrar la sesión.
"""

import unittest
from unittest import mock

from tests.test_aceptacion import BaseAceptacion, foto


class TestVideoObservador(BaseAceptacion):

    def compartir(self, compartir=True):
        datos = {"imagen": foto("camara1.jpg")}
        if compartir:
            datos["compartir"] = "1"
        return self.docente.post("/analizar-cuadro", data=datos)

    def test_sin_compartir_el_observador_no_ve_video(self):
        self.iniciar_clase()
        self.compartir(False)
        self.assertIsNone(self.docente.get("/en-vivo").get_json()["video"])
        self.assertEqual(self.docente.get("/en-vivo/cuadro").status_code, 204)

    def test_al_compartir_el_observador_ve_el_cuadro_y_los_recuadros(self):
        self.iniciar_clase()
        self.compartir()
        video = self.docente.get("/en-vivo").get_json()["video"]
        self.assertEqual(len(video), 1)
        self.assertEqual((video[0]["ancho"], video[0]["alto"]), (640, 480))
        self.assertTrue(video[0]["rostros"])
        self.assertTrue(all(len(r["caja"]) == 4 for r in video[0]["rostros"]))
        respuesta = self.docente.get("/en-vivo/cuadro")
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.mimetype, "image/jpeg")
        self.assertEqual(respuesta.headers["Cache-Control"], "no-store")

    def test_con_dos_camaras_el_observador_ve_las_dos(self):
        self.iniciar_clase()
        self.docente.post("/analizar-cuadro", data={
            "imagen": [foto("camara1.jpg"), foto("camara2.jpg", ancho=800, alto=600)], "compartir": "1"})
        video = self.docente.get("/en-vivo").get_json()["video"]
        self.assertEqual([(c["ancho"], c["alto"]) for c in video], [(640, 480), (800, 600)])
        self.assertEqual(self.docente.get("/en-vivo/cuadro/1").status_code, 200)
        self.assertEqual(self.docente.get("/en-vivo/cuadro/2").status_code, 204)

    def test_dejar_de_compartir_borra_el_cuadro(self):
        self.iniciar_clase()
        self.compartir()
        self.compartir(False)
        self.assertEqual(self.docente.get("/en-vivo/cuadro").status_code, 204)

    def test_el_cuadro_vence_a_los_30_segundos(self):
        self.iniciar_clase()
        with mock.patch("src.app.time.monotonic", return_value=1000.0):
            self.compartir()
        with mock.patch("src.app.time.monotonic", return_value=1031.0):
            self.assertEqual(self.docente.get("/en-vivo/cuadro").status_code, 204)
            self.assertIsNone(self.docente.get("/en-vivo").get_json()["video"])

    def test_al_cerrar_la_sesion_ya_no_hay_video(self):
        respuesta = self.iniciar_clase()
        self.compartir()
        self.docente.post(f"/sesiones/{respuesta.get_json()['id']}/cerrar")
        self.assertEqual(self.docente.get("/en-vivo/cuadro").status_code, 204)

    def test_el_cuadro_no_se_guarda_en_el_historial(self):
        self.iniciar_clase()
        self.compartir()
        registro = self.docente.get("/historial").get_json()[0]
        self.assertNotIn("imagen", registro)
        self.assertNotIn("jpeg", registro)


if __name__ == "__main__":
    unittest.main()
