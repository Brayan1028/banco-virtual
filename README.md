# Banco Virtual — Despliegue en Render

Esta guía te lleva a producción usando Render con MySQL administrado.

## Requisitos
- Cuenta en GitHub y Render
- MySQL administrado (Render Databases, Railway, PlanetScale, etc.)

## Estructura relevante
- `app.py`: aplicación Flask
- `database/conexion.py`: conexión MySQL (lee variables de entorno)
- `requirements.txt`: dependencias (incluye gunicorn)
- `Procfile`: comando de inicio para Render
- `render.yaml`: definición del servicio (opcional pero recomendado)
- `database/schema.sql`: esquema SQL para crear tablas

## Variables de entorno (Render → Environment)
- `MYSQL_HOST`
- `MYSQL_USER`
- `MYSQL_PASSWORD`
- `MYSQL_DATABASE`
- `MYSQL_PORT` (ej. 3306)
- (Opcional) `FLASK_ENV=production`

## Pasos de despliegue
1. Haz push del repositorio a GitHub.
2. En Render: New → Web Service → Conecta el repositorio.
   - Render detectará `render.yaml`. Si no, configura manualmente:
     - Build Command: `pip install -r requirements.txt`
     - Start Command: `gunicorn app:app --bind 0.0.0.0:$PORT`
3. Crea una base de datos MySQL (Render Databases u otra). Copia credenciales a las Variables de Entorno.
4. Inicializa la base (si está vacía):
   - Ejecuta el contenido de `database/schema.sql` en tu MySQL administrado.
5. (Opcional) Migra datos desde XAMPP:
   - Exporta: `mysqldump -u root -p banco_virtual > dump.sql`
   - Importa: `mysql -h HOST -P PORT -u USER -p MYSQL_DATABASE < dump.sql`
6. Deploy. Verifica logs en Render (Events/Logs).

## Conexión a la BD en producción
`database/conexion.py` usa variables de entorno:
```python
host = os.getenv("MYSQL_HOST", "localhost")
user = os.getenv("MYSQL_USER", "root")
password = os.getenv("MYSQL_PASSWORD", "")
database = os.getenv("MYSQL_DATABASE", "banco_virtual")
port = int(os.getenv("MYSQL_PORT", "3306"))
```
En local, si no defines variables, seguirá usando localhost.

## Notas de seguridad
- No subas credenciales a Git. Usa variables de entorno en Render.
- Mantén `debug=False` en producción.

## Troubleshooting
- Error de conexión MySQL: revisa host, puerto, user/password y permisos de IP.
- H10/Start failed: revisa `Procfile` y que `gunicorn` esté instalado.
- 500 en rutas con BD: confirma que corriste `schema.sql` y que las tablas existen.
