# Product Backlog – EmotiContigo

Cada ítem del backlog (PBI) tiene su historia de usuario, sus criterios de aceptación, la rama donde se implementó, su wireframe y cómo se verificó. La [Definición de terminado](definicion-de-terminado.md) se aplica a todos.

- **Pruebas de aceptación (ATDD):** `tests/test_aceptacion.py`. Cada prueba se llama como el PBI y su criterio (por ejemplo, `test_pbi15_c1_...`) y está escrita con la forma *Dado / Cuando / Entonces*.
- **Pruebas unitarias (TDD):** el resto de `tests/`.
- **Wireframes:** `docs/mockup/` (las 4 pantallas) y `docs/scrum/wireframes/` (pantallas agregadas después).
- **Flujo de ramas:** `feature/*` → `dev` → `main` (ver [README de Scrum](README.md#flujo-de-ramas)).

## Resumen

| PBI | Historia (resumen) | Rama | Responsable | Sprint | Estado |
|---|---|---|---|---|---|
| PBI-01 | Alcance ético del sistema | `feat/alcance-proyecto` | Junior Sottec | 2 | Terminado |
| PBI-02 | Analizar una foto con el modelo de IA | `feature/coverage`, `feat/rebeca-rocca-ml-ia` | Eduardo Puma, Rebeca Rocca | 1–2 | Terminado |
| PBI-03 | Estadísticas e historial | `feature/ivan-castillo-backend` | Ivan Castillo | 2 | Terminado |
| PBI-04 | Interfaz gráfica con pestañas | `feature/frontend-eduardo` | Eduardo Puma | 2 | Terminado |
| PBI-05 | Constantes compartidas y pruebas de la interfaz | `feature/ruth-huaman-fullstack`, `feature/ruth-huaman-fullstack-constantes` | Ruth Huaman, Ayde Condori | 2 | Terminado |
| PBI-06 | Integración continua con pruebas y cobertura | `feature/coverage` | Eduardo Puma | 1 | Terminado |
| PBI-07 | Mockup de la interfaz en Tkinter | `feature/mockup-interfaz` | Ivan Castillo | 3 | Terminado |
| PBI-08 | Clase en vivo con cámara (escritorio) | `feature/interfaz-camara` | Ivan Castillo | 3 | Terminado |
| PBI-09 | Ajuste fino del modelo | `feature/entrenamiento-modelo` | Ivan Castillo, Rebeca Rocca | 4 | Terminado |
| PBI-10 | Sesiones de clase en la base de datos | `feature/base-de-datos` | Ivan Castillo | 4 | Terminado |
| PBI-11 | Despliegue con Docker | `feature/docker` | Ivan Castillo | 4 | Terminado |
| PBI-12 | Documentación del proyecto (README) | `docs/readme-final` | Eduardo Puma | 4 | Terminado |
| PBI-13 | Avisos al docente por Telegram | `feature/notificaciones-telegram` | Ruth Huaman | 4 | Terminado |
| PBI-14 | Página web con las 4 pantallas y cámara | `feature/camara-web` | Ivan Castillo | 4 | Terminado |
| PBI-15 | Dos cámaras y acceso del docente desde su PC | `feature/dos-camaras` | Ivan Castillo | 5 | Terminado |
| PBI-16 | Captar más rostros a la vez | `feature/dos-camaras` (commit `8657ee2`) | Ivan Castillo | 5 | Terminado |
| PBI-17 | Entrenar el modelo en una PC con GPU | `feature/entrenamiento-local` | Ivan Castillo | 5 | En revisión |
| PBI-18 | Documentación Scrum y pruebas de aceptación | `feature/scrum-documentacion` | Equipo | 5 | En revisión |

PBI-15, PBI-16 y parte de PBI-14 responden a observaciones del docente (ver [mejoras](../mejoras.md)).

---

## PBI-01 · Alcance ético del sistema

**Historia:** Como institución educativa, quiero que el sistema solo apoye la observación del docente y nunca evalúe a los estudiantes, para proteger a los niños y no tomar decisiones automáticas sobre ellos.

**Criterios de aceptación**
1. El sistema solo expone rutas del alcance aprobado; si alguien agrega una ruta de notas o evaluación, la API no arranca.
2. Una respuesta que afirme que un estudiante "aprendió" o "no aprendió" se marca como fuera de alcance.
3. Ninguna tabla de la base guarda imágenes.

**Rama:** `feat/alcance-proyecto` · **Wireframe:** no aplica (regla del sistema, sin pantalla propia) · **Pruebas:** `test_aceptacion.py` (PBI-01), `test_alcance.py`

## PBI-02 · Analizar una foto con el modelo de IA

**Historia:** Como docente, quiero subir una foto y ver la expresión que muestra con su porcentaje, para tener un dato objetivo que complemente mi observación.

**Criterios de aceptación**
1. Con una foto jpg o png válida, el sistema muestra la emoción principal y el porcentaje de las 7 emociones.
2. Con un archivo que no es imagen, o de más de 5 MB, muestra un mensaje de error claro y sigue funcionando.
3. El resultado queda guardado en el historial (en la sesión abierta, si la hay).

**Ramas:** `feature/coverage` (código base de `preprocess`, `model` y `app`), `feat/rebeca-rocca-ml-ia` · **Wireframe:** [`docs/mockup/02-analizar-imagen.png`](../mockup/02-analizar-imagen.png) · **Pruebas:** `test_aceptacion.py` (PBI-02), `test_model.py`, `test_preprocess.py`, `test_api.py`

## PBI-03 · Estadísticas e historial

**Historia:** Como docente, quiero ver estadísticas y el historial de las detecciones, para observar tendencias del grupo a lo largo de la clase.

**Criterios de aceptación**
1. Las estadísticas muestran el total de detecciones, las lecturas, el conteo por emoción, la emoción más frecuente y la confianza promedio, para todas las clases o por sesión.
2. El historial muestra las últimas detecciones (de 1 a 100) con filtros por sesión y emoción; un límite fuera de rango se rechaza.
3. El historial se puede exportar a CSV.

**Rama:** `feature/ivan-castillo-backend` · **Wireframes:** [`03-estadisticas.png`](../mockup/03-estadisticas.png), [`04-historial.png`](../mockup/04-historial.png) · **Pruebas:** `test_aceptacion.py` (PBI-03), `test_historial.py`

## PBI-04 · Interfaz gráfica con pestañas

**Historia:** Como docente, quiero una ventana con pestañas para analizar, ver estadísticas e historial sin usar comandos.

**Criterios de aceptación**
1. La aplicación abre una ventana con pestañas para cada función.
2. Los errores se muestran en la ventana con un mensaje comprensible, sin cerrar la aplicación.

**Rama:** `feature/frontend-eduardo` · **Wireframe:** [`docs/mockup/`](../mockup/) · **Pruebas:** `test_interfaz.py`

## PBI-05 · Constantes compartidas y pruebas de la interfaz

**Historia:** Como equipo de desarrollo, queremos reunir en un solo módulo los límites, colores y textos que usan la API y la interfaz, para no repetir valores y cambiarlos en un solo lugar.

**Criterios de aceptación**
1. Los límites (tamaño de imagen, extensiones, historial) se definen una sola vez en `src/constantes.py` y los usan la API y la interfaz.
2. Hay pruebas que verifican las constantes y las funciones de la interfaz.

**Ramas:** `feature/ruth-huaman-fullstack`, `feature/ruth-huaman-fullstack-constantes`, `feature/ruth-huaman-pruebas-app` · **Wireframe:** no aplica (refactorización interna) · **Pruebas:** `test_constantes.py`, `test_interfaz.py`

## PBI-06 · Integración continua con pruebas y cobertura

**Historia:** Como equipo de desarrollo, queremos que cada cambio se pruebe solo en GitHub, para no subir código roto a la rama principal.

**Criterios de aceptación**
1. Cada push y pull request ejecuta flake8 y las pruebas en Python 3.10 y 3.11.
2. El pipeline falla si la cobertura baja del 60 %.

**Rama:** `feature/coverage` · **Wireframe:** no aplica · **Verificación:** `.github/workflows/ci.yml`

## PBI-07 · Mockup de la interfaz en Tkinter

**Historia:** Como docente del curso, quiero ver un mockup de las pantallas antes de programarlas, para validar el diseño con el equipo (observación del docente: usar Tkinter y hacer primero el mockup).

**Criterios de aceptación**
1. Hay un mockup de las 4 pantallas (Clase en vivo, Analizar imagen, Estadísticas, Historial), navegable en el navegador.
2. Cada elemento del mockup tiene el widget de Tkinter que lo implementará.

**Rama:** `feature/mockup-interfaz` · **Wireframes:** [`docs/mockup/`](../mockup/) · **Verificación:** revisión del docente en clase

## PBI-08 · Clase en vivo con cámara (escritorio)

**Historia:** Como docente, quiero que la cámara del aula analice al grupo cada cierto tiempo y me muestre un resumen, para seguir el estado emocional general mientras dicto la clase.

**Criterios de aceptación**
1. Puedo elegir la cámara y el intervalo (5, 10 o 30 s) y pulsar *Capturar ahora*.
2. Cada rostro se marca con un recuadro y su emoción; se muestra el número de rostros, la emoción predominante y la distribución del grupo.
3. La ventana no se congela mientras se analiza (la cámara corre en un hilo aparte).
4. Si la cámara no está disponible, se muestra un mensaje y la aplicación sigue funcionando.

**Rama:** `feature/interfaz-camara` · **Wireframe:** [`01-clase-en-vivo.png`](../mockup/01-clase-en-vivo.png) · **Pruebas:** `test_camara.py`, `test_interfaz.py`, `test_integracion.py`

## PBI-09 · Ajuste fino del modelo

**Historia:** Como equipo, queremos evaluar el modelo preentrenado y ajustarlo con FER2013, para saber qué tan confiable es y mejorar las emociones con pocas imágenes.

**Criterios de aceptación**
1. Se evalúan el modelo original y el ajustado con la misma partición de prueba (PrivateTest), que no se usa para entrenar.
2. Se reportan exactitud, F1 macro, F1 por emoción y matrices de confusión, con su análisis.
3. El modelo ajustado se usa solo si mejora el F1 macro.

**Rama:** `feature/entrenamiento-modelo` · **Wireframe:** no aplica · **Evidencia:** [`docs/entrenamiento/`](../entrenamiento/), `notebooks/entrenamiento_emociones.ipynb`

## PBI-10 · Sesiones de clase en la base de datos

**Historia:** Como docente, quiero registrar cada clase como una sesión (curso, grado y sección), para revisar sus resultados por separado.

**Criterios de aceptación**
1. Puedo iniciar una sesión con curso y grado; el docente es opcional.
2. Sin curso o sin grado, la sesión no se crea y se explica el motivo.
3. Al cerrar la sesión, ya no hay clase en vivo; si se cerró la aplicación sin terminarla, se retoma al abrirla.
4. Los datos se guardan como sesión → lectura → detección, sin imágenes, con reglas de integridad.

**Rama:** `feature/base-de-datos` · **Wireframe:** [`01-clase-en-vivo.png`](../mockup/01-clase-en-vivo.png) (formulario de sesión) · **Pruebas:** `test_aceptacion.py` (PBI-10), `test_historial.py`

## PBI-11 · Despliegue con Docker

**Historia:** Como docente, quiero instalar el sistema en cualquier PC con un solo comando, sin configurar Python ni descargar el modelo a mano.

**Criterios de aceptación**
1. `docker compose up --build` levanta la API y la página en `http://localhost:5000`.
2. El contenedor informa si está sano (`healthy`) y funciona sin internet una vez construido.
3. Los datos se conservan al reiniciar el contenedor.

**Rama:** `feature/docker` · **Wireframe:** no aplica · **Pruebas:** `test_docker.py` y el job `docker` del CI (construye, espera *healthy*, analiza una imagen y reinicia)

## PBI-12 · Documentación del proyecto

**Historia:** Como integrante nuevo o docente, quiero un README claro, para entender, instalar y probar el sistema sin ayuda.

**Criterios de aceptación**
1. El README explica la problemática, el modelo, cómo ejecutar con y sin Docker, la API, la base de datos, el alcance ético y las limitaciones.

**Rama:** `docs/readme-final` · **Wireframe:** no aplica · **Verificación:** revisión en el pull request

## PBI-13 · Avisos al docente por Telegram

**Historia:** Como docente, quiero recibir un aviso en el celular si se observa tristeza, miedo o enfado, para prestar atención aunque no esté mirando la pantalla.

**Criterios de aceptación**
1. Se avisa solo si tristeza, miedo o enfado superan el 70 % de confianza.
2. Se envía un solo aviso por lectura, sin imágenes ni datos que identifiquen al estudiante.
3. Si Telegram no está configurado o falla, la aplicación sigue funcionando y el motivo queda en el registro.
4. Llega como máximo un aviso cada 2 minutos, e indica la clase (grado y curso).
5. Funciona también en Docker, con el token y el chat en un archivo `.env` que no se sube al repositorio.

**Ramas:** `feature/notificaciones-telegram` (criterios 1 a 3), `feature/telegram-mejoras` (criterios 4 y 5) · **Wireframe:** [`wireframes/wf-aviso-telegram.svg`](wireframes/wf-aviso-telegram.svg) · **Pruebas:** `test_aceptacion.py` (PBI-13), `test_notificaciones.py`, `test_historial_notificaciones.py`

## PBI-14 · Página web con las 4 pantallas y cámara

**Historia:** Como docente, quiero usar todo el sistema desde la página del contenedor Docker, incluida la cámara, para no instalar la aplicación de escritorio.

**Criterios de aceptación**
1. La página tiene las mismas 4 pestañas que la aplicación de escritorio.
2. La cámara del navegador envía cuadros al contenedor; vuelven los recuadros de cada rostro, la emoción predominante y la distribución del grupo.
3. Sin una sesión abierta, la cámara no analiza y se pide iniciar la sesión.
4. Los cuadros no se guardan: solo las emociones y sus porcentajes.

**Rama:** `feature/camara-web` · **Wireframes:** [`docs/mockup/`](../mockup/) · **Pruebas:** `test_aceptacion.py` (PBI-14), `test_api.py`

## PBI-15 · Dos cámaras y acceso del docente desde su PC

**Historia:** Como docente, quiero usar dos cámaras en el aula y seguir la clase desde mi propia PC con una dirección web, para cubrir todo el salón y observar sin estar junto a la PC del aula (observación del docente).

**Criterios de aceptación**
1. Puedo elegir una segunda cámara; los rostros de ambas se suman en una sola lectura del aula y cada recuadro se dibuja en su video.
2. Se aceptan como máximo 2 cámaras; si elijo la misma cámara dos veces, el sistema avisa.
3. Desde otra PC de la red (`http://IP:5000`) veo el resumen del grupo en vivo, sin video (modo observador).
4. Si la sesión se cierra desde otra PC, la cámara del aula se detiene sola.

**Rama:** `feature/dos-camaras` · **Wireframes:** [`wireframes/wf-dos-camaras.svg`](wireframes/wf-dos-camaras.svg), [`wireframes/wf-modo-observador.svg`](wireframes/wf-modo-observador.svg) · **Pruebas:** `test_aceptacion.py` (PBI-15), `test_api.py`, `test_historial.py`, `test_camara.py`

## PBI-16 · Captar más rostros a la vez

**Historia:** Como docente, quiero que el sistema capte a más estudiantes a la vez, también a los del fondo del aula, para que el resumen represente a todo el grupo (observación del docente).

**Criterios de aceptación**
1. Se detectan rostros de hasta 30×30 píxeles (el modelo se entrenó con rostros de 48×48).
2. La cámara se pide en 1280×720, en la aplicación de escritorio y en la página web.

**Rama:** `feature/dos-camaras` (commit `8657ee2`, en el mismo pull request que PBI-15) · **Wireframe:** el mismo de PBI-15 · **Pruebas:** `test_aceptacion.py` (PBI-16), `test_camara.py`

## PBI-17 · Entrenar el modelo en una PC con GPU

**Historia:** Como equipo, queremos entrenar el modelo también en una PC con GPU NVIDIA, para hacer experimentos sin los límites de tiempo de Colab.

**Criterios de aceptación**
1. El mismo notebook detecta si corre en Colab o en la PC y ajusta el lote, la carga de datos y dónde guarda el modelo.
2. En una GPU de 8 GB entrena con lotes de 32 y 2 pasos acumulados (equivale al lote de 64 de Colab).
3. Las instrucciones de instalación están en `notebooks/README.md`.

**Rama:** `feature/entrenamiento-local` · **Wireframe:** no aplica · **Verificación:** corrida de prueba (`MODO_PRUEBA = True`) en la RTX 4060

## PBI-18 · Documentación Scrum y pruebas de aceptación

**Historia:** Como equipo, queremos documentar el backlog, la definición de terminado y las pruebas de aceptación, para evidenciar el proceso ágil en el Sprint Review.

**Criterios de aceptación**
1. Cada PBI tiene historia, criterios, rama, wireframe (o el motivo por el que no aplica) y pruebas.
2. Los criterios de las funciones principales tienen una prueba de aceptación automática.
3. Existe la rama `dev` y el CI la prueba.

**Rama:** `feature/scrum-documentacion` · **Wireframe:** no aplica · **Pruebas:** `test_aceptacion.py`
