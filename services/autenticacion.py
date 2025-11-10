from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from database.conexion import obtener_conexion
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash

autenticacion_bp = Blueprint("autenticacion", __name__, url_prefix="/autenticacion")

@autenticacion_bp.route("/registro", methods=["GET", "POST"])
def registro():
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        correo = request.form.get("email", "").strip()
        contraseña = request.form.get("contraseña", "")

        if not nombre or not correo or not contraseña:
            flash("Completa todos los campos.", "warning")
            return render_template("registro.html")

        hash_contraseña = generate_password_hash(contraseña)

        conexion = obtener_conexion()
        cursor = None
        try:
            cursor = conexion.cursor(dictionary=True)
            # 🔧 Cambiado de 'usuarios' a 'users'
            cursor.execute("SELECT id FROM users WHERE email = %s", (correo,))
            if cursor.fetchone():
                flash("El correo ya está registrado.", "warning")
                return render_template("registro.html")

            # 🔧 Cambiado de 'usuarios' a 'users'
            cursor.execute(
                "INSERT INTO users (nombre, email, password) VALUES (%s, %s, %s)",
                (nombre, correo, hash_contraseña)
            )
            conexion.commit()
            flash("Usuario registrado con éxito.", "success")
            return redirect(url_for("autenticacion.iniciar_sesion"))
        except mysql.connector.Error as e:
            flash(f"Error al registrar: {e}", "danger")
            return render_template("registro.html")
        finally:
            if cursor: cursor.close()
            if conexion: conexion.close()

    return render_template("registro.html")


@autenticacion_bp.route("/login", methods=["GET", "POST"])
def iniciar_sesion():
    if request.method == "POST":
        correo = request.form.get("email", "").strip()
        contraseña = request.form.get("contraseña", "")

        if not correo or not contraseña:
            flash("Completa todos los campos.", "warning")
            return render_template("login.html")

        conexion = obtener_conexion()
        cursor = None
        try:
            cursor = conexion.cursor(dictionary=True)
            # 🔧 Cambiado de 'usuarios' a 'users'
            cursor.execute("SELECT * FROM users WHERE email = %s", (correo,))
            usuario = cursor.fetchone()

            if usuario and check_password_hash(usuario["password"], contraseña):
                session["user_id"] = usuario["id"]
                session["name"] = usuario["nombre"]
                flash("Inicio de sesión exitoso.", "success")
                return redirect(url_for("autenticacion.panel"))
            else:
                flash("Credenciales incorrectas.", "danger")
        except mysql.connector.Error as e:
            flash(f"Error al iniciar sesión: {e}", "danger")
        finally:
            if cursor: cursor.close()
            if conexion: conexion.close()

    return render_template("login.html")


@autenticacion_bp.route("/panel")
def panel():
    if "user_id" not in session:
        return redirect(url_for("autenticacion.iniciar_sesion"))

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute(
        "SELECT id, nombre, tipo, numero_cuenta, saldo FROM cuentas WHERE usuario_id = %s",
        (session["user_id"],)
    )
    cuentas = cursor.fetchall()
    cursor.close()
    conexion.close()

    return render_template("panel.html", nombre=session.get("name", ""), cuentas=cuentas)


@autenticacion_bp.route("/logout")
def cerrar_sesion():
    session.clear()
    flash("Sesión cerrada.", "info")
    return redirect(url_for("autenticacion.iniciar_sesion"))