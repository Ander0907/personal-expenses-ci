# Guion del video de sustentación (máx. 5 minutos)

Objetivo: demostrar en vivo que un cambio de código dispara Jenkins, GitHub Actions y GitLab CI/CD, y que cada integrante explique su parte. Marcadores `[COMPLETAR]` = datos que el equipo debe definir.

| Rol en el video | Integrante |
|---|---|
| Integrante 1 | Anderson Zapata |
| Integrante 2 | Jhonnathan Oropeza |
| Integrante 3 (si existe) | `[COMPLETAR: nombre]` |

## Cambio que se usará en la demo

Un cambio pequeño y seguro, por ejemplo agregar o editar una línea de texto en `README.md` (no afecta la API ni las pruebas), hecho con un commit a `development`:

```bash
git switch development
git pull
echo "" >> README.md        # o editar una frase de README.md
git add README.md
git commit -m "docs: trigger demo build"
git push origin development
```

Alternativa: abrir un PR hacia `development` y fusionarlo en pantalla. El push dispara GitHub Actions y el espejo a GitLab de inmediato; Jenkins lo detecta con Poll SCM (cada 2 min).

## Guion minuto a minuto

| Tiempo | Quién | Qué se muestra | Qué se dice |
|---|---|---|---|
| 0:00 a 0:30 | Integrante 1 | Portada: README del repositorio y diagrama del flujo (`docs/final-report.md`) | Presentar al equipo, el proyecto (API y base de datos en dos contenedores que se comunican por el nombre `db`) y los tres servicios de CI. |
| 0:30 a 1:15 | Integrante 1 | Terminal: el commit y el `git push origin development` del cambio de demo | Explicar el cambio y que un solo push inicia los tres flujos. |
| 1:15 a 2:15 | Integrante 2 | Pestaña de GitHub Actions: run `CI` en curso, job `Lint & unit tests` y luego `Build image & smoke test`; después el run `Mirror to GitLab` | Explicar los dos jobs, el `needs`, el caché y que el segundo workflow empuja el código a GitLab (el espejo pull es de pago). |
| 2:15 a 3:15 | Integrante 3 o Integrante 2 | Pestaña de GitLab: pipeline iniciado por el espejo, jobs `lint-unit-test` y `build-verify-publish`; luego el paquete en GHCR con el tag nuevo `<iid>-<commit>` | Explicar `dind`, el smoke test por nombre de servicio y la publicación en GHCR solo desde `development`. |
| 3:15 a 4:15 | Integrante 1 | Jenkins (<http://127.0.0.1:8080>): build iniciado por "Started by an SCM change", Stage View, consola con `Computed IMAGE_TAG=<build>-<sha>`, `Image ... Built` (api y db), `getent hosts db` y `Smoke test passed` | Explicar `pollSCM`, las etapas del `Jenkinsfile` y la etiqueta `<build>-<commit>` (mejora tras la retroalimentación). |
| 4:15 a 5:00 | Todos, una frase cada uno | Tabla comparativa del documento final | Cada integrante da su opinión breve (Jenkins, GitHub Actions o GitLab) y la recomendación del equipo. |

Si el equipo es de dos personas, el Integrante 2 cubre también el bloque de GitLab. Cada integrante debe hablar al menos una vez.

## Cómo manejar las esperas

- Poll SCM puede tardar hasta 2 min en detectar el cambio. Para no superar los 5 min: empezar la grabación con el push ya hecho y, mientras Jenkins espera, mostrar GitHub y GitLab; o grabar por separado la espera y cortarla al editar.
- Si el sondeo no se dispara a tiempo, se puede pulsar "Build Now", pero hay que decir en cámara que el disparo configurado es Poll SCM y que ese botón solo se usó para no alargar el video.
- Los jobs de GitHub y GitLab duran alrededor de 1 a 1,5 min; abrir sus pestañas con antelación y recorrerlas por orden. Se puede acelerar o cortar la parte de las esperas al editar, indicándolo en pantalla.

## Lista de verificación antes de grabar

- [ ] Docker Desktop encendido y Jenkins arriba y `healthy`: `docker compose -f jenkins/docker-compose.yml ps`.
- [ ] No existe el stack local ni el volumen `expenses-db-data` (la guarda de Jenkins hace fallar el build si existe): `docker compose down -v` en la copia local y `docker volume ls`.
- [ ] El job `personal-expenses-ci` de Jenkins sobre `development` está configurado y ya tiene al menos un build manual (así queda registrado el trigger de Poll SCM).
- [ ] Credenciales de Jenkins (`github-pat` y `expenses-env-file`) presentes; nada de secretos a la vista (no mostrar `.env`, tokens ni `docker inspect`).
- [ ] Variables `GHCR_USER` y `GHCR_TOKEN` de GitLab definidas, la rama `development` protegida y la cuenta de GitLab verificada.
- [ ] Secreto `GITLAB_TOKEN` configurado en GitHub (si no, falla el espejo).
- [ ] Pestañas abiertas y ordenadas: repositorio, Actions, GitLab pipelines, GHCR packages, Jenkins, terminal.
- [ ] Resolución 1920x1080, zoom del navegador al 125 % si el texto es pequeño, notificaciones apagadas, micrófono probado.
- [ ] Rama `development` actualizada y limpia (`git status`) para que el commit de la demo sea solo el cambio previsto.
- [ ] Un ensayo completo cronometrado.

## Tabla de tiempos de control

| Bloque | Duración objetivo | Acumulado |
|---|---|---|
| Presentación | 0:30 | 0:30 |
| Cambio y push | 0:45 | 1:15 |
| GitHub Actions | 1:00 | 2:15 |
| GitLab CI/CD y GHCR | 1:00 | 3:15 |
| Jenkins | 1:00 | 4:15 |
| Cierre y opiniones | 0:45 | 5:00 |

## Entrega del video

Subirlo como video no listado en YouTube o a OneDrive con acceso para el docente, y pegar el enlace en `docs/final-report.md` (secciones 1 y 11). Comprobar el enlace desde una ventana de incógnito.
