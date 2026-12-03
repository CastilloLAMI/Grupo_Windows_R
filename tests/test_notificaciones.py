import io
import json
import unittest
import urllib.error
from unittest.mock import patch

from src import notificaciones as n

CREDENCIALES = {"EMOTI_TELEGRAM_TOKEN": "123:abc", "EMOTI_TELEGRAM_CHAT": "999"}


class TestNotificaciones(unittest.TestCase):
    def setUp(self):
        n.reiniciar_espera()
        entorno = patch.dict("os.environ", CREDENCIALES)
        entorno.start()
        self.addCleanup(entorno.stop)

    def test_notifica_emocion_de_alerta_con_alta_confianza(self):
        self.assertTrue(n.debe_notificar("tristeza", 85))

    def test_no_notifica_felicidad(self):
        self.assertFalse(n.debe_notificar("felicidad", 95))

    def test_no_notifica_con_baja_confianza(self):
        self.assertFalse(n.debe_notificar("miedo", 40))

    def test_sin_credenciales_no_envia(self):
        with patch.dict("os.environ", {}, clear=True):
            self.assertFalse(n.enviar_telegram("hola"))

    @patch("src.notificaciones.threading.Thread")
    def test_sin_credenciales_no_lanza_el_aviso(self, mock_hilo):
        with patch.dict("os.environ", {}, clear=True):
            self.assertFalse(n.notificar_deteccion("tristeza", 90))
        mock_hilo.assert_not_called()

    @patch("src.notificaciones.threading.Thread")
    def test_notificar_deteccion_lanza_un_hilo(self, mock_hilo):
        self.assertTrue(n.notificar_deteccion("tristeza", 90, "en clase"))
        mock_hilo.assert_called_once()
        mock_hilo.return_value.start.assert_called_once()

    @patch("src.notificaciones.threading.Thread")
    def test_notificar_deteccion_no_envia_si_no_es_alerta(self, mock_hilo):
        self.assertFalse(n.notificar_deteccion("felicidad", 95))
        mock_hilo.assert_not_called()

    @patch("src.notificaciones.notificar_deteccion", return_value=True)
    def test_notificar_rostros_envia_un_solo_aviso(self, mock_aviso):
        rostros = [
            {"emocion": "tristeza", "confianza": 80},
            {"emocion": "miedo", "confianza": 95},
            {"emocion": "felicidad", "confianza": 99},
        ]
        self.assertTrue(n.notificar_rostros(rostros))
        mock_aviso.assert_called_once_with("miedo", 95, "en 2 rostro(s)", clase="")

    @patch("src.notificaciones.notificar_deteccion")
    def test_notificar_rostros_sin_alertas(self, mock_aviso):
        resultado = n.notificar_rostros(
            [{"emocion": "neutral", "confianza": 90}]
        )
        self.assertFalse(resultado)
        mock_aviso.assert_not_called()


class TestEsperaEntreAvisos(unittest.TestCase):
    """Con la cámara cada 5 s, el docente no debe recibir un mensaje cada 5 s."""

    def setUp(self):
        n.reiniciar_espera()
        entorno = patch.dict("os.environ", CREDENCIALES)
        entorno.start()
        self.addCleanup(entorno.stop)

    def test_el_primer_aviso_se_permite(self):
        self.assertTrue(n.reservar_aviso(ahora=1000))

    def test_dentro_de_la_espera_no_se_repite(self):
        n.reservar_aviso(ahora=1000)
        self.assertFalse(n.reservar_aviso(ahora=1000 + n.ESPERA_ENTRE_AVISOS_S - 1))

    def test_pasada_la_espera_se_vuelve_a_avisar(self):
        n.reservar_aviso(ahora=1000)
        self.assertTrue(n.reservar_aviso(ahora=1000 + n.ESPERA_ENTRE_AVISOS_S))

    @patch("src.notificaciones.threading.Thread")
    def test_lecturas_seguidas_envian_un_solo_aviso(self, mock_hilo):
        rostros = [{"emocion": "tristeza", "confianza": 85}]
        enviados = [n.notificar_rostros(rostros) for _ in range(5)]
        self.assertEqual(enviados, [True, False, False, False, False])
        mock_hilo.assert_called_once()


class TestMensaje(unittest.TestCase):
    def test_incluye_la_clase_y_el_detalle(self):
        texto = n.armar_mensaje("tristeza", 78.4, "en 2 rostro(s)", "5.º A · Matemática")
        self.assertEqual(
            texto,
            "EmotiContigo · 5.º A · Matemática: se detectó tristeza (78%) en 2 rostro(s). "
            "Es solo una observación de apoyo para el docente.",
        )

    def test_sin_clase(self):
        self.assertTrue(n.armar_mensaje("miedo", 90).startswith("EmotiContigo: se detectó miedo (90%)."))


class RespuestaFalsa(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class TestEnviarTelegram(unittest.TestCase):
    """El envío real a la API de Telegram, sin salir a internet."""

    @patch("src.notificaciones.urllib.request.urlopen")
    def test_envia_al_chat_con_el_token(self, mock_urlopen):
        mock_urlopen.return_value = RespuestaFalsa(json.dumps({"ok": True}).encode())
        self.assertTrue(n.enviar_telegram("hola", token="123:abc", chat_id="999"))
        url, datos = mock_urlopen.call_args.args[:2]
        self.assertEqual(url, "https://api.telegram.org/bot123:abc/sendMessage")
        self.assertIn(b"chat_id=999", datos)
        self.assertIn(b"text=hola", datos)

    @patch("src.notificaciones.urllib.request.urlopen")
    def test_token_incorrecto_queda_en_el_registro_sin_el_token(self, mock_urlopen):
        mock_urlopen.side_effect = urllib.error.HTTPError("url", 401, "Unauthorized", {}, None)
        with self.assertLogs("src.notificaciones", level="WARNING") as registro:
            self.assertFalse(n.enviar_telegram("hola", token="123:secreto", chat_id="999"))
        self.assertIn("401", registro.output[0])
        self.assertNotIn("secreto", registro.output[0])

    @patch("src.notificaciones.urllib.request.urlopen", side_effect=OSError("sin internet"))
    def test_sin_internet_no_detiene_la_app(self, _):
        with self.assertLogs("src.notificaciones", level="WARNING"):
            self.assertFalse(n.enviar_telegram("hola", token="123:abc", chat_id="999"))

    @patch("src.notificaciones.urllib.request.urlopen")
    def test_respuesta_que_no_es_json(self, mock_urlopen):
        mock_urlopen.return_value = RespuestaFalsa(b"<html>error</html>")
        with self.assertLogs("src.notificaciones", level="WARNING"):
            self.assertFalse(n.enviar_telegram("hola", token="123:abc", chat_id="999"))

    @patch("src.notificaciones.urllib.request.urlopen")
    def test_telegram_responde_ok_falso(self, mock_urlopen):
        mock_urlopen.return_value = RespuestaFalsa(json.dumps({"ok": False, "description": "chat not found"}).encode())
        with self.assertLogs("src.notificaciones", level="WARNING") as registro:
            self.assertFalse(n.enviar_telegram("hola", token="123:abc", chat_id="999"))
        self.assertIn("chat not found", registro.output[0])


if __name__ == "__main__":
    unittest.main()
