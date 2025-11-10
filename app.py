import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from datetime import datetime
from database.conexion import obtener_conexion
from werkzeug.security import check_password_hash, generate_password_hash
import mysql.connector
import random

# Rutas absolutas para carpetas templates y static
base_dir = os.path.abspath(os.path.dirname(__file__))
template_path = os.path.join(base_dir, "templates")
static_path = os.path.join(base_dir, "static")

app = Flask(__name__, template_folder=template_path, static_folder=static_path)
app.secret_key = "clave_segura_banco_virtual_123"

# Blueprints desde services
from services.autenticacion import autenticacion_bp
from services.operaciones import operaciones_bp
from services.transferencia import transferencias_bp

# Blueprints desde routes
from routes.cuentas import cuentas_bp
from routes.transacciones import transacciones_bp

# Registro de Blueprints
app.register_blueprint(autenticacion_bp)
app.register_blueprint(operaciones_bp)
app.register_blueprint(transferencias_bp)
app.register_blueprint(cuentas_bp)
app.register_blueprint(transacciones_bp)

# ============================================
# FUNCIONES AUXILIARES PARA BASE DE DATOS
# ============================================

def generar_numero_cuenta(tipo):
    """Genera un número de cuenta único"""
    prefijo = "5678" if tipo == "ahorros" else "1234"
    sufijo = ''.join([str(random.randint(0, 9)) for _ in range(8)])
    return prefijo + sufijo

def obtener_cuentas_usuario(user_id):
    """Obtiene todas las cuentas de un usuario desde la BD"""
    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute(
        "SELECT id, nombre, tipo, numero_cuenta, saldo FROM cuentas WHERE usuario_id = %s",
        (user_id,)
    )
    cuentas = cursor.fetchall()
    cursor.close()
    conexion.close()
    return cuentas

def obtener_transacciones_usuario(user_id, limite=10):
    """Obtiene las últimas transacciones de todas las cuentas del usuario"""
    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("""
        SELECT t.*, c.nombre as nombre_cuenta, c.tipo as tipo_cuenta, c.numero_cuenta as numero_cuenta
        FROM transacciones t
        JOIN cuentas c ON t.cuenta_id = c.id
        WHERE c.usuario_id = %s
        ORDER BY t.fecha DESC
        LIMIT %s
    """, (user_id, limite))
    transacciones = cursor.fetchall()
    cursor.close()
    conexion.close()
    return transacciones

def calcular_estadisticas_usuario(user_id):
    """Calcula balance total, ingresos y gastos del mes"""
    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)
    
    # Balance total
    cursor.execute(
        "SELECT SUM(saldo) as total FROM cuentas WHERE usuario_id = %s",
        (user_id,)
    )
    balance = cursor.fetchone()
    balance_total = float(balance['total']) if balance['total'] else 0
    
    # Ingresos del mes (depósitos)
    cursor.execute("""
        SELECT SUM(t.monto) as total
        FROM transacciones t
        JOIN cuentas c ON t.cuenta_id = c.id
        WHERE c.usuario_id = %s 
        AND t.tipo = 'deposito'
        AND MONTH(t.fecha) = MONTH(CURDATE())
        AND YEAR(t.fecha) = YEAR(CURDATE())
    """, (user_id,))
    ingresos = cursor.fetchone()
    ingresos_mes = float(ingresos['total']) if ingresos['total'] else 0
    
    # Gastos del mes (retiros)
    cursor.execute("""
        SELECT SUM(t.monto) as total
        FROM transacciones t
        JOIN cuentas c ON t.cuenta_id = c.id
        WHERE c.usuario_id = %s 
        AND t.tipo = 'retiro'
        AND MONTH(t.fecha) = MONTH(CURDATE())
        AND YEAR(t.fecha) = YEAR(CURDATE())
    """, (user_id,))
    gastos = cursor.fetchone()
    gastos_mes = float(gastos['total']) if gastos['total'] else 0
    
    cursor.close()
    conexion.close()
    
    return balance_total, ingresos_mes, gastos_mes

