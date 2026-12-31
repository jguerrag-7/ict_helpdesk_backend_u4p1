# J&G Mesa de Ayuda TI · Backend · Práctica U4-P1

Proyecto base de la práctica U4-P1.

## Requisitos

- Docker y Docker Compose

## Instalación

Descomprimir `inicio-U4P1.zip` y abrir una terminal en la carpeta `servidor`:

```bash
cp .env.example .env
```

Completar en `.env`: `POSTGRES_PASSWORD`, `SUPERVISOR_EMAIL`, `SUPERVISOR_PASSWORD`.

Completar también los datos de prueba: `SEED_DEMO_USERS=true`, `DEMO_TECHNICIAN_EMAIL`, `DEMO_USER_EMAIL` y `DEMO_USERS_PASSWORD`. Sin ellos no se crean el usuario, el técnico ni los tickets de prueba. Usar un correo distinto para cada cuenta.

Las contraseñas de las cuentas deben tener al menos 10 caracteres y no ser comunes ni solo números.

```bash
docker compose up --build -d
```

Si el puerto 5432 u 8000 está ocupado, cambiar `POSTGRES_PORT` o `API_PORT` en `.env`.

## GitHub Codespaces

Si la computadora no puede ejecutar Docker Desktop:

1. Descomprimir `inicio-U4P1.zip`.
2. Crear en GitHub un repositorio propio, privado y vacío.
3. Subir el contenido descomprimido, no el archivo ZIP. En una terminal, dentro de la carpeta que contiene `servidor` y `cliente`:

```bash
git init -b main
git add .
git commit -m "Proyecto base U4-P1"
git remote add origin <url-del-repositorio-propio>
git push -u origin main
```

4. En ese repositorio, **Code → Codespaces → Create codespace on main**. Abrir una terminal en `servidor` y seguir los pasos de instalación desde `cp .env.example .env`.

## Entorno virtual

Requiere Python 3.13. PostgreSQL sigue en Docker; Django se ejecuta en la computadora. Completar también `DJANGO_SECRET_KEY` en `.env` con un texto aleatorio de al menos 50 caracteres.

En Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Get-Content .env | Where-Object { $_ -match '^[A-Z_]+=' } | ForEach-Object { $k, $v = $_ -split '=', 2; Set-Item "env:$k" $v }
docker compose up -d db
```

En Linux o macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
set -a; source .env; set +a
docker compose up -d db
```

