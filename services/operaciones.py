from flask import Blueprint, request, redirect, url_for, flash, session, render_template
from database.conexion import obtener_conexion
import mysql.connector
from models.transaccion import Transaccion   # 👈 Importamos tu clase

operaciones_bp = Blueprint("operaciones", __name__, url_prefix="/operaciones")

# -------------------------
# DEPÓSITO
# -------------------------
@operaciones_bp.route("/depositar", methods=["GET", "POST"])
def depositar():
    if "user_id" not in session:
        return redirect(url_for("autenticacion.iniciar_sesion"))

    id_cuenta = request.args.get("id_cuenta")
    nombre_cuenta = None

    # 👇 Antes de mostrar el formulario, buscamos el nombre de la cuenta
    if id_cuenta:
        conexion = obtener_conexion()
        cursor = conexion.cursor(dictionary=True)
        cursor.execute("SELECT nombre FROM cuentas WHERE id = %s AND usuario_id = %s", (id_cuenta, session["user_id"]))
        cuenta = cursor.fetchone()
        if cuenta:
            nombre_cuenta = cuenta["nombre"]
        cursor.close()
        conexion.close()

    if request.method == "POST":
        cuenta_id = request.form.get("id_cuenta")
        monto = float(request.form.get("monto", "0"))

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

            # 👇 Creamos el objeto Transaccion (no cambia la lógica de DB)
            nueva_transaccion = Transaccion(
                id=None,
                cuenta_id=cuenta_id,
                tipo="deposito",
                monto=monto
            )
            print(nueva_transaccion)

            flash("Depósito realizado.", "success")
        except mysql.connector.Error as e:
            flash(f"Error al depositar: {e}", "danger")
        finally:
            if cursor: cursor.close()
            if conexion: conexion.close()

        return redirect(url_for("autenticacion.panel"))

    return render_template("depositar.html", id_cuenta=id_cuenta, nombre_cuenta=nombre_cuenta)


# -------------------------
# RETIRO
# -------------------------
@operaciones_bp.route("/retirar", methods=["GET", "POST"])
def retirar():
    if "user_id" not in session:
        return redirect(url_for("autenticacion.iniciar_sesion"))

    id_cuenta = request.args.get("id_cuenta")
    nombre_cuenta = None

    # 👇 Antes de mostrar el formulario, buscamos el nombre de la cuenta
    if id_cuenta:
        conexion = obtener_conexion()
        cursor = conexion.cursor(dictionary=True)
        cursor.execute("SELECT nombre FROM cuentas WHERE id = %s AND usuario_id = %s", (id_cuenta, session["user_id"]))
        cuenta = cursor.fetchone()
        if cuenta:
            nombre_cuenta = cuenta["nombre"]
        cursor.close()
        conexion.close()

    if request.method == "POST":
        cuenta_id = request.form.get("id_cuenta")
        monto = float(request.form.get("monto", "0"))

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

                # 👇 Creamos el objeto Transaccion
                nueva_transaccion = Transaccion(
                    id=None,
                    cuenta_id=cuenta_id,
                    tipo="retiro",
                    monto=monto
                )
                print(nueva_transaccion)

                flash("Retiro realizado.", "success")
            else:
                flash("Saldo insuficiente.", "danger")
        except mysql.connector.Error as e:
            flash(f"Error al retirar: {e}", "danger")
        finally:
            if cursor: cursor.close()
            if conexion: conexion.close()

        return redirect(url_for("autenticacion.panel"))

    return render_template("retirar.html", id_cuenta=id_cuenta, nombre_cuenta=nombre_cuenta)


# -------------------------
# SELECCIONAR CUENTA
# -------------------------
@operaciones_bp.route("/seleccionar_cuenta")
def seleccionar_cuenta():
    if "user_id" not in session:
        return redirect(url_for("autenticacion.iniciar_sesion"))

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute(
        "SELECT id, nombre, tipo FROM cuentas WHERE usuario_id = %s",
        (session["user_id"],)
    )
    cuentas = cursor.fetchall()
    cursor.close()
    conexion.close()

    return render_template("seleccionar_cuenta.html", cuentas=cuentas)