# ============================================
# RUTAS PRINCIPALES
# ============================================

@app.route("/")
def inicio():
    return redirect(url_for('inicio_moderno'))

@app.route("/inicio_moderno")
def inicio_moderno():
    return render_template("nuevo_modelo/inicio_moderno.html")

@app.route("/login_moderno")
def login_moderno():
    return render_template("nuevo_modelo/login_moderno.html")

@app.route("/registro_moderno")
def registro_moderno():
    return render_template("nuevo_modelo/registro_moderno.html")

# ✅ Procesar registro con BD - ARREGLADO
@app.route("/procesar_registro", methods=["POST"])
def procesar_registro():
    nombre = request.form.get("nombre", "").strip()
    email = request.form.get("email", "").strip()
    clave = request.form.get("clave", "")
    
    if not nombre or not email or not clave:
        flash("Completa todos los campos.", "warning")
        return redirect(url_for('registro_moderno'))
    
    if len(clave) < 8:
        flash("La contraseña debe tener al menos 8 caracteres.", "warning")
        return redirect(url_for('registro_moderno'))
    
    hash_clave = generate_password_hash(clave)
    
    conexion = obtener_conexion()
    cursor = None
    try:
        cursor = conexion.cursor(dictionary=True)
        
        # Verificar si el email ya existe
        cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
        if cursor.fetchone():
            flash("El correo ya está registrado.", "warning")
            return redirect(url_for('registro_moderno'))
        
        # Insertar usuario (sin columna 'name')
        cursor.execute(
            "INSERT INTO users (nombre, email, password) VALUES (%s, %s, %s)",
            (nombre, email, hash_clave)
        )
        conexion.commit()
        
        flash("¡Registro exitoso! Ahora inicia sesión.", "success")
        return redirect(url_for('login_moderno'))  # ✅ REDIRECCIÓN CORRECTA
        
    except mysql.connector.Error as e:
        flash(f"Error al registrar: {e}", "danger")
        return redirect(url_for('registro_moderno'))
    finally:
        if cursor: cursor.close()
        if conexion: conexion.close()

@app.route("/procesar_transferencia", methods=["POST"])
def procesar_transferencia():
    if 'user_id' not in session:
        return redirect(url_for('login_moderno'))

    origen = request.form.get('origen')
    destino = request.form.get('destino')
    try:
        monto = float(request.form.get('monto', 0))
    except (TypeError, ValueError):
        monto = 0

    # Validaciones básicas
    if origen not in ('ahorros', 'corriente') or destino not in ('ahorros', 'corriente'):
        flash("Selecciona cuentas válidas.", "warning")
        return redirect(url_for('transferencia_moderno'))
    if origen == destino:
        flash("El origen y destino deben ser diferentes.", "warning")
        return redirect(url_for('transferencia_moderno', origen=origen))
    if monto <= 0:
        flash("Monto inválido.", "warning")
        return redirect(url_for('transferencia_moderno', origen=origen))

    conexion = obtener_conexion()
    cursor = None
    try:
        cursor = conexion.cursor(dictionary=True)

        # Obtener cuentas del usuario
        cursor.execute(
            "SELECT id, tipo, numero_cuenta, saldo FROM cuentas WHERE usuario_id = %s",
            (session['user_id'],)
        )
        cuentas = cursor.fetchall()
        cuenta_origen = next((c for c in cuentas if c['tipo'] == origen), None)
        cuenta_destino = next((c for c in cuentas if c['tipo'] == destino), None)

        if not cuenta_origen or not cuenta_destino:
            flash("No se encontraron las cuentas seleccionadas.", "danger")
            return redirect(url_for('transferencia_moderno', origen=origen))

        if float(cuenta_origen['saldo']) < monto:
            flash("Saldo insuficiente en la cuenta de origen.", "danger")
            return redirect(url_for('transferencia_moderno', origen=origen))

        # Actualizar saldos y registrar transacciones en una transacción DB
        cursor2 = conexion.cursor()
        # Debitar origen
        cursor2.execute(
            "UPDATE cuentas SET saldo = saldo - %s WHERE id = %s",
            (monto, cuenta_origen['id'])
        )
        # Acreditar destino
        cursor2.execute(
            "UPDATE cuentas SET saldo = saldo + %s WHERE id = %s",
            (monto, cuenta_destino['id'])
        )
        # Registrar movimientos
        cursor2.execute(
            "INSERT INTO transacciones (cuenta_id, tipo, monto, descripcion) VALUES (%s, %s, %s, %s)",
            (cuenta_origen['id'], 'retiro', monto, 'Transferencia enviada')
        )
        cursor2.execute(
            "INSERT INTO transacciones (cuenta_id, tipo, monto, descripcion) VALUES (%s, %s, %s, %s)",
            (cuenta_destino['id'], 'deposito', monto, 'Transferencia recibida')
        )

        conexion.commit()

        # Datos para comprobante
        origen_str = ("Cuenta Ahorros" if origen == 'ahorros' else "Cuenta Corriente") + \
                     " - ****" + cuenta_origen['numero_cuenta'][-4:]
        destino_str = ("Cuenta Ahorros" if destino == 'ahorros' else "Cuenta Corriente") + \
                      " - ****" + cuenta_destino['numero_cuenta'][-4:]

        return render_template(
            "nuevo_modelo/confirmacion_transferencia.html",
            usuario=session.get('usuario'),
            origen=origen_str,
            destino=destino_str,
            monto=monto
        )

    except mysql.connector.Error as e:
        conexion.rollback()
        flash(f"Error al transferir: {e}", "danger")
        return redirect(url_for('transferencia_moderno', origen=origen))
    finally:
        if cursor: cursor.close()
        if conexion: conexion.close()

