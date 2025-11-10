from flask import Blueprint, request, redirect, url_for, flash, session, render_template
from database.conexion import obtener_conexion
import random
import mysql.connector

cuentas_bp = Blueprint("cuentas", __name__, url_prefix="/cuentas")

@cuentas_bp.route("/nueva", methods=["GET", "POST"])
def nueva_cuenta():
    if "user_id" not in session:
        return redirect(url_for("autenticacion.iniciar_sesion"))

    if request.method == "POST":
        tipo_cuenta = request.form.get("tipo_cuenta", "").strip()
        if not tipo_cuenta:
            flash("Selecciona un tipo de cuenta.", "warning")
            return render_template("nueva_cuenta.html")

        numero_cuenta = str(random.randint(10**9, 10**10 - 1))

        conexion = obtener_conexion()
        cursor = None
        try:
            cursor = conexion.cursor(dictionary=True)

            # 🔎 Verificar cuántas cuentas tiene el usuario y de qué tipo
            cursor.execute("SELECT tipo FROM cuentas WHERE usuario_id = %s", (session["user_id"],))
            cuentas_usuario = cursor.fetchall()
            tipos_existentes = [c["tipo"] for c in cuentas_usuario]

            # Restricción: máximo 2 cuentas (una corriente y una de ahorros)
            if "corriente" in tipos_existentes and tipo_cuenta == "corriente":
                flash("Ya tienes una cuenta corriente.", "warning")
                return render_template("nueva_cuenta.html")

            if "ahorros" in tipos_existentes and tipo_cuenta == "ahorros":
                flash("Ya tienes una cuenta de ahorros.", "warning")
                return render_template("nueva_cuenta.html")

            if len(tipos_existentes) >= 2:
                flash("Solo puedes tener dos cuentas: una corriente y una de ahorros.", "warning")
                return render_template("nueva_cuenta.html")

            # Verificar duplicado de número de cuenta
            cursor.execute("SELECT id FROM cuentas WHERE numero_cuenta = %s", (numero_cuenta,))
            if cursor.fetchone():
                flash("Error: el número de cuenta ya existe. Intenta de nuevo.", "danger")
                return render_template("nueva_cuenta.html")

            # Crear la nueva cuenta (ahora incluye 'nombre')
            cursor.execute(
                "INSERT INTO cuentas (usuario_id, numero_cuenta, tipo, saldo, nombre) VALUES (%s, %s, %s, %s, %s)",
                (session["user_id"], numero_cuenta, tipo_cuenta, 0, tipo_cuenta)  # 👈 usamos tipo_cuenta como nombre
            )
            conexion.commit()
            flash(f"Cuenta creada con éxito. Número: {numero_cuenta}", "success")
            return redirect(url_for("autenticacion.panel"))
        except mysql.connector.Error as e:
            flash(f"Error al crear la cuenta: {e}", "danger")
            return render_template("nueva_cuenta.html")
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    return render_template("nueva_cuenta.html")