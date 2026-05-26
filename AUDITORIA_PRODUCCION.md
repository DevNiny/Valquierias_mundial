# Auditoria de produccion y carga

Fecha de revision: 2026-05-25

## Conclusion

La aplicacion queda preparada para ejecutar una prueba de carga real con 40 usuarias.
La optimizacion del ranking elimina el N+1 detectado y reduce el refresco en vivo a una
respuesta cacheada durante 3 segundos. Django fue validado en la rama `5.2 LTS`.

Antes de publicar con participantes reales aun debes desplegar PostgreSQL, configurar las
variables del entorno de produccion, usar almacenamiento privado persistente para los
comprobantes y ejecutar Locust contra un ambiente staging equivalente al definitivo.

## Arquitectura observada

- Backend: Django Templates, vistas function-based y autenticacion de Django.
- Autenticacion: `EmailBackend` consulta el usuario por correo y valida hash de contrasena.
- Datos: `Profile`, `Team`, `Match`, `Prediction` y `ScoreRule`.
- Base local: SQLite; existe soporte basico para PostgreSQL mediante `DATABASE_URL`.
- Media: comprobantes de pago en `media/payment_receipts/`.
- Tiempo real: el ranking consulta `/ranking/en-vivo/` cada 7 segundos desde el navegador.
- Calendario: 104 partidos base cargados por migracion y editables desde Admin.

## Resultados de sonda local

Se simularon temporalmente 40 participantes, 10 pronosticos por participante,
2 partidos en juego y 8 finalizados. Los cambios se revirtieron al terminar.

| Endpoint | Consultas antes | Consultas despues | Reduccion |
| --- | ---: | ---: | ---: |
| `/panel/` | 498 | 9 | 98.2% |
| `/ranking/` | 487 | 6 | 98.8% |
| `/ranking/en-vivo/` (cache fria) | 486 | 6 | 98.8% |
| `/ranking/en-vivo/` (cache activa) | 486 | 2 | 99.6% |

La medicion posterior uso 40 participantes temporales, 10 pronosticos por participante,
2 partidos en juego y 8 finalizados. La transaccion se revirtio al finalizar: quedaron
`0` usuarios de sonda y `0` pronosticos agregados. Estas cifras miden consultas locales,
no sustituyen una prueba concurrente con Locust en PostgreSQL.

## Cuellos de botella

### Corregidos

- `ScoreRule.current()` guarda la regla activa en cache y se invalida cuando el admin la
  modifica o elimina; el calculo recibe una sola regla por armado de ranking.
- `build_ranking_rows()` precarga en dos consultas los pronosticos relevantes de partidos
  en vivo o finalizados, eliminando consultas por fila.
- `/ranking/en-vivo/` cachea su payload completo durante 3 segundos; con dos workers la
  cache local puede regenerarse como maximo una vez por worker dentro de esa ventana.

### Pendientes del despliegue

- SQLite no es una base apropiada para concurrencia de escrituras de login/sesion y
  pronosticos en produccion; la configuracion ya acepta PostgreSQL mediante `DATABASE_URL`.

### Importantes

- `/partidos/` devuelve los 104 partidos en una sola pagina; sus consultas son razonables,
  pero el HTML ya supera 150 KB antes de estaticos.
- El guardado de un partido finalizado recalcula todas sus predicciones en el request del
  Admin. Para 40 usuarios es aceptable, pero debe medirse si aumenta la participacion.
- Los comprobantes de pago son datos sensibles y no deben depender del disco efimero de
  un servicio web.
- Con varios workers, una futura necesidad de invalidacion inmediata puede justificar Redis como cache compartida.

### Funcionales corregidos

- El valor de inscripcion se unifico en `$50.000` en formulario, vista de registro y README.

## Optimizaciones recomendadas

Implementadas:

1. Cache de la regla activa e invalidacion al editarla.
2. Precarga selectiva de predicciones para evitar N+1.
3. Cache de 3 segundos para la respuesta del ranking en vivo.
4. Settings para PostgreSQL con `CONN_MAX_AGE` y health checks.

Prioridad media:

1. Paginar o cargar por fase `/partidos/`, especialmente en celular.
2. Agregar indices para filtros repetidos, por ejemplo `Match(status, starts_at)` y
   `Prediction(participant, match)` ya tiene unicidad util para busqueda.
