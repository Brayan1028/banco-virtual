from flask import Blueprint, request, redirect, url_for, flash, session, render_template
from database.conexion import obtener_conexion
import mysql.connector

transacciones_bp = Blueprint("transacciones", __name__, url_prefix="/transacciones")

# -------------------------
# DEPÓSITO
# -------------------------
@transacciones_bp.route("/depositar", methods=["GET", "POST"])
def depositar():
    if "user_id" not in session:
        return redirect(url_for("autenticacion.iniciar_sesion"))

    # 👇 Capturamos el id_cuenta desde la URL
    id_cuenta = request.args.get("id_cuenta")

    if request.method == "POST":
        cuenta_id = request.form.get("id_cuenta")
        monto_str = request.form.get("monto", "0").strip()

        try:
            monto = float(monto_str)
        except ValueError:
            flash("Monto inválido.", "warning")
            return redirect(url_for("autenticacion.panel"))

        if monto <= 0:
            flash("El monto debe ser mayor a 0.", "warning")
            return redirect(url_for("autenticacion.panel"))

        conexion = obtener_conexion()
        cursor = None
        try:
            cursor = conexion.cursor()
            cursor.execute("UPDATE cuentas SET saldo = saldo + %s WHERE id = %s", (monto, cuenta_id))
            cursor.execute(
                "INSERT INTO transacciones (cuenta_id, tipo, monto) VALUES (%s, %s, %s)",
                (cuenta_id, "deposito", monto)
            )
            conexion.commit()
            flash("Depósito realizado.", "success")
            return redirect(url_for("autenticacion.panel"))
        except mysql.connector.Error as e:
            flash(f"Error al depositar: {e}", "danger")
            return render_template("depositar.html", id_cuenta=id_cuenta)
        finally:
            if cursor: cursor.close()
            if conexion: conexion.close()

    return render_template("depositar.html", id_cuenta=id_cuenta)


# -------------------------
# RETIRO
# -------------------------
@transacciones_bp.route("/retirar", methods=["GET", "POST"])
def retirar():
    if "user_id" not in session:
        return redirect(url_for("autenticacion.iniciar_sesion"))

    # 👇 Capturamos el id_cuenta desde la URL
    id_cuenta = request.args.get("id_cuenta")

    if request.method == "POST":
        cuenta_id = request.form.get("id_cuenta")
        monto_str = request.form.get("monto", "0").strip()

        try:
            monto = float(monto_str)
        except ValueError:
            flash("Monto inválido.", "warning")
            return redirect(url_for("autenticacion.panel"))

        if monto <= 0:
            flash("El monto debe ser mayor a 0.", "warning")
            return redirect(url_for("autenticacion.panel"))

        conexion = obtener_conexion()
        cursor = None
        try:
            cursor = conexion.cursor(dictionary=True)
            cursor.execute("SELECT saldo FROM cuentas WHERE id = %s", (cuenta_id,))
            cuenta = cursor.fetchone()

            if cuenta and cuenta["saldo"] >= monto:
                cursor = conexion.cursor()
                cursor.execute("UPDATE cuentas SET saldo = saldo - %s WHERE id = %s", (monto, cuenta_id))
                cursor.execute(
                    "INSERT INTO transacciones (cuenta_id, tipo, monto) VALUES (%s, %s, %s)",
                    (cuenta_id, "retiro", monto)
                )
                conexion.commit()
                flash("Retiro realizado.", "success")
            else:
                flash("Saldo insuficiente.", "danger")

            return redirect(url_for("autenticacion.panel"))
        except mysql.connector.Error as e:
            flash(f"Error al retirar: {e}", "danger")
            return render_template("retirar.html", id_cuenta=id_cuenta)
        finally:
            if cursor: cursor.close()
            if conexion: conexion.close()

    return render_template("retirar.html", id_cuenta=id_cuenta)


# -------------------------
# HISTORIAL
# -------------------------
@transacciones_bp.route("/historial/<int:id_cuenta>")
def historial(id_cuenta):
    if "user_id" not in session:
        return redirect(url_for("autenticacion.iniciar_sesion"))

    conexion = obtener_conexion()
    cursor = None
    transacciones = []
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM transacciones WHERE cuenta_id = %s ORDER BY fecha DESC",
            (id_cuenta,)
        )
        transacciones = cursor.fetchall()
    except mysql.connector.Error as e:
        flash(f"Error al obtener historial: {e}", "danger")
    finally:
        if cursor: cursor.close()
        if conexion: conexion.close()

    # 👇 Pasamos también cuenta_id al template
    return render_template("historial.html", transacciones=transacciones, cuenta_id=id_cuenta)