# Scrum en EmotiContigo

El proyecto se desarrolló con Scrum, en 5 sprints. Esta carpeta reúne las evidencias del proceso.

| Documento | Contenido |
|---|---|
| [Product Backlog](product-backlog.md) | Los 18 PBI con su historia de usuario, criterios de aceptación, rama, wireframe, responsable y pruebas |
| [Definición de terminado](definicion-de-terminado.md) | Lo que debe cumplir cada PBI para considerarse terminado |
| [Sprints](sprints.md) | Fechas, objetivos, PBI y pull requests de cada sprint, y las observaciones de cada Sprint Review |
| [Wireframes](wireframes/) | Wireframes de las pantallas agregadas después del mockup (dos cámaras, modo observador, aviso de Telegram) |
| [Mockup](../mockup/) | Mockup de las 4 pantallas principales |
| [Decisiones técnicas](../decisiones.md) | Por qué elegimos cada técnica y herramienta, comparada con sus alternativas |
| [Mejoras](../mejoras.md) | Observaciones del docente, acciones correctivas y resultados |

## Roles

| Rol | Quién |
|---|---|
| Product Owner | Docente del curso: prioriza el backlog y revisa cada incremento |
| Equipo de desarrollo | Ivan Castillo (backend), Ruth Huaman (fullstack), Eduardo Puma (frontend), Rebeca Rocca (ML / IA), Junior Sottec y Ayde Condori (QA / pruebas) |

## Flujo de ramas

```
feature/xxx ──PR──► dev ──PR (fin del sprint)──► main
```

1. Cada PBI se desarrolla en su rama, creada desde `dev`: `git checkout dev`, `git pull` y `git checkout -b feature/nombre`.
2. Al terminarlo, se abre un pull request **hacia `dev`**. El CI debe pasar y otro integrante lo revisa con la [Definición de terminado](definicion-de-terminado.md).
3. Al cerrar el sprint, se abre un pull request de **`dev` a `main`**. `main` cumple el papel de `master`: es la versión estable que se presenta en el Sprint Review.
4. Después de cada merge, todos actualizan su copia local: `git checkout dev`, `git pull`, `git checkout main` y `git pull`.

Hasta el sprint 4 los pull requests iban de `feature/*` directo a `main`. Desde el sprint 5 se usa la rama `dev` como rama de integración, y el CI la prueba igual que a `main`.

## Pruebas: TDD y ATDD

- **TDD:** cada función tiene su prueba unitaria en `tests/` (la cámara, los rostros y el modelo se simulan).
- **ATDD:** `tests/test_aceptacion.py` traduce los criterios de aceptación del backlog a pruebas automáticas con la forma *Dado / Cuando / Entonces*, usando la API como la usa la página web. El nombre de cada prueba indica el PBI y el criterio, por ejemplo `test_pbi15_c1_dos_camaras_son_una_lectura_del_aula`.

```bash
python -m unittest tests.test_aceptacion -v   # solo las pruebas de aceptación
```