# ✅ Procesar login con BD
@app.route("/pagina_unificada", methods=["GET", "POST"])
def pagina_unificada():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        clave = request.form.get("clave", "")
        
        if not email or not clave:
            flash("Completa todos los campos.", "warning")
            return redirect(url_for('login_moderno'))
        
        conexion = obtener_conexion()
        cursor = None
        try:
            cursor = conexion.cursor(dictionary=True)
            cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
            usuario = cursor.fetchone()
            
            if usuario and check_password_hash(usuario["password"], clave):
                session["user_id"] = usuario["id"]
                session["usuario"] = (usuario.get("nombre") or usuario.get("name") or usuario.get("email"))
                session["email"] = usuario["email"]
                session["logueado"] = True
                
                # Verificar si tiene cuentas
                cursor.execute("SELECT COUNT(*) as total FROM cuentas WHERE usuario_id = %s", (usuario["id"],))
                resultado = cursor.fetchone()
                
                if resultado['total'] == 0:
                    # Usuario nuevo sin cuentas
                    flash("¡Bienvenido! Crea tus cuentas bancarias.", "success")
                    return redirect(url_for('crear_cuentas'))
                else:
                    flash("Inicio de sesión exitoso.", "success")
            else:
                flash("Credenciales incorrectas.", "danger")
                return redirect(url_for('login_moderno'))
                
        except mysql.connector.Error as e:
            flash(f"Error al iniciar sesión: {e}", "danger")
            return redirect(url_for('login_moderno'))
        finally:
            if cursor: cursor.close()
            if conexion: conexion.close()
    
    # Verificar si el usuario está logueado
    if 'user_id' not in session:
        return redirect(url_for('login_moderno'))
    
    # Obtener datos desde la BD
    cuentas = obtener_cuentas_usuario(session['user_id'])
    transacciones = obtener_transacciones_usuario(session['user_id'], 4)
    balance_total, ingresos_mes, gastos_mes = calcular_estadisticas_usuario(session['user_id'])
    
    # Calcular saldos individuales
    saldo_ahorros = 0
    saldo_corriente = 0
    numero_ahorros = "****0000"
    numero_corriente = "****0000"
    
    for cuenta in cuentas:
        if cuenta['tipo'] == 'ahorros':
            saldo_ahorros = float(cuenta['saldo'])
            numero_ahorros = "****" + cuenta['numero_cuenta'][-4:]
        elif cuenta['tipo'] == 'corriente':
            saldo_corriente = float(cuenta['saldo'])
            numero_corriente = "****" + cuenta['numero_cuenta'][-4:]
    
    datos = {
        'usuario': session.get('usuario'),
        'activo': 'panel',
        'saldo_ahorros': saldo_ahorros,
        'saldo_corriente': saldo_corriente,
        'numero_ahorros': numero_ahorros,
        'numero_corriente': numero_corriente,
        'balance_total': balance_total,
        'ingresos_mes': ingresos_mes,
        'gastos_mes': gastos_mes,
        'transacciones': transacciones
    }
    
    return render_template("nuevo_modelo/pagina_unificada.html", **datos)

