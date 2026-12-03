# Mejoras a partir de las observaciones del docente

Cada observación del docente en las revisiones se convirtió en una acción del backlog. La tabla resume qué pidió, qué hicimos y qué se logró en la versión final.

| # | Observación del docente | Acción correctiva | PBI / rama | Resultado en la versión final |
|---|---|---|---|---|
| 1 | La interfaz debe hacerse con **Tkinter**, y primero hay que hacer un **mockup** | Mockup navegable de las 4 pantallas con el widget de Tkinter de cada elemento; después, la interfaz en customtkinter siguiendo ese diseño | PBI-07 `feature/mockup-interfaz`, PBI-08 `feature/interfaz-camara` | Aplicación de escritorio con las 4 pestañas del mockup ([`docs/mockup/`](mockup/)) |
| 2 | **¿Por qué SQLite?** Según el docente, es una base para celulares | Comparación con MySQL y PostgreSQL según nuestro caso (una PC por aula, sin servidor, datos que no salen del aula); se rediseñó la base en 3 tablas normalizadas con reglas de integridad | PBI-10 `feature/base-de-datos` | Justificación en el README y en [decisiones](decisiones.md); base `sesion → lectura → detección` con claves foráneas, `CHECK` y migración automática |
| 3 | **Desplegar con Docker**, como en la semana de contenedores | Dockerfile para la PC del aula (CPU, modelo incluido, usuario sin privilegios, volumen, healthcheck) y Compose. Como la página del contenedor mostraba una sola pantalla, se agregaron las 4 pestañas y la cámara del navegador | PBI-11 `feature/docker`, PBI-14 `feature/camara-web` | `docker compose up --build` levanta todo el sistema; el CI construye la imagen, la prueba y verifica que los datos persisten |
| 4 | Usar **2 cámaras** en el aula | La página permite elegir una segunda cámara; los rostros de ambas se suman en una sola lectura del aula | PBI-15 `feature/dos-camaras` | Dos videos con sus recuadros; lectura del tipo *4 rostros (2 + 2)* |
| 5 | Que el docente pueda **entrar desde su PC con una URL** | Acceso por la red local (`http://IP:5000`) con **modo observador**: resumen del grupo en vivo, sin transmitir video, con la nueva ruta `GET /en-vivo` | PBI-15 `feature/dos-camaras` | El docente sigue la clase desde su PC; si cierra la sesión, la cámara del aula se detiene |
| 6 | Que **capte más rostros a la vez** | El tamaño mínimo de rostro bajó de 60×60 a 30×30 píxeles (el modelo se entrenó con 48×48) y la cámara se pide en 1280×720 en lugar de 640 | PBI-16 `feature/dos-camaras` | El alcance estimado pasó de ~1 m a unos 4–5 m de la cámara con una webcam común. Junto con las 2 cámaras, cubre buena parte del aula |

## Cómo se verifica cada mejora

- **1:** las pantallas de la aplicación siguen el mockup (`docs/mockup/*.png`).
- **2:** `tests/test_historial.py` prueba las reglas de integridad, la cascada y la migración.
- **3:** el job `docker` de GitHub Actions y `tests/test_docker.py`.
- **4 y 5:** `test_pbi15_*` en `tests/test_aceptacion.py`, y los wireframes [`wf-dos-camaras.svg`](scrum/wireframes/wf-dos-camaras.svg) y [`wf-modo-observador.svg`](scrum/wireframes/wf-modo-observador.svg).
- **6:** `test_pbi16_c1_detecta_rostros_lejanos` en `tests/test_aceptacion.py`, más una prueba con estudiantes en el salón.
