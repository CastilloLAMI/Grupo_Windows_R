"""Experimentos de ajuste fino del modelo de emociones (EmotiContigo).

Corre varias configuraciones del ajuste fino, una tras otra, con los mismos
datos y la misma semilla, y al final escribe una tabla comparativa. Sirve para
medir el efecto de cada decisión del entrenamiento:

    E0  modelo original, sin ajustar (línea base)
    E1  ajuste de referencia: pesos por clase + aumentos de datos, 3 épocas, tasa 2e-5
    E2  sin pesos por clase          -> ¿cuánto ayudan los pesos a las clases chicas (asco)?
    E3  sin aumentos de datos        -> ¿cuánto ayudan los aumentos a generalizar?
    E4  tasa de aprendizaje 5e-5     -> ¿una tasa más alta mejora o "olvida" lo aprendido?
    E5  5 épocas (opcional)          -> ¿entrenar más mejora o sobreajusta?

Uso (en la carpeta del proyecto, con el entorno .venv-entrenamiento activo):

    python notebooks/experimentos.py --prueba          # 300 imágenes, unos minutos: comprueba que todo funciona
    python notebooks/experimentos.py                   # E0 a E4 (en una RTX 4060, unas 2 horas)
    python notebooks/experimentos.py --solo E2 E5      # solo esos experimentos

Si se corta, al volver a ejecutarlo salta los experimentos que ya terminaron.
Resultados en notebooks/resultados/experimentos/: un JSON por experimento,
comparacion.md (tabla para el informe) y comparacion_f1.png (gráfico).
"""

import argparse
import json
import math
import os
import shutil
import time

import numpy as np

SEMILLA = 42
MODELO_BASE = "abhilash88/face-emotion-detection"
DATASET = "abhilash88/fer2013-enhanced"
EMOCIONES = ["enfado", "asco", "miedo", "felicidad", "tristeza", "sorpresa", "neutral"]
LOTE = 64
CARPETA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultados", "experimentos")
IMAGENES_PRUEBA = 300

EXPERIMENTOS = {
    "E0": {"nombre": "Modelo original (sin ajustar)", "entrenar": False},
    "E1": {"nombre": "Referencia: pesos + aumentos, 3 épocas, tasa 2e-5",
           "pesos": True, "aumentos": True, "epocas": 3, "tasa": 2e-5},
    "E2": {"nombre": "Sin pesos por clase", "pesos": False, "aumentos": True, "epocas": 3, "tasa": 2e-5},
    "E3": {"nombre": "Sin aumentos de datos", "pesos": True, "aumentos": False, "epocas": 3, "tasa": 2e-5},
    "E4": {"nombre": "Tasa de aprendizaje 5e-5", "pesos": True, "aumentos": True, "epocas": 3, "tasa": 5e-5},
    "E5": {"nombre": "5 épocas", "pesos": True, "aumentos": True, "epocas": 5, "tasa": 2e-5},
}
POR_DEFECTO = ["E0", "E1", "E2", "E3", "E4"]


# ---------- Datos y modelo (se pueden reemplazar en las pruebas) ----------

def cargar_datos(prueba):
    """FER2013 con su partición original (columna usage)."""
    from datasets import DatasetDict, concatenate_datasets, load_dataset

    crudo = load_dataset(DATASET)
    todo = concatenate_datasets([crudo[parte] for parte in crudo])
    datos = DatasetDict({
        "train": todo.filter(lambda uso: uso == "Training", input_columns="usage"),
        "validation": todo.filter(lambda uso: uso == "PublicTest", input_columns="usage"),
        "test": todo.filter(lambda uso: uso == "PrivateTest", input_columns="usage"),
    })
    if prueba:
        for parte in datos:
            datos[parte] = datos[parte].shuffle(seed=SEMILLA).select(range(IMAGENES_PRUEBA))
    return datos


def cargar_procesador():
    from transformers import ViTImageProcessor
    return ViTImageProcessor.from_pretrained(MODELO_BASE)


def cargar_modelo():
    from transformers import ViTForImageClassification
    modelo = ViTForImageClassification.from_pretrained(MODELO_BASE)
    modelo.config.id2label = {i: f"LABEL_{i}" for i in range(len(EMOCIONES))}
    modelo.config.label2id = {f"LABEL_{i}": i for i in range(len(EMOCIONES))}
    return modelo


