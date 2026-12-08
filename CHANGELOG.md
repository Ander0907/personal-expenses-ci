# Historial de cambios

Todos los cambios relevantes de este proyecto se documentan en este archivo.

El formato sigue [Keep a Changelog 1.1.0](https://keepachangelog.com/es-ES/1.1.0/) y el proyecto usa [Versionado Semántico 2.0.0](https://semver.org/lang/es/). Cada versión corresponde a un commit de merge en la rama `main` (flujo `development` → `release` → `main`); los números `#N` son pull requests de GitHub.

## [Unreleased]

### Añadido

- Pendiente de fusionar: demostración de build rojo y verde en GitHub Actions (PR #31, abierto al momento de redactar este archivo; ver `docs/final-report.md`).

## [3.0.0] - 2026-12-08

Entrega 3: plataforma integrada (Jenkins) y dos servicios de CI en la nube (GitHub Actions y GitLab CI/CD). Commit en `main`: se registra al promover `development` → `release` → `main` (`[COMPLETAR: hash del merge en main]`).

### Añadido

- Imagen propia del servicio de base de datos (`db/Dockerfile`, base `postgres:17.11-bookworm`) y etiquetas de imagen parametrizadas con `IMAGE_TAG` (#30).
- Espejo de GitHub a GitLab mediante GitHub Actions (`.github/workflows/mirror-gitlab.yml`) para disparar el pipeline de GitLab (#33).
- Pipeline de GitLab CI/CD (`.gitlab-ci.yml`): lint y pruebas unitarias, construcción de las dos imágenes con Docker-in-Docker, verificación con Compose y smoke test, y publicación en GHCR solo desde `development` (#34).
- `CHANGELOG.md`, `docs/final-report.md` y `docs/video-script.md` para la entrega final.

### Cambiado

- **Incompatible:** el servicio `db` ahora se construye desde `./db` y las imágenes se nombran `personal-expenses-api:${IMAGE_TAG:-local}` y `personal-expenses-db:${IMAGE_TAG:-local}`. Quien tuviera la imagen oficial de PostgreSQL referenciada directamente debe ejecutar `docker compose build` (#30).
- Jenkins: la etapa `Build` construye las dos imágenes y las etiqueta `<BUILD_NUMBER>-<sha7>` (retroalimentación de la Entrega 2); se eliminan opciones sin efecto (#30).
- GitHub Actions: el job `Build image & smoke test` solo corre si pasan el lint y las pruebas unitarias (`needs`) (#32).
- Documentación de README, guía de Jenkins y guía de evidencias actualizada para reflejar las dos imágenes construidas.

### Corregido

- GitHub Actions: el smoke test de Compose fallaba por no existir la imagen `personal-expenses-db:local`; ahora se construye antes (c615dfa, parte de #30).
- GitLab CI/CD: configuración inválida de `cache:key:files` (máximo 2 archivos); se reduce a `requirements-dev.txt` y `constraints.txt` (#35).

## [2.0.0] - 2026-11-21

Entrega 2: Jenkins como gestor de operaciones sobre los dos contenedores. Commit en `main`: 9d764db (PR #27).

### Añadido

- Jenkins en contenedor (`jenkins/`: Dockerfile sobre `jenkins/jenkins` LTS con versión exacta, Docker CLI, Compose y Buildx, 69 plugins fijados en `plugins.txt`, `docker-compose.yml` propio con volumen `jenkins-home`) (#23).
- `Jenkinsfile` declarativo con las etapas `Checkout`, `Lint & Unit Test`, `Build` e `Integration Test`, bloque `post` y disparo por Poll SCM (#24).
- Guía de Jenkins (`docs/jenkins-guide.md`) y sección de Jenkins en el README (#25).
- Desarrollo posterior al release (en `development`, previo al 3.0.0): disparador de Poll SCM verificado (#28) y demostración de build rojo y su corrección en Jenkins (87df620 y su reversión f495485).

### Cambiado

- **Incompatible:** `docker-compose.yml` carga las credenciales con `env_file` desde un `.env` no versionado (obligatorio) en lugar de interpolar variables; requiere Docker Compose v2.24 o superior (retroalimentación del tutor) (#22).

## [1.0.2] - 2026-11-17

Commit en `main`: b079ca0 (PR #20).

### Añadido

- `.github/CODEOWNERS` (#18).

## [1.0.1] - 2026-11-07

Commit en `main`: b3a73c6 (PR #17).

### Cambiado

- Guía de evidencias traducida al español (#15, promovida en #16 y #17).

## [1.0.0] - 2026-11-07

Entrega 1: Docker con dos contenedores comunicados. Commit en `main`: 37652ef (PR #14).

### Añadido

- Estructura del proyecto y configuración de herramientas: ruff, pytest con umbral de cobertura del 90 % y dependencias fijadas en `constraints.txt` (#1).
- Modelos SQLAlchemy 2.0 y migración inicial de Alembic (#2).
- Endpoint `GET /health` con comprobación de conectividad a la base de datos (#3).
- Dockerfile multi-etapa de la API y `.dockerignore` (#4).
- Docker Compose con los servicios `api` y `db`, red `expenses-net`, volumen `expenses-db-data` y arranque condicionado a los healthchecks (#5).
- Workflow de GitHub Actions: lint, pruebas, construcción de la imagen y smoke test (#6).
- Endpoints de categorías (#7) y de gastos (#8) con ida y vuelta real en el smoke test.
- Endpoint de reporte mensual `GET /reports/monthly` (#10).
- README en español y guía de evidencias (#12).

[Unreleased]: https://github.com/Ander0907/personal-expenses-ci/compare/v3.0.0...HEAD
[3.0.0]: https://github.com/Ander0907/personal-expenses-ci/compare/v2.0.0...v3.0.0
[2.0.0]: https://github.com/Ander0907/personal-expenses-ci/compare/v1.0.2...v2.0.0
[1.0.2]: https://github.com/Ander0907/personal-expenses-ci/compare/v1.0.1...v1.0.2
[1.0.1]: https://github.com/Ander0907/personal-expenses-ci/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/Ander0907/personal-expenses-ci/releases/tag/v1.0.0
