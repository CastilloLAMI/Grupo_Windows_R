"""Avisos al docente por Telegram cuando se observa tristeza, miedo o enfado.

El aviso es solo una observación de apoyo: no lleva imágenes ni datos que
identifiquen al estudiante. Se activa con las variables EMOTI_TELEGRAM_TOKEN y
EMOTI_TELEGRAM_CHAT; sin ellas, la aplicación funciona igual y no envía nada.
"""
import json
import logging
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

EMOCIONES_ALERTA = {"tristeza", "miedo", "enfado"}
UMBRAL_CONFIANZA = 70.0
# Con la cámara analizando cada 5 s, sin una pausa llegaría un mensaje cada 5 s
ESPERA_ENTRE_AVISOS_S = 120
TIEMPO_LIMITE_S = 10
URL_API = "https://api.telegram.org/bot{token}/sendMessage"

registro = logging.getLogger(__name__)
_candado = threading.Lock()
_ultimo_aviso = None


def configurar_registro():
    """Muestra en consola los mensajes del sistema (modelo cargado, avisos y errores).

    No hace nada si ya hay un registro configurado (por ejemplo, el de gunicorn).
    """
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def debe_notificar(emocion, confianza):
    return emocion in EMOCIONES_ALERTA and confianza >= UMBRAL_CONFIANZA


def credenciales():
    """(token, chat_id) de las variables de entorno, o (None, None) si falta alguna."""
    token = os.environ.get("EMOTI_TELEGRAM_TOKEN", "").strip()
    chat_id = os.environ.get("EMOTI_TELEGRAM_CHAT", "").strip()
    return (token, chat_id) if token and chat_id else (None, None)


def reservar_aviso(ahora=None):
    """True si ya pasó la espera desde el último aviso; en ese caso, lo registra."""
    global _ultimo_aviso
    ahora = time.monotonic() if ahora is None else ahora
    with _candado:
        if _ultimo_aviso is not None and ahora - _ultimo_aviso < ESPERA_ENTRE_AVISOS_S:
            return False
        _ultimo_aviso = ahora
        return True


def reiniciar_espera():
    """Olvida el último aviso (lo usan las pruebas)."""
    global _ultimo_aviso
    with _candado:
        _ultimo_aviso = None


def enviar_telegram(mensaje, token=None, chat_id=None):
    """Envía el mensaje y devuelve True si Telegram lo aceptó.

    Si falla, deja el motivo en el registro (sin el token) y devuelve False:
    la aplicación nunca se detiene por un aviso.
    """
    if not token or not chat_id:
        token, chat_id = credenciales()
    if not token:
        return False
    datos = urllib.parse.urlencode({"chat_id": chat_id, "text": mensaje}).encode()
    try:
        with urllib.request.urlopen(URL_API.format(token=token), datos, timeout=TIEMPO_LIMITE_S) as respuesta:
            cuerpo = json.load(respuesta)
    except urllib.error.HTTPError as error:
        # 401: token incorrecto · 400: chat_id incorrecto o nadie le escribió antes al bot
        registro.warning("Telegram rechazó el aviso (HTTP %s). Revisa el token y el chat_id.", error.code)
        return False
    except (OSError, ValueError) as error:
        registro.warning("No se pudo enviar el aviso por Telegram: %s", type(error).__name__)
        return False
    if not cuerpo.get("ok", False):
        registro.warning("Telegram no aceptó el aviso: %s", cuerpo.get("description", "sin detalle"))
        return False
    return True


def armar_mensaje(emocion, confianza, detalle="", clase=""):
    origen = f"EmotiContigo · {clase}" if clase else "EmotiContigo"
    texto = f"{origen}: se detectó {emocion} ({confianza:.0f}%)"
    if detalle:
        texto += f" {detalle}"
    return texto + ". Es solo una observación de apoyo para el docente."


def notificar_deteccion(emocion, confianza, detalle="", clase=""):
    """Envía el aviso en segundo plano. Devuelve True si se lanzó el envío.

    No se envía si la emoción no es de alerta, si Telegram no está configurado
    o si no pasó la espera desde el último aviso.
    """
    if not debe_notificar(emocion, confianza):
        return False
    if credenciales() == (None, None):
        return False
    if not reservar_aviso():
        registro.info("Aviso de %s omitido: no pasaron %s s desde el anterior", emocion, ESPERA_ENTRE_AVISOS_S)
        return False
    texto = armar_mensaje(emocion, confianza, detalle, clase)
    threading.Thread(target=enviar_telegram, args=(texto,), daemon=True).start()
    return True


def notificar_rostros(rostros, clase=""):
    """Envía un solo aviso por lectura (el rostro de mayor confianza)."""
    alertas = [r for r in rostros if debe_notificar(r["emocion"], r["confianza"])]
    if not alertas:
        return False
    mayor = max(alertas, key=lambda r: r["confianza"])
    return notificar_deteccion(mayor["emocion"], mayor["confianza"], f"en {len(alertas)} rostro(s)", clase=clase)