# ✅ Crear cuentas (usuarios nuevos)
@app.route("/crear_cuentas")
def crear_cuentas():
    if 'user_id' not in session:
        return redirect(url_for('login_moderno'))
    
    cuentas = obtener_cuentas_usuario(session['user_id'])
    cuentas_creadas = [c['tipo'] for c in cuentas]
    
    # Guardar en sesión para uso en plantillas
    session['cuentas_creadas'] = cuentas_creadas

    return render_template(
        "nuevo_modelo/crear_cuentas.html", 
        usuario=session.get('usuario'),
        cuentas_creadas=cuentas_creadas,
        activo="panel"
    )

@app.route("/procesar_crear_cuentas", methods=["POST"])
def procesar_crear_cuentas():
    if 'user_id' not in session:
        return redirect(url_for('login_moderno'))
    
    tipo_cuenta = request.form.get("tipo_cuenta")
    
    if tipo_cuenta not in ['ahorros', 'corriente']:
        flash("Tipo de cuenta inválido.", "danger")
        return redirect(url_for('crear_cuentas'))
    
    conexion = obtener_conexion()
    cursor = None
    try:
        cursor = conexion.cursor(dictionary=True)
        
        # Verificar si ya tiene este tipo de cuenta
        cursor.execute(
            "SELECT id FROM cuentas WHERE usuario_id = %s AND tipo = %s",
            (session['user_id'], tipo_cuenta)
        )
        if cursor.fetchone():
            flash(f"Ya tienes una cuenta de {tipo_cuenta}.", "warning")
            return redirect(url_for('crear_cuentas'))
        
        # Crear la cuenta
        numero_cuenta = generar_numero_cuenta(tipo_cuenta)
        nombre_cuenta = f"Cuenta {tipo_cuenta.capitalize()}"
        
        cursor.execute(
            "INSERT INTO cuentas (usuario_id, nombre, tipo, numero_cuenta, saldo) VALUES (%s, %s, %s, %s, %s)",
            (session['user_id'], nombre_cuenta, tipo_cuenta, numero_cuenta, 0.00)
        )
        conexion.commit()
        
        flash(f"Cuenta de {tipo_cuenta} creada exitosamente.", "success")
        
        # Verificar cuántas cuentas tiene
        cursor.execute("SELECT COUNT(*) as total FROM cuentas WHERE usuario_id = %s", (session['user_id'],))
        total = cursor.fetchone()['total']
        
        if total >= 2:
            return redirect(url_for('pagina_unificada'))
        else:
            return redirect(url_for('crear_cuentas'))
            
    except mysql.connector.Error as e:
        flash(f"Error al crear cuenta: {e}", "danger")
        return redirect(url_for('crear_cuentas'))
    finally:
        if cursor: cursor.close()
        if conexion: conexion.close()

