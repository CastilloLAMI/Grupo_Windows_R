# Definición de terminado (Definition of Done)

Un PBI está **terminado** solo cuando cumple todos estos puntos. Se revisan en el pull request antes de aprobarlo.

## Código

- [ ] Está en su propia rama `feature/...` (o `docs/...`), creada desde `dev`.
- [ ] Sigue el estilo del proyecto: `flake8 src tests --max-line-length=120` sin errores, nombres en español y funciones cortas con una sola responsabilidad.
- [ ] Toda entrada del usuario se valida, y los errores se muestran con un mensaje claro sin cerrar la aplicación.
- [ ] No guarda imágenes de rostros y respeta el alcance ético (`src/alcance.py`).

## Pruebas

- [ ] Tiene pruebas unitarias escritas antes o junto con el código (TDD).
- [ ] Cada criterio de aceptación de una función visible para el docente tiene su prueba en `tests/test_aceptacion.py` (ATDD), con la forma *Dado / Cuando / Entonces*.
- [ ] Todas las pruebas pasan y la cobertura total es de al menos 60 %.
- [ ] El CI de GitHub Actions está en verde (lint, pruebas en Python 3.10 y 3.11, e imagen Docker).

## Interfaz

- [ ] Si cambia una pantalla, tiene wireframe en `docs/mockup/` o `docs/scrum/wireframes/`.
- [ ] Se probó a mano en la aplicación o en la página del contenedor.

## Documentación e integración

- [ ] El README (y `docs/` si corresponde) está actualizado.
- [ ] El PBI está actualizado en el [Product Backlog](product-backlog.md) con su rama y sus pruebas.
- [ ] El pull request a `dev` tiene una descripción clara y al menos 1 aprobación de otro integrante.
- [ ] Se hizo merge a `dev` y, al cerrar el sprint, de `dev` a `main`.
- [ ] Los integrantes actualizaron sus repositorios locales (`git pull`).