# ---------- Preparación ----------

def a_imagen(pixeles):
    """Convierte la cadena de píxeles de FER2013 (48x48, gris) en imagen RGB."""
    from PIL import Image
    arreglo = np.array(pixeles.split(), dtype=np.uint8).reshape(48, 48)
    return Image.fromarray(arreglo).convert("RGB")


def transformaciones(procesador):
    from torchvision import transforms
    tamano = procesador.size["height"]
    normalizar = transforms.Normalize(mean=procesador.image_mean, std=procesador.image_std)
    con_aumentos = transforms.Compose([
        transforms.RandomResizedCrop(tamano, scale=(0.85, 1.0)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(10),
        transforms.ColorJitter(brightness=0.3, contrast=0.3),
        transforms.ToTensor(),
        normalizar,
    ])
    sin_aumentos = transforms.Compose([
        transforms.Resize((tamano, tamano)),
        transforms.ToTensor(),
        normalizar,
    ])
    return con_aumentos, sin_aumentos


def preparar(transformacion):
    def aplicar(lote):
        return {
            "pixel_values": [transformacion(a_imagen(p)) for p in lote["pixels"]],
            "labels": lote["emotion"],
        }
    return aplicar


def juntar(ejemplos):
    import torch
    return {
        "pixel_values": torch.stack([e["pixel_values"] for e in ejemplos]),
        "labels": torch.tensor([e["labels"] for e in ejemplos]),
    }


def pesos_por_clase(etiquetas):
    """Raíz del inverso de la frecuencia, normalizada a promedio 1 (como en el notebook)."""
    conteo = np.bincount(etiquetas, minlength=len(EMOCIONES)).astype(float)
    pesos = np.sqrt(conteo.sum() / np.maximum(conteo, 1))
    return pesos / pesos.mean()


# ---------- Métricas ----------

def calcular_metricas(prediccion):
    from sklearn.metrics import accuracy_score, f1_score
    etiquetas = prediccion.label_ids
    predichas = np.argmax(prediccion.predictions, axis=1)
    return {
        "exactitud": accuracy_score(etiquetas, predichas),
        "f1_macro": f1_score(etiquetas, predichas, average="macro"),
    }


def resumir_prueba(salida):
    from sklearn.metrics import classification_report, confusion_matrix
    etiquetas = salida.label_ids
    predichas = np.argmax(salida.predictions, axis=1)
    reporte = classification_report(
        etiquetas, predichas, labels=range(len(EMOCIONES)), target_names=EMOCIONES,
        output_dict=True, zero_division=0,
    )
    matriz = confusion_matrix(etiquetas, predichas, labels=range(len(EMOCIONES)), normalize="true")
    return {
        "exactitud": round(reporte["accuracy"], 4),
        "f1_macro": round(reporte["macro avg"]["f1-score"], 4),
        "f1_por_emocion": {e: round(reporte[e]["f1-score"], 4) for e in EMOCIONES},
        "matriz_confusion": np.round(matriz, 4).tolist(),
    }


# ---------- Entrenamiento ----------

def entorno():
    import torch
    cuda = torch.cuda.is_available()
    return {
        "dispositivo": "cuda" if cuda else "cpu",
        "gpu": torch.cuda.get_device_name(0) if cuda else "cpu",
        # 8 GB de memoria de video: lotes de 32 y 2 pasos acumulados (equivale a 64)
        "lote_gpu": 32 if cuda else 8,
    }


def argumentos(salida, cfg, datos, info, entrenar):
    from transformers import TrainingArguments
    lote_gpu = info["lote_gpu"]
    comunes = {
        "output_dir": salida,
        "per_device_eval_batch_size": lote_gpu,
        "fp16": info["dispositivo"] == "cuda",
        # En Windows, varios procesos de carga dentro de Python suelen colgarse
        "dataloader_num_workers": 0,
        "remove_unused_columns": False,
        "report_to": "none",
        "seed": SEMILLA,
    }
    if not entrenar:
        return TrainingArguments(**comunes)
    acumulacion = max(1, LOTE // lote_gpu)
    pasos = math.ceil(len(datos["train"]) / (lote_gpu * acumulacion)) * cfg["epocas"]
    return TrainingArguments(
        **comunes,
        num_train_epochs=cfg["epocas"],
        learning_rate=cfg["tasa"],
        per_device_train_batch_size=lote_gpu,
        gradient_accumulation_steps=acumulacion,
        warmup_steps=int(0.1 * pasos),
        weight_decay=0.01,
        eval_strategy="epoch",
        save_strategy="epoch",
        save_total_limit=1,
        load_best_model_at_end=True,
        metric_for_best_model="f1_macro",
        greater_is_better=True,
        logging_steps=50,
    )


def crear_entrenador(cfg, modelo, args, entrenamiento, validacion, pesos):
    import torch
    from transformers import Trainer

    class EntrenadorConPesos(Trainer):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            # La pérdida propia ya es un promedio: así Trainer la divide entre los pasos
            # acumulados. Si no, con 2 pasos acumulados los gradientes salen al doble.
            self.model_accepts_loss_kwargs = False

        def compute_loss(self, model, inputs, return_outputs=False, **kwargs):
            etiquetas = inputs.pop("labels")
            salidas = model(**inputs)
            peso = torch.tensor(pesos, dtype=torch.float, device=salidas.logits.device) if pesos is not None else None
            perdida = torch.nn.functional.cross_entropy(salidas.logits, etiquetas, weight=peso)
            return (perdida, salidas) if return_outputs else perdida

    return EntrenadorConPesos(model=modelo, args=args, train_dataset=entrenamiento, eval_dataset=validacion,
                              data_collator=juntar, compute_metrics=calcular_metricas)


def correr(clave, datos, procesador, info, prueba):
    from transformers import set_seed

    cfg = EXPERIMENTOS[clave]
    set_seed(SEMILLA)
    con_aumentos, sin_aumentos = transformaciones(procesador)
    entrenar = cfg.get("entrenar", True)
    salida = os.path.join(CARPETA, f"checkpoints_{clave}")
    inicio = time.time()

    modelo = cargar_modelo()
    args = argumentos(salida, cfg, datos, info, entrenar)
    validacion = datos["validation"].with_transform(preparar(sin_aumentos))
    prueba_ds = datos["test"].with_transform(preparar(sin_aumentos))
    curva = []
    if entrenar:
        entrenamiento = datos["train"].with_transform(preparar(con_aumentos if cfg["aumentos"] else sin_aumentos))
        pesos = pesos_por_clase(np.array(datos["train"]["emotion"])) if cfg["pesos"] else None
        entrenador = crear_entrenador(cfg, modelo, args, entrenamiento, validacion, pesos)
        entrenador.train()
        curva = [
            {"epoca": round(r["epoch"]), "f1_macro_validacion": round(r["eval_f1_macro"], 4),
             "exactitud_validacion": round(r["eval_exactitud"], 4)}
            for r in entrenador.state.log_history if "eval_f1_macro" in r
        ]
    else:
        entrenador = crear_entrenador(cfg, modelo, args, None, validacion, None)

    resultado = {
        "clave": clave,
        "nombre": cfg["nombre"],
        "configuracion": {k: v for k, v in cfg.items() if k != "nombre"},
        "modo_prueba": prueba,
        "imagenes": {parte: len(datos[parte]) for parte in datos},
        **info,
        "prueba": resumir_prueba(entrenador.predict(prueba_ds)),
        "curva_validacion": curva,
        "mejor_epoca": max(curva, key=lambda c: c["f1_macro_validacion"])["epoca"] if curva else None,
        "minutos": round((time.time() - inicio) / 60, 1),
    }
    shutil.rmtree(salida, ignore_errors=True)
    return resultado


# ---------- Comparación ----------

def tabla_comparativa(resultados):
    base = resultados.get("E0")
    filas = [
        "| Exp. | Configuración | Exactitud | F1 macro | Δ F1 vs E0 | "
        + " | ".join(f"F1 {e}" for e in EMOCIONES) + " | Mejor época | Minutos |",
        "|---" * (7 + len(EMOCIONES)) + "|",
    ]
    for clave in sorted(resultados):
        r = resultados[clave]
        p = r["prueba"]
        delta = f"{p['f1_macro'] - base['prueba']['f1_macro']:+.3f}" if base and clave != "E0" else "—"
        filas.append(
            f"| {clave} | {r['nombre']} | {p['exactitud'] * 100:.1f} % | {p['f1_macro']:.3f} | {delta} | "
            + " | ".join(f"{p['f1_por_emocion'][e]:.3f}" for e in EMOCIONES)
            + f" | {r['mejor_epoca'] or '—'} | {r['minutos']} |"
        )
    return "\n".join(filas)


def escribir_comparacion(resultados, carpeta=None):
    carpeta = carpeta or CARPETA
    primero = next(iter(resultados.values()))
    aviso = ("\n> **Corrida de prueba** con 300 imágenes por parte: los números no sirven para el informe.\n"
             if any(r["modo_prueba"] for r in resultados.values()) else "")
    texto = (
        "# Comparación de experimentos\n\n"
        f"GPU: {primero['gpu']} · Imágenes de prueba: {primero['imagenes']['test']} (PrivateTest de FER2013) · "
        f"Semilla: {SEMILLA}\n{aviso}\n"
        + tabla_comparativa(resultados)
        + "\n\nLa métrica principal es el **F1 macro**, que pesa igual a las 7 emociones.\n"
    )
    with open(os.path.join(carpeta, "comparacion.md"), "w", encoding="utf-8") as archivo:
        archivo.write(texto)
    dibujar_comparacion(resultados, carpeta)
    return texto


def dibujar_comparacion(resultados, carpeta=None):
    carpeta = carpeta or CARPETA
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    claves = sorted(resultados)
    ancho = 0.8 / len(claves)
    fig, eje = plt.subplots(figsize=(11, 4.5))
    for i, clave in enumerate(claves):
        valores = [resultados[clave]["prueba"]["f1_por_emocion"][e] for e in EMOCIONES]
        posiciones = [x + i * ancho for x in range(len(EMOCIONES))]
        eje.bar(posiciones, valores, ancho, label=f"{clave} (F1 macro {resultados[clave]['prueba']['f1_macro']:.3f})")
    eje.set_xticks([x + ancho * (len(claves) - 1) / 2 for x in range(len(EMOCIONES))], EMOCIONES)
    eje.set_ylim(0, 1)
    eje.set_ylabel("F1 en prueba")
    eje.set_title("F1 por emoción en cada experimento")
    eje.legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(os.path.join(carpeta, "comparacion_f1.png"), dpi=150)
    plt.close(fig)


def leer_resultados(carpeta=None):
    carpeta = carpeta or CARPETA
    resultados = {}
    for nombre in sorted(os.listdir(carpeta)):
        if nombre.endswith(".json"):
            with open(os.path.join(carpeta, nombre), encoding="utf-8") as archivo:
                dato = json.load(archivo)
            resultados[dato["clave"]] = dato
    return resultados


def principal(argv=None):
    parser = argparse.ArgumentParser(description="Experimentos de ajuste fino de EmotiContigo")
    parser.add_argument("--prueba", action="store_true", help="corrida rápida con 300 imágenes por parte")
    parser.add_argument("--solo", nargs="+", choices=sorted(EXPERIMENTOS), help="experimentos a correr")
    opciones = parser.parse_args(argv)

    global CARPETA
    if opciones.prueba:
        CARPETA = os.path.join(CARPETA, "prueba")
    os.makedirs(CARPETA, exist_ok=True)
    info = entorno()
    print(f"Dispositivo: {info['gpu']}")
    if info["dispositivo"] == "cpu" and not opciones.prueba:
        print("AVISO: no hay GPU con CUDA. Instala PyTorch con CUDA (notebooks/README.md); en CPU tardaría días.")

    datos = cargar_datos(opciones.prueba)
    procesador = cargar_procesador()
    for clave in opciones.solo or POR_DEFECTO:
        archivo = os.path.join(CARPETA, f"{clave}.json")
        if os.path.exists(archivo):
            print(f"{clave}: ya está hecho, se salta ({archivo})")
            continue
        print(f"\n===== {clave}: {EXPERIMENTOS[clave]['nombre']} =====")
        resultado = correr(clave, datos, procesador, info, opciones.prueba)
        with open(archivo, "w", encoding="utf-8") as salida:
            json.dump(resultado, salida, ensure_ascii=False, indent=2)
        print(f"{clave}: exactitud {resultado['prueba']['exactitud']:.3f} · "
              f"F1 macro {resultado['prueba']['f1_macro']:.3f} · {resultado['minutos']} min")

    print("\n" + escribir_comparacion(leer_resultados()))
    print(f"Resultados en {CARPETA}")


if __name__ == "__main__":
    principal()