# ✅ Depositar con BD
@app.route("/depositar_moderno")
def depositar_moderno():
    if 'user_id' not in session:
        return redirect(url_for('login_moderno'))
    
    cuentas = obtener_cuentas_usuario(session['user_id'])
    saldo_ahorros = 0
    saldo_corriente = 0
    numero_ahorros = "****0000"
    numero_corriente = "****0000"
    
    for cuenta in cuentas:
        if cuenta['tipo'] == 'ahorros':
            saldo_ahorros = float(cuenta['saldo'])
            numero_ahorros = "****" + cuenta['numero_cuenta'][-4:]
        elif cuenta['tipo'] == 'corriente':
            saldo_corriente = float(cuenta['saldo'])
            numero_corriente = "****" + cuenta['numero_cuenta'][-4:]
    
    # Preferencia de cuenta desde query (?cuenta=ahorros|corriente)
    cuenta_pref = request.args.get('cuenta')
    if cuenta_pref not in ('ahorros', 'corriente'):
        cuenta_pref = None

    datos = {
        'usuario': session.get('usuario'),
        'activo': 'panel',
        'saldo_ahorros': saldo_ahorros,
        'saldo_corriente': saldo_corriente,
        'numero_ahorros': numero_ahorros,
        'numero_corriente': numero_corriente,
        'cuenta_pref': cuenta_pref
    }
    
    return render_template("nuevo_modelo/depositar_moderno.html", **datos)

@app.route("/procesar_deposito", methods=["POST"])
def procesar_deposito():
    if 'user_id' not in session:
        return redirect(url_for('login_moderno'))
    
    tipo_cuenta = request.form.get("cuenta")
    monto = float(request.form.get("monto"))
    fecha_actual = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    
    conexion = obtener_conexion()
    cursor = None
    try:
        cursor = conexion.cursor(dictionary=True)
        
        # Buscar la cuenta del usuario
        cursor.execute(
            "SELECT id, saldo FROM cuentas WHERE usuario_id = %s AND tipo = %s",
            (session['user_id'], tipo_cuenta)
        )
        cuenta = cursor.fetchone()
        
        if cuenta:
            # Actualizar saldo
            cursor = conexion.cursor()
            cursor.execute(
                "UPDATE cuentas SET saldo = saldo + %s WHERE id = %s",
                (monto, cuenta['id'])
            )
            
            # Registrar transacción
            cursor.execute(
                "INSERT INTO transacciones (cuenta_id, tipo, monto, descripcion) VALUES (%s, %s, %s, %s)",
                (cuenta['id'], 'deposito', monto, 'Depósito recibido')
            )
            
            conexion.commit()
            
            nuevo_saldo = float(cuenta['saldo']) + monto
            
            return render_template(
                "nuevo_modelo/confirmacion_deposito.html",
                cuenta=tipo_cuenta,
                monto=monto,
                fecha=fecha_actual,
                nuevo_saldo=nuevo_saldo,
                usuario=session.get('usuario')
            )
        else:
            flash("Cuenta no encontrada.", "danger")
            return redirect(url_for('depositar_moderno'))
            
    except mysql.connector.Error as e:
        flash(f"Error al depositar: {e}", "danger")
        return redirect(url_for('depositar_moderno'))
    finally:
        if cursor: cursor.close()
        if conexion: conexion.close()

# ✅ Retirar con BD
@app.route("/retirar_moderno")
def retirar_moderno():
    if 'user_id' not in session:
        return redirect(url_for('login_moderno'))
    
    cuentas = obtener_cuentas_usuario(session['user_id'])
    saldo_ahorros = 0
    saldo_corriente = 0
    numero_ahorros = "****0000"
    numero_corriente = "****0000"
    
    for cuenta in cuentas:
        if cuenta['tipo'] == 'ahorros':
            saldo_ahorros = float(cuenta['saldo'])
            numero_ahorros = "****" + cuenta['numero_cuenta'][-4:]
        elif cuenta['tipo'] == 'corriente':
            saldo_corriente = float(cuenta['saldo'])
            numero_corriente = "****" + cuenta['numero_cuenta'][-4:]
    
    # Preferencia de cuenta desde query (?cuenta=ahorros|corriente)
    cuenta_pref = request.args.get('cuenta')
    if cuenta_pref not in ('ahorros', 'corriente'):
        cuenta_pref = None

    datos = {
        'usuario': session.get('usuario'),
        'activo': 'panel',
        'saldo_ahorros': saldo_ahorros,
        'saldo_corriente': saldo_corriente,
        'numero_ahorros': numero_ahorros,
        'numero_corriente': numero_corriente,
        'cuenta_pref': cuenta_pref
    }
    
    return render_template("nuevo_modelo/retirar_moderno.html", **datos)

