import os
import mysql.connector
from mysql.connector import Error

def obtener_conexion():
    """
    Crea y devuelve una conexión a la base de datos MySQL.
    Lee credenciales desde variables de entorno en producción:
      MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE, MYSQL_PORT
    Si no están presentes, usa los valores locales por defecto.
    """
    host = os.getenv("MYSQL_HOST", "localhost")
    user = os.getenv("MYSQL_USER", "root")
    password = os.getenv("MYSQL_PASSWORD", "")
    database = os.getenv("MYSQL_DATABASE", "banco_virtual")
    port = int(os.getenv("MYSQL_PORT", "3306"))

    try:
        conexion = mysql.connector.connect(
            host=host,
            user=user,
            password=password,
            database=database,
            port=port,
        )
        if conexion.is_connected():
            print("✅ Conexión a MySQL establecida.")
            return conexion
    except Error as e:
        print(f"❌ Error al conectar a MySQL: {e}")
        return None