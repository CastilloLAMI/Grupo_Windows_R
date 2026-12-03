# Entrenamiento del modelo de emociones

[![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/CastilloLAMI/Grupo_Windows_R/blob/main/notebooks/entrenamiento_emociones.ipynb)

El notebook `entrenamiento_emociones.ipynb`:

1. Evalúa el modelo actual (`abhilash88/face-emotion-detection`, ViT-Base ya entrenado con FER2013) sobre la parte de prueba original de FER2013 (PrivateTest).
2. Lo ajusta (fine-tuning) unas épocas más, con pesos por clase (para *asco*, *miedo* y *enfado*, que tienen pocas imágenes) y aumentos de datos.
3. Compara los dos modelos (exactitud, F1 macro, F1 por emoción y matrices de confusión) y guarda el modelo nuevo.

Datos: [`abhilash88/fer2013-enhanced`](https://huggingface.co/datasets/abhilash88/fer2013-enhanced) en Hugging Face (FER2013 con partes de entrenamiento, validación y prueba). No hace falta cuenta de Kaggle.

## Pasos en Google Colab

1. Abre el notebook en Google Colab con el botón de arriba (o en Colab: *Archivo → Abrir notebook → GitHub* y pega la URL del repositorio).
2. Activa la GPU: *Entorno de ejecución → Cambiar tipo de entorno de ejecución → T4 GPU*.
3. **Corrida de prueba:** en la celda de configuración pon `MODO_PRUEBA = True` y ejecuta todo (*Entorno de ejecución → Ejecutar todo*). Usa 300 imágenes por parte y tarda unos minutos; sirve para comprobar que nada falla.
4. **Corrida real:** pon `MODO_PRUEBA = False`, reinicia el entorno y vuelve a ejecutar todo. Con una T4 tarda aproximadamente 20–40 minutos. No cierres la pestaña mientras entrena.
5. Al final se descargan dos archivos:
   - `resultados.zip`: `metricas.json` y las matrices de confusión (`.png`).
   - `modelo_emoticontigo.zip`: el modelo ajustado (~330 MB).

## Pasos en tu PC con GPU NVIDIA (por ejemplo, RTX 4060)

Entrenar en tu PC evita los límites de tiempo de Colab y suele ser más rápido. El mismo notebook detecta que no está en Colab y se ajusta solo:

- **Lote de 32 con 2 pasos acumulados**, en lugar de lotes de 64. Una GPU de 8 GB puede quedarse sin memoria con 64; acumulando 2 pasos el resultado equivale a un lote de 64.
- **Carga de datos en un solo proceso** (`dataloader_num_workers=0`), porque en Windows varios procesos dentro de Jupyter suelen colgarse.
- **Guarda el modelo en `modelos/modelo_emoticontigo`**, donde lo busca la aplicación. No hay que descomprimir nada.

**Requisitos:** driver de NVIDIA actualizado (`nvidia-smi` debe mostrar tu tarjeta), Python 3.11 o 3.12, unos 10 GB libres en disco y conexión a internet la primera vez (descarga el dataset y el modelo de Hugging Face).

1. En PowerShell, dentro de la carpeta del proyecto, crea un entorno aparte para el entrenamiento y actívalo:

   ```powershell
   py -3.11 -m venv .venv-entrenamiento
   .\.venv-entrenamiento\Scripts\Activate.ps1
   ```
2. Instala **PyTorch con CUDA**. El `torch` normal de pip no usa la GPU. Si `nvidia-smi` muestra *CUDA 13.x*, usa el índice `cu130`; si no, copia el comando de [pytorch.org](https://pytorch.org/get-started/locally/) eligiendo *Windows + Pip + CUDA*.

   ```powershell
   pip install torch torchvision --index-url https://download.pytorch.org/whl/cu130
   python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"
   ```
   La segunda línea debe mostrar `True` y el nombre de tu tarjeta.
3. Instala el resto: `pip install -r requirements-entrenamiento.txt`.
4. Abre `notebooks/entrenamiento_emociones.ipynb` en VS Code y elige como kernel el Python de `.venv-entrenamiento`.
5. Haz una corrida de prueba con `MODO_PRUEBA = True` y luego la corrida real con `MODO_PRUEBA = False`. Antes de entrenar, cierra los juegos y Steam para liberar memoria de la GPU.
6. Al terminar, el modelo queda en `modelos/modelo_emoticontigo` y las métricas en `notebooks/resultados/`. Copia las métricas a `docs/entrenamiento/` solo si el modelo mejoró.

Si aparece `CUDA out of memory`, baja `LOTE_GPU` a 16 en la celda de configuración. El notebook acumula 4 pasos y el lote efectivo sigue siendo 64.

## Experimentos: comparar configuraciones

`notebooks/experimentos.py` corre varias versiones del ajuste fino, una tras otra, con los mismos datos y la misma semilla, para medir qué aporta cada decisión del entrenamiento:

| Exp. | Qué cambia respecto de E1 | Pregunta que responde |
|---|---|---|
| E0 | Sin ajuste (modelo original) | ¿Cuál es la línea base? |
| E1 | Referencia: pesos por clase + aumentos, 3 épocas, tasa 2e-5 | ¿Se repite en la PC el resultado de Colab? |
| E2 | Sin pesos por clase | ¿Cuánto ayudan los pesos a las clases con pocas imágenes (asco)? |
| E3 | Sin aumentos de datos | ¿Cuánto ayudan los aumentos a generalizar? |
| E4 | Tasa de aprendizaje 5e-5 | ¿Una tasa más alta mejora o hace "olvidar" lo aprendido? |
| E5 | 5 épocas (opcional) | ¿Entrenar más mejora o sobreajusta? |

Con el entorno `.venv-entrenamiento` activo, en la carpeta del proyecto:

```powershell
python notebooks/experimentos.py --prueba        # 300 imágenes: comprueba en unos minutos que todo funciona
python notebooks/experimentos.py                 # E0 a E4; en una RTX 4060, unas 2 horas
python notebooks/experimentos.py --solo E5       # agrega E5 después
```

- Si se corta (por ejemplo, porque se apagó la PC), vuelve a ejecutarlo: salta los experimentos que ya terminaron.
- No guarda los modelos de cada experimento (pesan ~330 MB cada uno), solo sus métricas.
- Resultados en `notebooks/resultados/experimentos/`: un JSON por experimento (métricas, matriz de confusión, curva de validación por época y minutos), `comparacion.md` con la tabla y `comparacion_f1.png` con el F1 por emoción. Copia `comparacion.md` y `comparacion_f1.png` a `docs/entrenamiento/` y agrega el análisis.

## Usar el modelo nuevo en la aplicación

Solo si el modelo ajustado sale **mejor** que el actual (sobre todo en F1 macro):

1. Descomprime `modelo_emoticontigo.zip` en la carpeta `modelos/` del proyecto, para que quede `modelos/modelo_emoticontigo/config.json`.
2. Indica la ruta con la variable `EMOTI_MODELO` (ya la lee `src/model.py`):

   ```bash
   # Windows (PowerShell)
   $env:EMOTI_MODELO = "modelos/modelo_emoticontigo"
   # Linux / macOS
   export EMOTI_MODELO=modelos/modelo_emoticontigo
   ```

3. Ejecuta la app como siempre. El modelo guarda sus etiquetas como `LABEL_0` … `LABEL_6`, que `src/model.py` traduce al español.

La carpeta `modelos/` está en `.gitignore`: el modelo pesa demasiado para GitHub. Lo que sí se sube son los resultados: copia el contenido de `resultados.zip` en `docs/entrenamiento/` y haz commit.

## Qué esperar

- FER2013 tiene un techo conocido: los mejores modelos rondan el 73–76 % de exactitud, porque el dataset tiene imágenes mal etiquetadas. El modelo actual reporta 71.55 %.
- La mejora esperable está en las emociones con pocas imágenes (*asco*, *miedo*, *enfado*), que el modelo actual suele confundir con *neutral*. Por eso la métrica principal es el **F1 macro**, que pesa igual a las 7 emociones.
- FER2013 tiene sobre todo rostros de adultos; los resultados con niños pueden ser distintos.