@app.route("/procesar_retiro", methods=["POST"])
def procesar_retiro():
    if 'user_id' not in session:
        return redirect(url_for('login_moderno'))
    
    tipo_cuenta = request.form.get("cuenta")
    monto = float(request.form.get("monto"))
    fecha_actual = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    
    conexion = obtener_conexion()
    cursor = None
    try:
        cursor = conexion.cursor(dictionary=True)
        
        # Buscar la cuenta del usuario
        cursor.execute(
            "SELECT id, saldo FROM cuentas WHERE usuario_id = %s AND tipo = %s",
            (session['user_id'], tipo_cuenta)
        )
        cuenta = cursor.fetchone()
        
        if cuenta and float(cuenta['saldo']) >= monto:
            # Actualizar saldo
            cursor = conexion.cursor()
            cursor.execute(
                "UPDATE cuentas SET saldo = saldo - %s WHERE id = %s",
                (monto, cuenta['id'])
            )
            
            # Registrar transacción
            cursor.execute(
                "INSERT INTO transacciones (cuenta_id, tipo, monto, descripcion) VALUES (%s, %s, %s, %s)",
                (cuenta['id'], 'retiro', monto, 'Retiro realizado')
            )
            
            conexion.commit()
            
            nuevo_saldo = float(cuenta['saldo']) - monto
            
            return render_template(
                "nuevo_modelo/confirmacion_retiro.html",
                cuenta=tipo_cuenta,
                monto=monto,
                fecha=fecha_actual,
                nuevo_saldo=nuevo_saldo,
                usuario=session.get('usuario')
            )
        else:
            flash("Saldo insuficiente.", "danger")
            return redirect(url_for('retirar_moderno'))
            
    except mysql.connector.Error as e:
        flash(f"Error al retirar: {e}", "danger")
        return redirect(url_for('retirar_moderno'))
    finally:
        if cursor: cursor.close()
        if conexion: conexion.close()

