# Plataforma de gastos personales con integración continua: Docker, Jenkins, GitHub Actions y GitLab CI/CD

> Borrador del documento final (Entrega 3). Todo lo marcado como `[COMPLETAR: ...]` solo lo pueden aportar los integrantes (nombres, opiniones, conclusiones, capturas y datos que no están en el repositorio). Las capturas se indican como `> 📷 Captura N: ...` con lo que debe verse en ellas.

## 1. Portada

| Campo | Valor |
|---|---|
| Curso | Énfasis Profesional I (Integración Continua) |
| Título | Plataforma de gastos personales con integración continua: Docker, Jenkins, GitHub Actions y GitLab CI/CD |
| Integrantes | Anderson Zapata (`Ander0907`); Jhonnathan Andres Oropeza Ariza (`joropezaED`); `[COMPLETAR: nombres completos y usuario GitHub de cualquier otro integrante]` |
| Docente | John Olarte |
| Fecha | 8 de diciembre de 2026 |
| Repositorio | <https://github.com/Ander0907/personal-expenses-ci> |
| GitHub Actions | <https://github.com/Ander0907/personal-expenses-ci/actions> |
| GitLab CI/CD | <https://gitlab.com/personal-expenses-ci-group/personal-expenses-ci-project> (pipelines en `/-/pipelines`) |
| GHCR (imágenes publicadas) | <https://github.com/Ander0907?tab=packages> (`personal-expenses-api`, `personal-expenses-db`) |
| Jenkins | <http://127.0.0.1:8080> (no es público; ver nota) |
| Video de sustentación | `[COMPLETAR: enlace YouTube no listado]` |

Nota sobre Jenkins: corre en un contenedor en el computador de un integrante y solo escucha en `127.0.0.1`. Es una decisión de seguridad: el socket de Docker del host está montado dentro del contenedor, por lo que no debe exponerse a Internet. Por eso no hay un enlace público; la evidencia son las capturas de este documento y el video.

## 2. Resumen y arquitectura

La aplicación es una API de gastos personales (categorías, gastos y reporte mensual) hecha con FastAPI y PostgreSQL. Es solo el vehículo: el foco del curso es la infraestructura y la integración continua.

- Dos contenedores definidos en `docker-compose.yml`: `api` (imagen `personal-expenses-api`, construida desde `./api`) y `db` (imagen `personal-expenses-db`, construida desde `./db` sobre `postgres:17.11-bookworm`).
- Red propia `expenses-net` y volumen `expenses-db-data` para los datos.
- Comunicación por nombre de servicio: la API usa `DATABASE_HOST=db`, nunca `localhost` ni una IP. Se demuestra con `docker compose exec api getent hosts db` y con el smoke test (`scripts/smoke_test.sh`), que crea una categoría y un gasto y los vuelve a leer.
- Credenciales fuera del código: `.env` no versionado cargado con `env_file`; `.env.example` con valores falsos.
- El puerto de `db` no se publica al host; el de `api` solo en `127.0.0.1`.
- Las imágenes se etiquetan con `IMAGE_TAG` (por defecto `local`; en CI `<número de build>-<commit corto>`).

## 3. Diagrama del flujo completo

```mermaid
flowchart TB
    dev["Desarrollador<br/>commit y push a development"] --> gh["GitHub<br/>rama development"]

    gh -->|"Poll SCM cada 2 min<br/>H/2 * * * *"| jk1
    gh -->|"push / pull_request"| ga1
    gh -->|"push (cualquier rama)"| mr

    subgraph JENKINS ["Jenkins local (Jenkinsfile)"]
        direction TB
        jk1["Checkout<br/>IMAGE_TAG = build-sha7"] --> jk2["Lint and Unit Test<br/>ruff + pytest"]
        jk2 --> jk3["Build<br/>docker compose build api y db"]
        jk3 --> jk4["Integration Test<br/>compose up, getent hosts db, smoke test"]
        jk4 --> jk5["post always<br/>down -v, desconectar red, borrar .env"]
    end

    subgraph GHA ["GitHub Actions (ci.yml)"]
        direction TB
        ga1["Lint and unit tests"] -->|"needs"| ga2["Build image and smoke test<br/>api + db, compose up, smoke"]
    end

    subgraph MIRROR ["GitHub Actions (mirror-gitlab.yml)"]
        mr["Push de la referencia a GitLab"]
    end

    mr --> gl1

    subgraph GITLAB ["GitLab CI/CD (.gitlab-ci.yml)"]
        direction TB
        gl1["lint-unit-test<br/>ruff + pytest"] --> gl2["build-verify-publish<br/>dind: build api y db con tag iid-sha<br/>compose up, smoke test"]
        gl2 -->|"solo rama development protegida"| gl3["Publicar en GHCR<br/>ghcr.io/ander0907/personal-expenses-api y -db"]
    end
```

