# Decisiones técnicas: qué elegimos y por qué

Cada técnica, metodología y herramienta del proyecto se eligió comparándola con sus alternativas. Los criterios fueron siempre los mismos: que funcione en la PC de un aula (sin GPU y a veces sin internet), que los datos de los estudiantes no salgan de esa PC, que el equipo pueda aprenderla en el semestre y que se pueda probar automáticamente.

## Inteligencia artificial

### Modelo de clasificación de emociones

| Opción | Ventajas | Desventajas |
|---|---|---|
| **ViT-Base preentrenado con FER2013 (`abhilash88/face-emotion-detection`) + ajuste fino** ✅ | Ya reconoce las 7 emociones; con ajuste fino llegó a 73.0 % de exactitud; se usa con `pipeline` de Transformers y corre en CPU | Pesa unos 330 MB; entrenado sobre todo con rostros de adultos |
| CNN propia entrenada desde cero | Modelo pequeño y totalmente nuestro | Con 35 mil imágenes de 48×48, las CNN simples suelen quedarse por debajo del 70 %; requiere mucho más tiempo de GPU |
| Otra red preentrenada (ResNet, VGG) ajustada | Buenos resultados conocidos en FER2013 | Había que adaptar la última capa y entrenar más; no había un modelo listo con las 7 clases |
| Librería cerrada (DeepFace, `fer`) | Una línea de código | Menos control para medir, reentrenar y explicar el modelo en la sustentación |
| Servicio en la nube | Sin instalar modelo | Enviaría rostros de niños fuera del aula; depende de internet y tiene costo |

**Técnica de entrenamiento:** transferencia de aprendizaje con ajuste fino (3 épocas, tasa 2e-5), en lugar de entrenar desde cero. Para el desbalance de clases se usaron **pesos por clase** en la pérdida y **aumentos de datos**, en lugar de duplicar imágenes de las clases chicas, que tiende a sobreajustar. La métrica principal es el **F1 macro** y no solo la exactitud, porque la exactitud esconde las clases con pocas imágenes como *asco*.

### Detector de rostros

| Opción | Ventajas | Desventajas |
|---|---|---|
| **Clasificador Haar de OpenCV** ✅ | Viene incluido en OpenCV (no hay que descargar nada), es rápido en CPU y fácil de explicar | Solo detecta rostros de frente; con poca luz o de perfil pierde rostros |
| Detector DNN de OpenCV (SSD) | Más preciso, también con rostros inclinados | Hay que descargar y versionar los archivos del modelo |
| MediaPipe Face Detection | Rápido y preciso | Una dependencia más; menos control sobre el tamaño mínimo |
| MTCNN | Muy preciso | Lento en CPU con muchos rostros |

Mejora futura: probar el detector DNN de OpenCV para captar rostros inclinados del fondo del aula.

### Dónde entrenar

| Opción | Ventajas | Desventajas |
|---|---|---|
| **Google Colab (GPU T4)** ✅ | Gratis y sin instalar nada; todo el equipo puede abrirlo | Límite de tiempo y desconexiones |
| **PC con GPU NVIDIA (RTX 4060)** ✅ | Sin límites, más rápida | Hay que instalar PyTorch con CUDA; 8 GB de memoria (se resolvió con acumulación de pasos) |
| Solo CPU | No necesita GPU | El ajuste fino tardaría horas |

## Aplicación

| Necesidad | Elegimos | Alternativas | Por qué |
|---|---|---|---|
| Lenguaje | **Python** | Java, C# | Es el lenguaje con más librerías de IA (Transformers, PyTorch, OpenCV) y el que usa el curso |
| Interfaz de escritorio | **customtkinter + ttk** | Tkinter puro, PyQt / PySide, Kivy | El docente pidió Tkinter. customtkinter es Tkinter con aspecto moderno; PyQt es más pesado y tiene licencias más restrictivas |
| Interfaz en el contenedor | **HTML + JavaScript sin frameworks** | React, Vue | Una sola página sin compilar ni descargar librerías; funciona sin internet dentro del contenedor |
| API | **Flask** | FastAPI, Django | Liviano y suficiente para pocas rutas; Django trae ORM y administración que no necesitamos; FastAPI era otra buena opción, pero el equipo ya conocía Flask |
| Servidor de la API | **gunicorn** | Servidor de desarrollo de Flask, waitress | Servidor de producción; con 1 proceso y 4 hilos el modelo se carga una sola vez en memoria |
| Base de datos | **SQLite** | MySQL, PostgreSQL | Viene con Python, es un solo archivo, no necesita servidor y los datos no salen de la PC. Su límite (un escritor a la vez) no afecta a una app de un docente. Si creciera a varias aulas con una base central, se pasaría a PostgreSQL cambiando solo `src/historial.py` |
| Avisos | **Telegram** | Correo, WhatsApp | Bot gratuito con una API sencilla; el correo llega tarde para un aviso en clase y la API de WhatsApp necesita una cuenta de empresa |
| Cámara desde el contenedor | **El navegador captura y el contenedor analiza** | Pasar la cámara USB al contenedor | Docker Desktop en Windows no puede pasar una cámara USB al contenedor; además, así el docente puede entrar desde otra PC sin recibir video |

## Calidad, despliegue y proceso

| Necesidad | Elegimos | Alternativas | Por qué |
|---|---|---|---|
| Pruebas | **unittest + coverage** | pytest | Viene con Python, sin dependencias extra; coverage mide el mínimo de 60 % |
| Estilo | **flake8** | pylint, black | Rápido y con reglas PEP 8 claras para todo el equipo |
| Desarrollo | **TDD y ATDD** | Probar al final | Las pruebas guían el diseño; las de aceptación muestran que se cumple lo que pide cada historia |
| Portabilidad | **Docker + Docker Compose** | Entorno virtual de Python, máquina virtual | Un solo comando en cualquier PC; más liviano que una máquina virtual; un entorno virtual igual exige instalar Python y bajar el modelo a mano |
| Integración continua | **GitHub Actions** | Jenkins, GitLab CI | Integrado al repositorio y gratuito; Jenkins requiere un servidor propio |
| Metodología | **Scrum** | Kanban, cascada | Sprints cortos con revisión del docente; sus observaciones entran al backlog del siguiente sprint. La cascada no permite incorporar cambios a mitad del semestre |
| Ramas | **`feature/*` → `dev` → `main`** | Todo directo en `main` (trunk-based), GitFlow completo | `dev` integra y prueba antes de llegar a la versión estable; GitFlow completo (ramas `release` y `hotfix`) es demasiado para un equipo de 6 |
