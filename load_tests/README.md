# Prueba de carga para Polla Valquirias 2026

Esta prueba simula 40 participantes autenticadas que navegan el panel, consultan partidos,
revisan el ranking en vivo y crean o editan pronosticos.

Ejecutala solo en desarrollo, staging o una copia de la base de datos. El escenario escribe
pronosticos y la opcion `--live-ranking` modifica el estado y marcador de diez partidos.

## Preparacion

```bash
pip install -r load_tests/requirements.txt
python manage.py migrate
python manage.py seed_load_test --reset --users 40 --live-ranking
python manage.py runserver 127.0.0.1:8000
```

La opcion `--live-ranking` deja 2 partidos `En juego`, 8 `Finalizado` y precarga
pronosticos de las 40 cuentas para medir el caso mas exigente del ranking.

## Ejecutar Locust

En otra terminal:

```bash
locust -f load_tests/locustfile.py --host http://127.0.0.1:8000
```

Abre `http://127.0.0.1:8089`, configura:

- Usuarios: `40`
- Rampa: `5` usuarios por segundo
- Duracion recomendada: `10` minutos

Ejecucion sin interfaz:

```bash
locust -f load_tests/locustfile.py --host http://127.0.0.1:8000 ^
  --headless -u 40 -r 5 -t 10m --csv load_tests/results/valquirias_40
```

En PowerShell usa la misma instruccion en una linea o cambia `^` por el acento grave.

## Escenarios incluidos

- Login: cada usuaria inicia sesion una vez con `cargaXX@loadtest.local`.
- Navegacion: `/panel/`, `/partidos/` con filtros y `/ranking/`.
- Ranking en vivo: `/ranking/en-vivo/` con mayor frecuencia, equivalente al refresco de la interfaz.
- Escritura: formulario y guardado de pronosticos para partidos aun programados.

Variables opcionales:

```bash
set LOAD_TEST_USERS=40
set LOAD_TEST_PREFIX=carga
set LOAD_TEST_PASSWORD=CargaValquirias2026!
```

## Criterios iniciales de aceptacion

- Tasa de errores HTTP: menor a `1%`.
- Percentil `p95` de paginas HTML: menor a `800 ms`.
- Percentil `p95` de `/ranking/en-vivo/`: menor a `500 ms`.
- Sin respuestas `500`, bloqueos de base de datos ni agotamiento de conexiones.
- CPU sostenida por debajo de `70%` y RAM sin crecimiento continuo durante la prueba.

Para validar produccion, ejecuta la prueba contra PostgreSQL y el servidor real
(Gunicorn/Nginx o el runtime administrado del hosting), no contra `runserver` ni SQLite.