Descripción de cada ruta (verificada contra `Jenkinsfile`, `.github/workflows/ci.yml`, `.github/workflows/mirror-gitlab.yml` y `.gitlab-ci.yml`):

- **Jenkins**: `pollSCM('H/2 * * * *')`; etapas `Checkout` (calcula `IMAGE_TAG`), `Lint & Unit Test` (contenedor `python:3.12.16-slim-bookworm`), `Build` (guarda contra un stack local existente y `docker compose build`), `Integration Test` (`up -d --wait --no-build`, `getent hosts db`, `smoke_test.sh` con `BASE_URL=http://api:8000`) y `post` (logs si falla, `down -v`, borrar `.env`).
- **GitHub Actions `ci.yml`**: se dispara en `push`, `pull_request` y manualmente; job `lint-and-test` y, solo si pasa, job `docker` (construye ambas imágenes con `build-push-action`, `compose up --wait --no-build`, smoke test, `down -v`).
- **GitHub Actions `mirror-gitlab.yml`**: en cada push empuja la referencia a GitLab con un token guardado como secreto (`GITLAB_TOKEN`).
- **GitLab CI/CD**: job `lint-unit-test` y job `build-verify-publish` (Docker-in-Docker, `IMAGE_TAG=<iid del pipeline>-<commit corto>`, smoke test desde un contenedor en `expenses-net`, publicación en GHCR solo en `development`).

> 📷 Captura 1: este diagrama renderizado en GitHub (vista de `docs/final-report.md`).

## 4. Criterio 1: plataforma integrada y mejoras de la retroalimentación

### 4.1 Retroalimentación recibida en la Entrega 2

El docente observó que la etapa `Build` construye solo la imagen de la API y que la imagen queda con la etiqueta fija «local». `[COMPLETAR: transcribir la cita textual completa de la retroalimentación del docente]`. En esa versión el `Jenkinsfile` ejecutaba `docker compose build api` y `docker compose pull db`.

### 4.2 Mejora implementada

- PR #30 (autor `joropezaED`, commits c44c254, 9bc44af y c615dfa): añadió `db/Dockerfile` y parametrizó las etiquetas (`image: personal-expenses-db:${IMAGE_TAG:-local}` y lo mismo para la API). El `Jenkinsfile` calcula `IMAGE_TAG = <BUILD_NUMBER>-<sha7>` en `Checkout` y `Build` ejecuta `docker compose build` para ambos servicios. El commit fab3680 (`Ander0907`) retiró opciones sin efecto.
- Resultado: cada build produce `personal-expenses-api:<build>-<commit>` y `personal-expenses-db:<build>-<commit>`, trazables a un commit concreto.

### 4.3 Evidencia

Build #1 de Jenkins (job `personal-expenses-ci`, sobre el commit cf607bd), consola:

```text
Computed IMAGE_TAG=1-cf607bd
 Image personal-expenses-api:1-cf607bd Built
 Image personal-expenses-db:1-cf607bd Built
Smoke test passed
```

Los builds #2, #3 y #4 fueron disparados automáticamente por Poll SCM y los cuatro terminaron en SUCCESS. Duraciones medidas: 79,0 s, 65,3 s, 83,5 s y 75,8 s.

