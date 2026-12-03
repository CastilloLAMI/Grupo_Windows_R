"""Detector de emociones faciales con un modelo de Hugging Face."""
import logging
import os

from src.preprocess import EMOCIONES, etiqueta_a_emocion as emocion_por_indice

MODELO_ID = "abhilash88/face-emotion-detection"
# Modelo ajustado por el equipo (73.0 % de exactitud frente a 71.7 % del original).
# Pesa ~330 MB y no está en GitHub: si la carpeta no existe, se usa el original.
RUTA_MODELO_AJUSTADO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                    "modelos", "modelo_emoticontigo")
ARCHIVO_CONFIGURACION = "config.json"
TAREA = "image-classification"
DECIMALES = 2
PREFIJO_ETIQUETA = "LABEL_"
TOP_K = len(EMOCIONES)


def a_porcentaje(puntaje):
    """Convierte un puntaje de 0-1 en porcentaje con 2 decimales."""
    return round(puntaje * 100, DECIMALES)


def es_modelo_local(ruta):
    """True si la carpeta tiene un modelo guardado (su config.json)."""
    return bool(ruta) and os.path.isfile(os.path.join(ruta, ARCHIVO_CONFIGURACION))


def elegir_modelo(ruta=None):
    """Decide qué modelo cargar.

    1. La ruta indicada (o la variable EMOTI_MODELO), si tiene un modelo.
    2. Si no se indicó ninguna, el modelo ajustado de modelos/modelo_emoticontigo, si existe.
    3. Si no, el modelo original de Hugging Face. Si se indicó una ruta que no
       existe, se avisa en el registro en lugar de fallar.
    """
    pedida = ruta or os.getenv("EMOTI_MODELO") or None
    if pedida:
        if es_modelo_local(pedida):
            return pedida
        logging.getLogger(__name__).warning(
            "No se encontró un modelo en %s; se usa el modelo original %s", pedida, MODELO_ID)
        return MODELO_ID
    return RUTA_MODELO_AJUSTADO if es_modelo_local(RUTA_MODELO_AJUSTADO) else MODELO_ID


def etiqueta_a_emocion(etiqueta):
    """Traduce una etiqueta del modelo (LABEL_0 a LABEL_6) al español."""
    if not etiqueta.startswith(PREFIJO_ETIQUETA):
        return etiqueta
    try:
        indice = int(etiqueta[len(PREFIJO_ETIQUETA):])
    except ValueError:
        return etiqueta
    if indice < 0 or indice >= len(EMOCIONES):
        return etiqueta
    return emocion_por_indice(indice)


class DetectorEmociones:
    """Envuelve el pipeline de clasificación de imágenes.

    `clasificador` es cualquier función que reciba una imagen y devuelva
    una lista como [{"label": "LABEL_3", "score": 0.9}, ...]. Si no se pasa,
    se carga el modelo de Hugging Face la primera vez que se usa.

    `ruta_modelo` permite usar una copia local del modelo. Si no se indica, se
    toma la variable EMOTI_MODELO, luego el modelo ajustado de la carpeta
    modelos/ y, si no está, el original de Hugging Face (ver elegir_modelo).
    """

    def __init__(self, clasificador=None, ruta_modelo=None):
        self.clasificador = clasificador
        self.ruta_modelo = ruta_modelo or os.getenv("EMOTI_MODELO") or None

    def cargar(self):
        if self.clasificador is None:
            from transformers import pipeline
            self.origen = elegir_modelo(self.ruta_modelo)
            logging.getLogger(__name__).info("Modelo de emociones: %s", self.origen)
            self.clasificador = pipeline(TAREA, model=self.origen, top_k=TOP_K)
        return self.clasificador

    def predecir(self, imagen):
        """Devuelve la emoción principal y el porcentaje de cada clase."""
        resultados = self.cargar()(imagen)
        if not resultados:
            raise ValueError("El modelo no devolvió resultados")
        ordenados = sorted(resultados, key=lambda r: r["score"], reverse=True)
        principal = ordenados[0]
        return {
            "emocion": etiqueta_a_emocion(principal["label"]),
            "confianza": a_porcentaje(principal["score"]),
            "todas": {
                etiqueta_a_emocion(r["label"]): a_porcentaje(r["score"])
                for r in ordenados
            },
        }