3. Ejecutar el recalculo final en una transaccion y monitorear su duracion.

## Prueba de carga

Los archivos de prueba estan en `load_tests/` y el comando para crear cuentas es:

```bash
python manage.py seed_load_test --reset --users 40 --live-ranking
```

Despues ejecuta Locust conforme a `load_tests/README.md`.

Metricas que debes revisar:

- Promedio, mediana, `p95` y `p99` de respuesta por endpoint.
- Porcentaje y detalle de errores HTTP y excepciones.
- Requests por segundo alcanzadas con 40 usuarias.
- CPU y RAM del proceso web.
- Numero y espera de conexiones PostgreSQL.
- Consultas lentas y cantidad de queries de `/ranking/en-vivo/`.
- Disco/almacenamiento y errores al subir comprobantes.

## Produccion recomendada

### Aplicacion

- WSGI: Gunicorn para este proyecto Django tradicional.
- Inicio inicial: `gunicorn polla_valquirias.wsgi:application --workers 2 --threads 4 --timeout 30`.
- Proxy: Nginx delante de Gunicorn en un VPS; en una plataforma administrada, usar su proxy.
- Uvicorn no aporta ventaja relevante mientras no haya WebSockets o vistas async reales.

### Configuracion Django

- `DJANGO_DEBUG=False`.
- `SECRET_KEY`, `DATABASE_URL`, `ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS` desde entorno.
- `CSRF_COOKIE_SECURE=True`, `SESSION_COOKIE_SECURE=True` y HTTPS obligatorio.
- `STATIC_ROOT` + `collectstatic`; WhiteNoise o Nginx para estaticos.
- Media privada y persistente para comprobantes; respaldos y acceso restringido.
- Ejecutar `python manage.py check --deploy` con settings de produccion.

### Base de datos

- PostgreSQL administrado, con respaldos.
- No usar SQLite en produccion.
- Configurar conexiones segun workers/hilos y limites reales del proveedor.

## Hosting sugerido

Para una polla real con pagos y picos durante partidos, evitar un plan gratuito que se
duerma o pierda archivos.

- Opcion sencilla: Render con Web Service pago, PostgreSQL administrado y almacenamiento
  persistente/objeto para comprobantes. Su documentacion tiene una guia Django directa.
- Opcion casi economica y flexible: Railway Hobby, con app, PostgreSQL y almacenamiento
  de objetos o volumen; sus cargos dependen del uso y el plan Hobby parte de un minimo
  mensual publicado.

En ambos casos, confirma el costo final en el panel antes de publicar y ejecuta Locust
contra un entorno staging equivalente.

## Pasos de despliegue sugeridos en Render

1. Sube el proyecto a un repositorio Git privado.
2. Actualiza Django a `5.2 LTS` y crea `requirements.txt` con Django, Gunicorn,
   PostgreSQL (`psycopg`) y WhiteNoise.
3. Prepara settings de produccion con variables de entorno y `STATIC_ROOT`.
4. Configura WhiteNoise para estaticos o un bucket/CDN.
5. Configura media privada persistente para comprobantes; no uses filesystem efimero.
6. Crea PostgreSQL en Render y conserva la URL interna como `DATABASE_URL`.
7. Crea Web Service enlazado al repositorio.
8. Usa build command: `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate`.
9. Usa start command: `gunicorn polla_valquirias.wsgi:application --workers 2 --threads 4 --timeout 30 --bind 0.0.0.0:$PORT`.
10. Define `SECRET_KEY`, `DJANGO_DEBUG=False`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` y variables de media.
11. Crea el superadmin mediante shell segura del proveedor.
12. Ejecuta `python manage.py check --deploy`.
13. Carga staging, ejecuta Locust con 40 usuarias y revisa metricas antes de abrir la polla.

## Fuentes consultadas

- Django deployment checklist: https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/
- Versiones Django soportadas: https://www.djangoproject.com/download/
- Django y conexiones persistentes: https://docs.djangoproject.com/en/5.2/ref/databases/#persistent-connections
- Gunicorn deployment: https://gunicorn.org/deploy/
- Locust documentation: https://docs.locust.io/en/stable/
- Render Django deployment: https://render.com/docs/deploy-django
- Render persistent disks: https://render.com/docs/disks
- Railway pricing: https://railway.com/pricing
