from flask import Blueprint, request, redirect, url_for, flash, session, render_template
from database.conexion import obtener_conexion
import mysql.connector

transferencias_bp = Blueprint("transferencias", __name__, url_prefix="/transferencias")

@transferencias_bp.route("/nueva", methods=["GET", "POST"])
def nueva_transferencia():
    if "user_id" not in session:
        return redirect(url_for("autenticacion.iniciar_sesion"))

    cuenta_origen_param = request.args.get("id_cuenta")
    nombre_cuenta_origen = None
    cuentas_usuario = []

    # 👇 Consultamos nombre de cuenta origen y todas las cuentas del usuario
    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    if cuenta_origen_param:
        cursor.execute(
            "SELECT nombre FROM cuentas WHERE id = %s AND usuario_id = %s",
            (cuenta_origen_param, session["user_id"])
        )
        cuenta = cursor.fetchone()
        if cuenta:
            nombre_cuenta_origen = cuenta["nombre"]

    cursor.execute(
        "SELECT id, nombre, numero_cuenta FROM cuentas WHERE usuario_id = %s",
        (session["user_id"],)
    )
    cuentas_usuario = cursor.fetchall()

    cursor.close()
    conexion.close()

    if request.method == "POST":
        cuenta_origen = request.form.get("cuenta_origen")
        cuenta_destino = request.form.get("cuenta_destino")
        monto_str = request.form.get("monto", "0")

        try:
            monto = float(monto_str)
        except ValueError:
            flash("El monto ingresado no es válido.", "warning")
            return redirect(url_for("autenticacion.panel"))

        if monto <= 0:
            flash("El monto debe ser mayor a 0.", "warning")
            return redirect(url_for("autenticacion.panel"))

        if cuenta_origen == cuenta_destino:
            flash("No puedes transferir a la misma cuenta.", "warning")
            return redirect(url_for("autenticacion.panel"))

        conexion = obtener_conexion()
        cursor = None
        try:
            cursor = conexion.cursor(dictionary=True)
            cursor.execute(
                "SELECT saldo FROM cuentas WHERE id = %s AND usuario_id = %s",
                (cuenta_origen, session["user_id"])
            )
            origen = cursor.fetchone()

            if origen and origen["saldo"] >= monto:
                # Restar de la cuenta origen
                cursor.execute("UPDATE cuentas SET saldo = saldo - %s WHERE id = %s", (monto, cuenta_origen))
                # Sumar a la cuenta destino
                cursor.execute("UPDATE cuentas SET saldo = saldo + %s WHERE id = %s", (monto, cuenta_destino))
                # Registrar transacciones
                cursor.execute(
                    "INSERT INTO transacciones (cuenta_id, tipo, monto) VALUES (%s, %s, %s)",
                    (cuenta_origen, "transferencia", -monto)
                )
                cursor.execute(
                    "INSERT INTO transacciones (cuenta_id, tipo, monto) VALUES (%s, %s, %s)",
                    (cuenta_destino, "transferencia", monto)
                )
                conexion.commit()
                flash("Transferencia realizada con éxito.", "success")
            else:
                flash("Saldo insuficiente en la cuenta origen o cuenta no válida.", "danger")
        except mysql.connector.Error as e:
            flash(f"Error en la transferencia: {e}", "danger")
        finally:
            if cursor: cursor.close()
            if conexion: conexion.close()

        return redirect(url_for("autenticacion.panel"))

    # 👇 Pasamos datos al template
    return render_template(
        "transferencia.html",
        cuenta_origen=cuenta_origen_param,
        nombre_cuenta_origen=nombre_cuenta_origen,
        cuentas_usuario=cuentas_usuario
    )