> 📷 Captura 2: Stage View del build #1 con las cuatro etapas en verde.
> 📷 Captura 3: consola del build #1 con `Computed IMAGE_TAG=1-cf607bd`, las dos líneas `Image ... Built` y el listado de `docker images` con ambas imágenes.
> 📷 Captura 4: consola con `docker compose exec -T api getent hosts db` y `Smoke test passed`.
> 📷 Captura 5: historial de builds (#1 a #4) y, en un build disparado por SCM, la línea "Started by an SCM change" y su Polling Log.

## 5. Criterio 2: primera nube, GitHub Actions

GitHub Actions sustituye a Travis CI, que hoy no ofrece un plan gratuito permanente (ver 7.3). El workflow `ci.yml` se ejecuta en `push` y `pull_request` (también manual) sobre `ubuntu-24.04`, con versiones de acciones fijadas, caché de pip y de capas Docker (`type=gha`) y `timeout-minutes`.

Historial completo: <https://github.com/Ander0907/personal-expenses-ci/actions>.

### 5.1 Build rojo y su corrección

La rama `fix/ci-demo-failure` (autor `joropezaED`) añadió a propósito un test que falla y luego lo revirtió:

| Paso | Commit | Ejecución | Resultado |
|---|---|---|---|
| Se agrega el test que falla | ed7a417 | [47713143233](https://github.com/Ander0907/personal-expenses-ci/actions/runs/47713143233) | Rojo: `FAILED tests/test_ci_red_green_demo.py::test_ci_intentional_failure - assert 4 == 5` y `1 failed, 331 passed` |
| Se revierte | 47581c0 | [47714161387](https://github.com/Ander0907/personal-expenses-ci/actions/runs/47714161387) | Verde |

Estas ejecuciones pertenecen al PR #31, que al redactar este borrador seguía abierto (`[COMPLETAR/CONFIRMAR: estado final del PR #31]`). Las ejecuciones y los commits existen en el repositorio independientemente de ese estado.

Hallazgo del propio experimento: en la ejecución roja el job `Build image & smoke test` terminó en verde aunque el job de pruebas falló (se ejecutaban en paralelo). Se corrigió en el PR #32 con `needs: lint-and-test` (problema 4, sección 9).

> 📷 Captura 6: página del run 47713143233 con `Lint & unit tests` en rojo.
> 📷 Captura 7: log del paso `Run unit tests` con `FAILED ... assert 4 == 5` y `1 failed, 331 passed`.
> 📷 Captura 8: run 47714161387 en verde y el listado de ejecuciones con el rojo y el verde seguidos.

## 6. Criterio 3: segunda nube, GitLab CI/CD

### 6.1 Por qué GitLab

Codeship, el servicio sugerido originalmente, fue retirado por CloudBees con fin de vida el 31 de enero de 2026 (ver 7.3). Se eligió GitLab CI/CD por su nivel gratuito, su soporte de contenedores y porque ofrece un modelo distinto al de GitHub con el que comparar.

### 6.2 Cómo se dispara

El código vive en GitHub. El espejo de tipo pull es una función de pago de GitLab, así que el workflow `mirror-gitlab.yml` empuja cada referencia a GitLab usando un token de acceso (`write_repository`) guardado como secreto de GitHub. Un push a GitHub provoca un push al proyecto de GitLab, y este ejecuta su pipeline.

### 6.3 Pipeline

- Etapa `test`, job `lint-unit-test`: `python:3.12.16-slim-bookworm`, ruff y pytest, caché de pip con clave en `api/requirements-dev.txt` y `api/constraints.txt`.
- Etapa `build-verify-publish`, un job con `docker:29.9.2-cli` y el servicio `docker:29.9.2-dind` (TLS): `docker compose build` de ambas imágenes con `IMAGE_TAG=${CI_PIPELINE_IID}-${CI_COMMIT_SHORT_SHA}`, `compose up --wait --no-build`, `getent hosts db` y el smoke test ejecutado desde un contenedor `alpine` conectado a `expenses-net` (llega a la API por `http://api:8000`).
- Publicación en GHCR: solo si la rama es `development` y después de que todo lo anterior haya pasado. Las variables `GHCR_USER` y `GHCR_TOKEN` (enmascarada y protegida) viven en la configuración CI/CD de GitLab, nunca en el repositorio.

### 6.4 Evidencia

Pipeline exitoso IID 4, commit 0d14faa1 (rama `development`), tag `4-0d14faa1`:

```text
personal-expenses-api:4-0d14faa1   202MB
personal-expenses-db:4-0d14faa1    438MB
(ambos contenedores healthy)
172.19.0.2      db
Smoke test passed
docker push ghcr.io/ander0907/personal-expenses-api:4-0d14faa1
docker push ghcr.io/ander0907/personal-expenses-db:4-0d14faa1
```

Enlace al pipeline: `[COMPLETAR: URL del pipeline exitoso en GitLab, formato .../-/pipelines/<id>]`.

> 📷 Captura 9: lista de pipelines de GitLab (`/-/pipelines`) con el fallido por la clave de caché y el exitoso.
> 📷 Captura 10: gráfico del pipeline IID 4 con los dos jobs en verde.
> 📷 Captura 11: log del job `build-verify-publish` con `docker images`, `172.19.0.2 db` y `Smoke test passed`.
> 📷 Captura 12: final del log con `docker push` a `ghcr.io/ander0907/...:4-0d14faa1`.
> 📷 Captura 13: página de paquetes de GHCR con `personal-expenses-api` y `personal-expenses-db` y la etiqueta `4-0d14faa1`.
> 📷 Captura 14: CI/CD > Variables de GitLab con `GHCR_TOKEN` como enmascarada y protegida (sin mostrar el valor).

## 7. Criterio 4: comparación Jenkins, GitHub Actions y GitLab CI/CD

### 7.1 Tabla comparativa

| Aspecto | Jenkins | GitHub Actions | GitLab CI/CD |
|---|---|---|---|
| Infraestructura | Contenedor propio (`jenkins/jenkins` LTS) en el equipo de un integrante, con volumen `jenkins-home` | Runners de GitHub (`ubuntu-24.04`), sin infraestructura propia | Runners compartidos de GitLab.com, con servicio `dind` |
| Instalación y configuración | La más laboriosa: `jenkins/Dockerfile`, `docker-compose.yml`, `plugins.txt` (69 plugins fijados), job Pipeline from SCM y credenciales en la interfaz | Un archivo: `.github/workflows/ci.yml` | `.gitlab-ci.yml` más el espejo (`mirror-gitlab.yml` y secreto `GITLAB_TOKEN`) y las variables del proyecto |
| Disparo | Poll SCM cada 2 min (un Jenkins local no recibe webhooks): latencia de hasta ~2 min | Nativo en `push` y `pull_request`, inmediato | Push al espejo desde un workflow de GitHub (una cadena adicional de unos segundos) |
| Secretos | Credenciales de Jenkins (PAT, Secret file `.env`), cifradas en `jenkins_home` | Secretos del repositorio (`GITLAB_TOKEN`); el CI usa `.env.example` con valores falsos | Variables CI/CD enmascaradas y protegidas (`GHCR_USER`, `GHCR_TOKEN`) |
| Soporte de Docker | Socket del host montado (riesgo aceptado y documentado) y plugin Docker Pipeline | Docker nativo en el runner | Docker-in-Docker (un daemon por job, con TLS) |
| Tiempo medido | Media ≈ 75,9 s (4 builds, caché caliente) más hasta ~2 min de espera por el polling | Media ≈ 79 s (5 ejecuciones en `development`) | Job `build-verify-publish` ≈ 61 s; pipeline completo `[COMPLETAR]` |
| Costo | Software libre; el costo es el hardware y el mantenimiento propios | Gratis en repositorios públicos | Nivel gratuito con 400 minutos de cómputo al mes |
| Publicación de imágenes | No configurada | No configurada (el workflow solo construye y prueba) | Publica ambas imágenes en GHCR desde `development` |
| Ventajas | Control total, funciona sin nube, Stage View e historial propios | Sin mantenimiento, integrado con PR y checks, retroalimentación rápida | Variables protegidas e interfaz de pipelines integradas, publica en un registro |
| Desventajas | Hay que mantener el servidor y gestionar el riesgo del socket de Docker; no es público | Dependencia de GitHub; minutos limitados en repositorios privados | En el plan gratuito necesita espejo desde GitHub y verificación de identidad para runners compartidos |

### 7.2 Datos medidos (propios)

**Jenkins** (PC local, Docker Desktop, caché caliente), job `personal-expenses-ci`, builds #1 a #4, todos SUCCESS:

| Build | #1 | #2 | #3 | #4 | Media |
|---|---|---|---|---|---|
| Duración | 79,0 s | 65,3 s | 83,5 s | 75,8 s | ≈ 75,9 s |

A esto se suma hasta ~2 min de latencia de polling antes del inicio.

**GitHub Actions** (workflow `CI`, evento `push` en `development`, tiempo de reloj):

| Run | 48091619514 | 48103174738 | 48103983226 | 48105136935 | 48106891123 | Media |
|---|---|---|---|---|---|---|
| Duración | 83 s | 69 s | 83 s | 87 s | 74 s | ≈ 79 s |

El cambio del PR #32 volvió secuenciales los dos jobs (`needs`), lo que aumenta algo el tiempo total frente a la ejecución en paralelo, a cambio de no construir imágenes cuando fallan las pruebas.

**GitLab CI/CD**: el job `build-verify-publish` duró ≈ 61 s (16:38:44 a 16:39:45 UTC), incluyendo la descarga de todas las imágenes base en `dind`, y sin el `docker push` a GHCR porque esa ejecución falló en la publicación (problema 7). Duración total del pipeline exitoso: `[COMPLETAR: duración total del pipeline exitoso en GitLab, ver Build > Pipelines]`.

Las cifras no son estrictamente comparables: hardware, cachés y alcance distintos (el dato de 61 s de GitLab no incluye el job de pruebas ni la publicación).

### 7.3 Costos y contexto (fuentes oficiales consultadas el 8 de diciembre de 2026)

- Jenkins: la documentación de instalación en Docker no fija un costo de licencia; el costo real es el hardware propio y el tiempo de mantenimiento. `[COMPLETAR/CONFIRMAR: citar la licencia oficial de Jenkins; no se verificó en esta redacción]`
- GitHub Actions: los runners estándar de GitHub son gratuitos en repositorios públicos y ese uso no descuenta el cómputo incluido; el plan Free incluye 12 USD de cómputo al mes, expresado en dinero y no en minutos fijos (GitHub, s. f.-a). Este repositorio es público.
- GitLab.com: los espacios de nombres del nivel Free reciben 400 minutos de cómputo al mes (GitLab, s. f.-b). La documentación de GitLab indica que, según el riesgo de la cuenta, puede exigirse verificación de identidad en hasta tres etapas (GitLab, s. f.-c); en este proyecto hubo que verificar la cuenta (problema 6).
- Travis CI: su documentación indica que los planes de prueba no están disponibles actualmente; el plan de prueba (cuando existía) daba 10 mil créditos (≈ 1 000 minutos de Linux) válidos por 14 días y sin reposición, y los créditos para código abierto se solicitan al soporte (Travis CI, s. f.). Por eso no hay un plan gratuito permanente y se sustituyó por GitHub Actions.
- Codeship: CloudBees documenta su fin de vida el 31 de enero de 2026 y recomienda migrar a CloudBees Unify (CloudBees, s. f.). Por eso se sustituyó por GitLab CI/CD.

### 7.4 Recomendación (propuesta; el equipo debe confirmarla)

Para este proyecto, GitHub Actions como CI principal: es nativo del repositorio, no requiere infraestructura, da la retroalimentación más rápida en push y pull request y es gratis en repositorios públicos. Jenkins aporta valor cuando se necesita control total o ejecución local o en infraestructura propia, a cambio de mantenimiento y de gestionar el riesgo del socket de Docker. GitLab CI/CD resulta útil como segunda opinión y para publicar imágenes en un registro, pero con el plan gratuito exige un espejo desde GitHub y verificación de identidad.

`[COMPLETAR: conclusión final del equipo sobre qué herramienta elegiría y por qué]`

## 8. Criterio 5: historial de cambios

El archivo [CHANGELOG.md](../CHANGELOG.md) sigue Keep a Changelog 1.1.0 y SemVer 2.0.0. Cada versión corresponde a un merge en `main`:

| Tag | Commit en `main` | Fecha | Entrega | Resumen |
|---|---|---|---|---|
| `v1.0.0` | 37652ef (PR #14) | 2026-11-07 | Entrega 1 | API, modelos, health, Dockerfile, Compose, GitHub Actions, categorías, gastos, reporte mensual y README (PR #1 a #12) |
| `v1.0.1` | b3a73c6 (PR #17) | 2026-11-07 | Entrega 1 | Guía de evidencias en español (#15, #16) |
| `v1.0.2` | b079ca0 (PR #20) | 2026-11-17 | Entrega 1 | CODEOWNERS (#18) |
| `v2.0.0` | 9d764db (PR #27) | 2026-11-21 | Entrega 2 | `env_file` (incompatible), Jenkins en contenedor (#23), Jenkinsfile (#24), guía de Jenkins (#25) |
| `v3.0.0` | `[COMPLETAR: hash del merge en main]` | 2026-12-08 | Entrega 3 | Imagen de `db` y etiquetas `<build>-<commit>` (#30), `needs` en GitHub Actions (#32), espejo a GitLab (#33), pipeline de GitLab con GHCR (#34), corrección de la clave de caché (#35), documentación final |

Comandos para crear las etiquetas anotadas (los ejecuta una persona del equipo; todavía no existen):

```bash
git fetch origin
git tag -a v1.0.0 37652ef -m "Entrega 1: Docker con dos contenedores comunicados"
git tag -a v1.0.1 b3a73c6 -m "Guia de evidencias en espanol"
git tag -a v1.0.2 b079ca0 -m "Agrega CODEOWNERS"
git tag -a v2.0.0 9d764db -m "Entrega 2: Jenkins sobre los dos contenedores"

# Tras promover development -> release -> main, obtener el hash del merge:
git log origin/main -1 --format=%h
git tag -a v3.0.0 <commit-merge-en-main> -m "Entrega 3: Jenkins, GitHub Actions y GitLab CI/CD"

git push origin --tags
```

Opcional: crear una GitHub Release por cada tag desde la pestaña Releases, pegando la sección correspondiente del CHANGELOG. Nota: `mirror-gitlab.yml` también se dispara con los tags y los empuja al proyecto de GitLab.

## 9. Criterio 6: solución de problemas reales

### Problema 1. Credenciales en el `docker-compose.yml`
- **Problema:** en la retroalimentación de la Entrega 1 el tutor señaló contraseñas en el `docker-compose.yml`.
- **Causa:** el archivo interpolaba variables (`${VAR:?}`) dentro de la definición de los servicios en lugar de cargar las credenciales desde un archivo fuera del repositorio.
- **Solución:** `db` y `api` cargan el entorno con `env_file` (`required: true`) desde un `.env` no versionado; en `environment` solo quedan `DATABASE_HOST: db` y `DATABASE_PORT`.
- **Prevención:** `.env` ignorado por git, `.env.example` con valores falsos, comprobación `grep -n -i password docker-compose.yml` sin resultados y revisión de seguridad en cada feature.
- **Evidencia:** PR #22 (commit bbdd990). Efecto secundario aceptado: si falta una variable ya no hay mensaje por variable; falla al arrancar.
> 📷 Captura P1: `grep -n -i password docker-compose.yml` sin salida y `docker compose exec db env | grep '^POSTGRES_' | grep -v PASSWORD`.

### Problema 2. La imagen de Jenkins no traía Docker Buildx
- **Problema:** durante la verificación de la imagen de Jenkins, `docker compose build` desde dentro del contenedor no funcionaba con BuildKit.
- **Causa:** la imagen solo incluía el cliente de Docker y el plugin de Compose; faltaba el plugin Buildx.
- **Solución:** se añadió Buildx (versión fija, con la huella GPG de Docker verificada) al `jenkins/Dockerfile`.
- **Prevención:** revisión de código antes del merge (el revisor lo marcó como hallazgo bloqueante) y verificación con un build real de la API desde dentro de Jenkins.
- **Evidencia:** PR #23 (commit 7215f34). `[COMPLETAR/CONFIRMAR: mensaje de error original, si se conserva]`
> 📷 Captura P2: `docker exec jenkins docker buildx version`.

### Problema 3. La etapa Build solo construía la API y la etiqueta era fija `local`
- **Problema:** retroalimentación de la Entrega 2: `Build` solo construía la imagen de la API y descargaba la de `db`; la imagen quedaba como `local`.
- **Causa:** no existía un Dockerfile para `db` (decisión inicial de usar la imagen oficial) y la etiqueta estaba escrita fija.
- **Solución:** `db/Dockerfile`, `image: ...:${IMAGE_TAG:-local}` e `IMAGE_TAG=<BUILD_NUMBER>-<sha7>` calculado en `Checkout`.
- **Prevención:** el listado `docker images` y `up --no-build` en el pipeline hacen fallar el build si las imágenes construidas no son las que usa Compose.
- **Evidencia:** PR #30 (c44c254, 9bc44af, c615dfa y fab3680) y la consola del build #1 con `Computed IMAGE_TAG=1-cf607bd`.
> 📷 Captura P3: consola del build #1 de Jenkins (ver Captura 3).

### Problema 4. GitHub Actions construía imágenes aunque fallaran las pruebas
- **Problema:** en el run rojo 47713143233, `Lint & unit tests` falló pero `Build image & smoke test` terminó en verde.
- **Causa:** los dos jobs corrían en paralelo, sin dependencia entre ellos.
- **Solución:** `needs: lint-and-test` en el job `docker`.
- **Prevención:** mismo orden que en Jenkins y GitLab (primero pruebas, luego imágenes); la demostración rojo/verde permite revisar este comportamiento.
- **Evidencia:** PR #32 (commit 0241d32) y el run [47713143233](https://github.com/Ander0907/personal-expenses-ci/actions/runs/47713143233).
> 📷 Captura P4: run 47713143233 con un job en rojo y el otro en verde.

### Problema 5. GitLab rechazó la configuración por `cache:key:files`
- **Problema:** el pipeline #3170617601 no arrancó: `jobs:lint-unit-test:cache:key:files config has too many items (maximum is 2)`.
- **Causa:** la clave de caché listaba más de dos archivos y esta instancia de GitLab.com acepta como máximo dos. La referencia de sintaxis consultada indica que el límite sube a 10 solo con una bandera de función desactivada por defecto (GitLab, s. f.-a).
- **Solución:** se dejaron `api/requirements-dev.txt` y `api/constraints.txt`; este último fija todo el árbol de dependencias, así que cambia siempre que cambian los requisitos.
- **Prevención:** validar el archivo con el editor CI Lint de GitLab antes de fusionar. `[COMPLETAR/CONFIRMAR: si se usó]`
- **Evidencia:** PR #35 (commit d0c2e56) y el pipeline #3170617601.
> 📷 Captura P5: pipeline fallido con el mensaje de configuración inválida.

### Problema 6. Los runners compartidos de GitLab no ejecutaban jobs hasta verificar la cuenta
- **Problema:** GitLab se negaba a ejecutar los jobs en los runners compartidos. `[COMPLETAR: mensaje exacto que mostró GitLab y pipeline afectado]`
- **Causa:** GitLab.com exige verificar la identidad de la cuenta para usar los runners compartidos, como medida contra el abuso (GitLab, s. f.-c).
- **Solución:** verificar la cuenta y reintentar el pipeline.
- **Prevención:** verificar la cuenta con antelación a la entrega y dejarlo anotado en la guía de puesta en marcha.
- **Evidencia:** `[COMPLETAR: captura del aviso y del pipeline reintentado]`.
> 📷 Captura P6: aviso de verificación en GitLab.

### Problema 7. `GHCR_TOKEN` protegido no estaba disponible en la rama `development`
- **Problema:** el job falló con `GHCR_USER/GHCR_TOKEN missing on development: protect the branch in GitLab or define the variables.`
- **Causa:** una variable protegida solo está disponible en pipelines de ramas o etiquetas protegidas (GitLab, s. f.-d) y `development` no estaba protegida en GitLab.
- **Solución:** proteger la rama `development` en GitLab y reintentar; las imágenes se publicaron con el tag `4-0d14faa1`.
- **Prevención:** el propio pipeline falla de forma explícita en `development` si faltan las credenciales, en lugar de omitir la publicación en silencio; el token es mínimo (`write:packages`).
- **Evidencia:** bloque de publicación de `.gitlab-ci.yml`, pipeline IID 4 y `[COMPLETAR: id del pipeline fallido]`.
> 📷 Captura P7: log con el mensaje de error y, después, el `docker push` exitoso.

### Problema 8. El smoke test de GitHub Actions no encontraba la imagen `db`
- **Problema:** en el run 47710556779 (commit 9bc44af), `docker compose up --no-build` falló con `No such image: personal-expenses-db:local`.
- **Causa:** `db` ya se construía desde `./db`, pero el workflow solo construía la imagen de la API.
- **Solución:** agregar el paso `Build DB image` con el mismo tag que usa Compose.
- **Prevención:** `--no-build` hace que un desajuste de tags falle de inmediato y con un mensaje claro.
- **Evidencia:** commit c615dfa (PR #30); run [47710556779](https://github.com/Ander0907/personal-expenses-ci/actions/runs/47710556779) en rojo y 47711100478 en verde.
> 📷 Captura P8: log del run 47710556779 con el error.

### Problema 9. El `%` de la contraseña rompía las migraciones de Alembic
- **Problema:** Alembic fallaba con contraseñas que contenían `%`.
- **Causa:** pasar la URL por `config.set_main_option` hace que `configparser` interprete el `%` de la contraseña escapada.
- **Solución:** `env.py` crea el engine directamente con `get_settings().database_url`.
- **Prevención:** convención del proyecto, revisada en la auditoría de la feature.
- **Evidencia:** migración inicial de la Entrega 1 (PR #2) y las convenciones del manual del proyecto (`CLAUDE.md`). `[COMPLETAR/CONFIRMAR: error original, si se conserva]`

### Problema 10. Git Bash en Windows convertía rutas Linux en `docker exec`
- **Problema:** comandos como `docker exec jenkins ls /var/jenkins_home` fallaban en Git Bash.
- **Causa:** MSYS convierte automáticamente las rutas que empiezan por `/` en rutas de Windows.
- **Solución:** anteponer `MSYS_NO_PATHCONV=1` al comando.
- **Prevención:** quedó anotado en las notas del proyecto; usar PowerShell o WSL cuando sea posible.
- **Evidencia:** notas de la Entrega 2 en `CLAUDE.md`. `[COMPLETAR: captura, si se desea]`

## 10. Criterio 7: responsabilidades y opiniones

### 10.1 Roles y evidencia verificable

Fuente: `git log --format='%an %h %s'` (61 commits de Anderson Zapata y 7 de Jhonnathan Andres Oropeza en el repositorio al 8 de diciembre de 2026) y `gh pr list`.

| Integrante | Rol | Commits y PR verificables |
|---|---|---|
| Anderson Zapata (`Ander0907`) | `[COMPLETAR/CONFIRMAR: rol]` | Entrega 1 completa (PR #1 a #22, con las salvedades de la fila siguiente); Jenkins: PR #23, #24, #25 y #28; ajuste fab3680 dentro del PR #30; GitHub Actions y GitLab: PR #32 a #35; documentación final |
| Jhonnathan Andres Oropeza (`joropezaED`) | `[COMPLETAR/CONFIRMAR: rol]` | PR #30: `db/Dockerfile`, build de ambas imágenes en Jenkins y corrección del smoke test (c44c254, 9bc44af, c615dfa); demostración rojo/verde en GitHub Actions, PR #31 (ed7a417, 47581c0); exploración de CircleCI en la rama `feature/circleci-pipeline` (118cfff, f3fd3ac), no fusionada, como alternativa explorada |
| `[COMPLETAR: otro integrante]` | `[COMPLETAR]` | `[COMPLETAR]` |

Nota: si un integrante no tiene commits propios, su aporte debe respaldarse con otra evidencia verificable (revisiones de PR, comentarios, el video). `[COMPLETAR]`

### 10.2 Opiniones de los integrantes

#### Anderson Zapata
`[COMPLETAR: opinión personal sobre Jenkins, GitHub Actions y GitLab CI/CD (mín. 1 párrafo)]`

#### Jhonnathan Andres Oropeza
`[COMPLETAR: opinión personal sobre Jenkins, GitHub Actions y GitLab CI/CD (mín. 1 párrafo)]`

#### `[COMPLETAR: otro integrante]`
`[COMPLETAR: opinión personal sobre Jenkins, GitHub Actions y GitLab CI/CD (mín. 1 párrafo)]`

## 11. Sustentación (video)

Enlace: `[COMPLETAR: enlace YouTube no listado u OneDrive con acceso para el docente]`. Duración máxima: 5 minutos. El guion minuto a minuto está en [video-script.md](video-script.md).

## 12. Conclusiones

`[COMPLETAR: conclusiones propias del equipo]`

Ideas sugeridas (el equipo debe reescribirlas con sus propias palabras y datos):

- La automatización de pruebas y construcción detectó fallos reales (tag inexistente, clave de caché inválida, variable protegida) antes de llegar a `main`.
- Los tres servicios hicieron lo mismo con costos de configuración y mantenimiento muy distintos; el que menos mantenimiento exige (GitHub Actions) fue el más cómodo para el trabajo diario.
- Etiquetar las imágenes con `<build>-<commit>` da trazabilidad: cualquier imagen publicada se relaciona con un commit.
- El build rojo intencional demostró el valor de las pruebas y mostró además un defecto del propio pipeline (construir imágenes con pruebas fallidas).

## 13. Referencias

CloudBees, Inc. (s. f.). *CloudBees CodeShip retirement: Executive summary*. CloudBees Documentation. Recuperado el 8 de diciembre de 2026, de https://docs.cloudbees.com/docs/cloudbees-codeship/latest/r1-codeship-retirement

Docker, Inc. (s. f.-a). *Networking in Compose*. Docker Docs. Recuperado el 8 de diciembre de 2026, de https://docs.docker.com/compose/how-tos/networking/

Docker, Inc. (s. f.-b). *Set environment variables within your container's environment* (`env_file`). Docker Docs. Recuperado el 8 de diciembre de 2026, de https://docs.docker.com/compose/how-tos/environment-variables/set-environment-variables/

GitHub, Inc. (s. f.-a). *GitHub Actions billing*. GitHub Docs. Recuperado el 8 de diciembre de 2026, de https://docs.github.com/en/billing/concepts/product-billing/github-actions

GitHub, Inc. (s. f.-b). *Working with the Container registry*. GitHub Docs. Recuperado el 8 de diciembre de 2026, de https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry

GitLab Inc. (s. f.-a). *CI/CD YAML syntax reference*. GitLab Docs. Recuperado el 8 de diciembre de 2026, de https://docs.gitlab.com/ci/yaml/

GitLab Inc. (s. f.-b). *Compute minutes*. GitLab Docs. Recuperado el 8 de diciembre de 2026, de https://docs.gitlab.com/ci/pipelines/compute_minutes/

GitLab Inc. (s. f.-c). *Identity verification*. GitLab Docs. Recuperado el 8 de diciembre de 2026, de https://docs.gitlab.com/security/identity_verification

GitLab Inc. (s. f.-d). *CI/CD variables*. GitLab Docs. Recuperado el 8 de diciembre de 2026, de https://docs.gitlab.com/ci/variables/

GitLab Inc. (s. f.-e). *Use Docker to build Docker images*. GitLab Docs. Recuperado el 8 de diciembre de 2026, de https://docs.gitlab.com/ci/docker/using_docker_build/

Jenkins project. (s. f.-a). *Docker* (Installing Jenkins). Jenkins User Documentation. Recuperado el 8 de diciembre de 2026, de https://www.jenkins.io/doc/book/installing/docker/

Jenkins project. (s. f.-b). *LTS changelog*. Jenkins. Recuperado el 8 de diciembre de 2026, de https://www.jenkins.io/changelog-stable/

Jenkins project. (s. f.-c). *Pipeline syntax* (triggers, pollSCM y post). Jenkins User Documentation. Recuperado el 8 de diciembre de 2026, de https://www.jenkins.io/doc/book/pipeline/syntax/

Jenkins project. (s. f.-d). *Using Docker with Pipeline*. Jenkins User Documentation. Recuperado el 8 de diciembre de 2026, de https://www.jenkins.io/doc/book/pipeline/docker/

Lacan, O. (s. f.). *Keep a Changelog 1.1.0*. Keep a Changelog. Recuperado el 8 de diciembre de 2026, de https://keepachangelog.com/es-ES/1.1.0/

Preston-Werner, T. (s. f.). *Versionado semántico 2.0.0*. Semantic Versioning. Recuperado el 8 de diciembre de 2026, de https://semver.org/lang/es/

Travis CI. (s. f.). *Billing overview*. Travis CI Docs. Recuperado el 8 de diciembre de 2026, de https://docs.travis-ci.com/user/billing-overview
