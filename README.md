# Polla Valquirias 2026

Aplicacion web Django para una polla mundialista del equipo femenino Valquirias FC.

## Funcionalidades

- Registro con nombre, apellido, correo, celular +57, tipo de participante, comprobante de pago y contrasena.
- Inicio de sesion con correo y contrasena.
- Panel principal con bienvenida, proximos partidos y ranking.
- Listado de partidos del Mundial 2026.
- Formulario de pronosticos por marcador local y visitante.
- Bloqueo automatico de pronosticos cuando el partido ya inicio.
- Registro de resultados reales desde Django Admin.
- Calculo automatico de puntos y ranking general.
- Reglas de puntaje: 1 punto por participar, 2 por acertar ganador o empate y 4 por marcador exacto.
- Ranking profesional con columnas dinamicas para cada partido `En juego`.
- Seccion de reglas.
- Diseno responsive con Bootstrap y estilo visual Valquirias FC.

## Requisitos

- Python 3.11+
- Django 5.2 LTS
- PostgreSQL para produccion o entornos compartidos.

## Instalacion rapida con SQLite

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Luego abre `http://127.0.0.1:8000/`.

`migrate` carga automaticamente el calendario base del Mundial 2026. Para insertar partidos base faltantes:

```bash
python manage.py load_world_cup_schedule
```

Usuarios de prueba:

- Admin app: `admin@valquiriasfc.com` / `admin12345`
- Admin Django: `admin` / `admin12345`
- 20 participantes: `participante01@valquiriasfc.com` a `participante20@valquiriasfc.com` / `valquiria123`

Para reiniciar la base SQLite local desde cero, elimina `db.sqlite3` y ejecuta de nuevo:

```bash
python manage.py migrate
python manage.py seed_demo
```

La migracion crea los equipos y 104 partidos del calendario base. La semilla agrega un solo administrador y los 20 perfiles de prueba sobre una base nueva.

## Usar PostgreSQL

Define `DATABASE_URL` antes de ejecutar migraciones:

```bash
set DATABASE_URL=postgresql://usuario:password@localhost:5432/polla_valquirias
python manage.py migrate
python manage.py seed_demo
```

## Produccion

Copia las variables documentadas en `.env.example` al panel de tu proveedor. Las esenciales son `DJANGO_DEBUG=False`, `SECRET_KEY`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` y `DATABASE_URL`.

```bash
python manage.py collectstatic --noinput
python manage.py migrate
python manage.py check --deploy
gunicorn polla_valquirias.wsgi:application --workers 2 --threads 4 --timeout 30
```

Los estaticos se sirven con WhiteNoise. Los comprobantes de pago requieren almacenamiento persistente y privado en produccion; no deben guardarse en un disco efimero. Mientras `SECURE_HSTS_PRELOAD=False`, `check --deploy` muestra una advertencia deliberada; activalo solamente cuando tu dominio definitivo y todos sus subdominios tengan HTTPS permanente.

## Prueba de carga con 40 usuarias

El endpoint de ranking en vivo tiene una cache breve de 3 segundos y el ranking precarga sus pronosticos para evitar consultas por cada fila. Prepara datos en un ambiente de pruebas y ejecuta Locust:

```bash
pip install -r load_tests/requirements.txt
python manage.py seed_load_test --reset --users 40 --live-ranking
locust -f load_tests/locustfile.py --host http://127.0.0.1:8000
```

Las credenciales y escenarios se detallan en `load_tests/README.md`. Revisa p95/p99, errores HTTP, requests por segundo, CPU, RAM y conexiones PostgreSQL.

## Administracion

Entra a `http://127.0.0.1:8000/admin/` con el usuario admin. Desde ahi puedes:

- Crear equipos.
- Crear partidos o modificar los partidos base del Mundial 2026.
- Revisar el comprobante de pago de `$80.000` enviado al Nequi `3228444128`.
- Eliminar cuentas desde perfiles si el comprobante no se valida.
- Marcar partidos como `En juego` y actualizar el marcador parcial.
- Marcar partidos como `Finalizado` cuando termine el partido para guardar puntos oficiales.
- Cargar o editar resultados reales.
- Consultar las reglas fijas de puntaje: 1, 2 y 4 puntos.
- Revisar pronosticos.

Mientras un partido esta `En juego`, el ranking calcula puntos provisionales sin guardarlos como definitivos. Al guardar un partido como `Finalizado` con marcador, las predicciones asociadas recalculan sus puntos oficiales automaticamente.

Los registros nuevos deben subir un comprobante JPG, PNG o PDF de maximo 5 MB. En desarrollo estos archivos se guardan en `media/payment_receipts/` y se revisan desde el admin.

El calendario inicial incluye la fase de grupos y llaves de eliminacion cargadas desde `pool/world_cup_schedule.py`. Los partidos quedan como registros editables de `Match` en Django Admin.

## Estructura principal

- `polla_valquirias/`: configuracion del proyecto Django.
- `pool/models.py`: modelos de participantes, equipos, partidos, pronosticos y reglas.
- `pool/views.py`: vistas de registro, panel, partidos, pronosticos, ranking y reglas.
- `pool/forms.py`: formularios de registro y pronosticos.
- `pool/templates/pool/`: templates Bootstrap.
- `pool/static/pool/styles.css`: estilos visuales.
- `pool/management/commands/seed_demo.py`: datos de prueba.
- `pool/management/commands/load_world_cup_schedule.py`: carga del calendario base si faltan partidos.
- `pool/world_cup_schedule.py`: fuente del calendario Mundial 2026 entregado para la app.