@app.route("/historial_moderno")
def historial_moderno():
    if 'user_id' not in session:
        return redirect(url_for('login_moderno'))
    cuenta_tipo = request.args.get('cuenta')
    if cuenta_tipo in ('ahorros', 'corriente'):
        # Filtrar por tipo de cuenta del usuario
        conexion = obtener_conexion()
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT t.*, c.nombre as nombre_cuenta, c.tipo as tipo_cuenta, c.numero_cuenta as numero_cuenta
            FROM transacciones t
            JOIN cuentas c ON t.cuenta_id = c.id
            WHERE c.usuario_id = %s AND c.tipo = %s
            ORDER BY t.fecha DESC
            LIMIT 50
            """,
            (session['user_id'], cuenta_tipo)
        )
        transacciones = cursor.fetchall()
        cursor.close(); conexion.close()
    else:
        transacciones = obtener_transacciones_usuario(session['user_id'], limite=20)
    return render_template(
        "nuevo_modelo/historial_moderno.html",
        usuario=session.get('usuario'),
        activo="historial",
        transacciones=transacciones
    )

@app.route("/transferencia_moderno")
def transferencia_moderno():
    if 'user_id' not in session:
        return redirect(url_for('login_moderno'))
    cuentas = obtener_cuentas_usuario(session['user_id'])
    saldo_ahorros = 0
    saldo_corriente = 0
    numero_ahorros = "****0000"
    numero_corriente = "****0000"

    for cuenta in cuentas:
        if cuenta['tipo'] == 'ahorros':
            saldo_ahorros = float(cuenta['saldo'])
            numero_ahorros = "****" + cuenta['numero_cuenta'][-4:]
        elif cuenta['tipo'] == 'corriente':
            saldo_corriente = float(cuenta['saldo'])
            numero_corriente = "****" + cuenta['numero_cuenta'][-4:]

    # Preferencia de origen desde query (?origen=ahorros|corriente)
    origen_pref = request.args.get('origen')
    if origen_pref not in ('ahorros', 'corriente'):
        origen_pref = None

    return render_template(
        "nuevo_modelo/transferencia_moderno.html",
        usuario=session.get('usuario'),
        activo="transferencia",
        saldo_ahorros=saldo_ahorros,
        saldo_corriente=saldo_corriente,
        numero_ahorros=numero_ahorros,
        numero_corriente=numero_corriente,
        origen_pref=origen_pref
    )

@app.route("/cambiar_contrasena")
def cambiar_contrasena():
    if 'user_id' not in session:
        return redirect(url_for('login_moderno'))
    return render_template(
        "nuevo_modelo/cambio_contraseña.html",
        usuario=session.get('usuario'),
        activo="panel"
    )

@app.route("/procesar_cambio_contrasena", methods=["POST"])
def procesar_cambio_contrasena():
    if 'user_id' not in session:
        return redirect(url_for('login_moderno'))

    contrasena_actual = request.form.get("contrasena_actual", "")
    contrasena_nueva = request.form.get("contrasena_nueva", "")
    contrasena_confirmar = request.form.get("contrasena_confirmar", "")

    # Validaciones básicas
    if not contrasena_actual or not contrasena_nueva or not contrasena_confirmar:
        return render_template(
            "nuevo_modelo/cambio_contraseña.html",
            mensaje="Completa todos los campos.",
            exito=False,
            usuario=session.get('usuario'),
            activo="panel"
        )

    if contrasena_nueva != contrasena_confirmar:
        return render_template(
            "nuevo_modelo/cambio_contraseña.html",
            mensaje="Las contraseñas no coinciden.",
            exito=False,
            usuario=session.get('usuario'),
            activo="panel"
        )

    if len(contrasena_nueva) < 8:
        return render_template(
            "nuevo_modelo/cambio_contraseña.html",
            mensaje="La contraseña nueva debe tener al menos 8 caracteres.",
            exito=False,
            usuario=session.get('usuario'),
            activo="panel"
        )

    conexion = obtener_conexion()
    cursor = None
    try:
        cursor = conexion.cursor(dictionary=True)
        # Obtener usuario actual
        cursor.execute("SELECT id, password FROM users WHERE id = %s", (session['user_id'],))
        usuario = cursor.fetchone()

        if not usuario or not check_password_hash(usuario['password'], contrasena_actual):
            return render_template(
                "nuevo_modelo/cambio_contraseña.html",
                mensaje="La contraseña actual es incorrecta.",
                exito=False,
                usuario=session.get('usuario'),
                activo="panel"
            )

        # Actualizar contraseña
        nueva_hash = generate_password_hash(contrasena_nueva)
        cursor = conexion.cursor()
        cursor.execute("UPDATE users SET password = %s WHERE id = %s", (nueva_hash, session['user_id']))
        conexion.commit()

        flash("Contraseña actualizada correctamente.", "success")
        # Cerrar sesión del usuario sin borrar los flashes
        session.pop("user_id", None)
        session.pop("usuario", None)
        session.pop("email", None)
        session.pop("logueado", None)
        return redirect(url_for('login_moderno'))

    except mysql.connector.Error as e:
        return render_template(
            "nuevo_modelo/cambio_contraseña.html",
            mensaje=f"Error al actualizar la contraseña: {e}",
            exito=False,
            usuario=session.get('usuario'),
            activo="panel"
        )
    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()

@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada.", "info")
    return redirect(url_for('inicio_moderno'))

if __name__ == "__main__":
    print("🚀 Servidor Flask iniciado con MySQL...")
    app.run(debug=True)