Después, ejecutar los comandos de [Migraciones con entorno virtual](#con-entorno-virtual) e iniciar el servidor:

```bash
python manage.py runserver
```

El contenedor `api` usa el mismo puerto 8000: si está encendido, detenerlo con `docker compose stop api`.

## Verificación

```bash
curl http://localhost:8000/api/health/
```

## Iniciar sesión

```bash
curl -X POST http://localhost:8000/api/auth/login/ -H "Content-Type: application/json" -d "{\"email\":\"<SUPERVISOR_EMAIL>\",\"password\":\"<SUPERVISOR_PASSWORD>\"}"
```

## Rutas

| Método | Ruta |
|---|---|
| POST | /api/auth/login/ |
| POST | /api/auth/refresh/ |
| POST | /api/auth/logout/ |
| GET | /api/auth/me/ |
| POST | /api/auth/change-password/ |
| GET | /api/menu/ |
| GET, POST | /api/categories/ |
| GET, PUT, PATCH, DELETE | /api/categories/{id}/ |
| GET, POST | /api/priorities/ |
| GET, PUT, PATCH, DELETE | /api/priorities/{id}/ |
| GET, POST | /api/tickets/ |
| GET, PATCH | /api/tickets/{id}/ |
| GET, POST | /api/tickets/{id}/comments/ |
| GET | /api/indicators/ |
| GET, POST | /api/users/ |
| GET, PUT, PATCH, DELETE | /api/users/{id}/ |
| GET | /api/brand/ |
| GET | /api/health/ |
| GET | /static/brand/ |

## Roles

Los roles son grupos de Django. La API los identifica con el código del campo `role`.

| Código en la API | Grupo de Django |
|---|---|
| user | Usuario |
| technician | Técnico |
| supervisor | Supervisor |

Si una cuenta está en varios grupos, se aplica el rol de mayor jerarquía. Sin ninguno de estos grupos, no tiene acceso a los módulos.

## Tickets

Flujo de estados, sin saltos ni retrocesos:

| Estado | Código en la API | Quién pasa el ticket a este estado |
|---|---|---|
| Abierto | open | Estado inicial |
| En proceso | in_progress | Técnico asignado |
| Resuelto | resolved | Técnico asignado |
| Cerrado | closed | Supervisor |

| Rol | Ve | Acciones |
|---|---|---|
| Usuario | Sus tickets | Crear y comentar |
| Técnico | Los que tiene asignados | Cambiar el estado y comentar |
| Supervisor | Todos | Asignar un técnico, cerrar y comentar |

Con `SEED_DEMO_USERS=true` y los datos `DEMO_*` completos en `.env`, se crean cuentas y tickets de prueba.

### Errores de la API

Los errores generales devuelven `{"detail": "mensaje"}`. Los de validación devuelven una lista de mensajes por campo: `{"title": ["mensaje"]}`.

## Tickets de la práctica

Genera 60 tickets ficticios con el código que asigna el docente. El mismo código produce siempre los mismos tickets, y repetir el comando los reemplaza:

```bash
docker compose exec api python manage.py generate_tickets <código>
```

Con entorno virtual: `python manage.py generate_tickets <código>`.

Los tickets se crean entre el 2026-10-01 y el 2026-11-30. Usar ese rango en los indicadores para no mezclar otros tickets.

## Indicadores

```text
GET /api/indicators/?date_from=2026-10-01&date_to=2026-11-30
```

Solo para el rol Supervisor. Las dos fechas son opcionales.

| Campo | Significado |
|---|---|
| total | Tickets creados en el período |
| resolved | Tickets que llegaron a «resuelto» (resueltos o cerrados) |
| average_resolution_hours | Promedio de horas entre la creación y la resolución, con un decimal |
| sla_evaluated | Tickets resueltos cuya prioridad tiene una política de SLA |
| sla_met | Tickets evaluados que cumplen el SLA |
| sla_compliance_percentage | Porcentaje de tickets resueltos que cumplen el SLA, con un decimal |
| by_category, by_technician | Los mismos datos por categoría y por técnico asignado |

- El período filtra por la fecha de creación, en la zona horaria America/Guayaquil, e incluye la fecha inicial y la final.
- Un ticket cumple el SLA si su tiempo de resolución, en horas de calendario, es menor o igual que las horas de su prioridad.
- Los tickets abiertos y en proceso no cuentan para el promedio ni para el SLA.
- Sin tickets resueltos en el período, el promedio y el porcentaje son `null`.
- Los tickets de una prioridad sin política de SLA no cuentan para el porcentaje.

| Prioridad | Plazo de SLA |
|---|---|
| Baja | 72 horas |
| Media | 24 horas |
| Alta | 8 horas |
| Crítica | 4 horas |

## Migraciones

Las migraciones no se guardan en Git: se generan en cada instalación.

### Con Docker

Al arrancar, el contenedor ejecuta `makemigrations` y `migrate` para todas las apps. Los archivos generados se conservan en el volumen `app_migrations`.

### Al agregar una app

1. Crear la app dentro de `apps/` con su archivo `migrations/__init__.py`. Sin ese archivo, Django no genera sus tablas.
2. En su `apps.py`, definir `name = "apps.<nombre>"`.
3. Agregar `"apps.<nombre>"` a `INSTALLED_APPS` en `config/settings.py`.
4. Reconstruir:

```bash
docker compose up --build -d
```

`entrypoint.sh` y `docker-compose.yml` no se modifican. Al agregar a una tabla con datos un campo obligatorio, definir `default` o `null=True`; de lo contrario, el contenedor no arranca.

### Con entorno virtual

`entrypoint.sh` no se ejecuta. Con las variables de `.env` definidas en la terminal y PostgreSQL disponible, ejecutar tras instalar el proyecto y después de cada cambio en los modelos:

```bash
python manage.py makemigrations
python manage.py migrate
```

La primera vez, ejecutar también:

```bash
python manage.py createcachetable
python manage.py seed_initial_data
```

## Registros

```bash
docker compose logs -f api
```

## Detener

```bash
docker compose down
```

## Reiniciar desde cero

```bash
docker compose down -v
docker compose up --build -d
```
