"""
app.py - Aplicación principal Flask
Sistema de Gestión de Trámites - Municipalidad Provincial de Yau
Incluye módulo de Gestión Documental
"""

from flask import (Flask, render_template, redirect, url_for, request,
                   flash, jsonify, abort, send_from_directory, send_file)
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from functools import wraps
from datetime import datetime
from werkzeug.utils import secure_filename
import os
import uuid

from models import db, Usuario, Rol, TipoTramite, Tramite, Documento, HistorialEstado, Notificacion
from database import init_db, crear_notificacion
from ml_model import predecir_prioridad, TIPOS_TRAMITE_CONFIG

# ─── CONFIGURACIÓN ────────────────────────────────────────────────────────────

UPLOAD_BASE = os.path.join(os.path.dirname(__file__), 'uploads', 'tramites')
EXTENSIONES_PERMITIDAS = {'pdf', 'docx', 'doc', 'jpg', 'jpeg', 'png'}
TAMANO_MAXIMO = 10 * 1024 * 1024   # 10 MB

app = Flask(__name__)
app.config['SECRET_KEY'] = 'municipalidad_yau_secret_2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['MAX_CONTENT_LENGTH'] = TAMANO_MAXIMO

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Por favor inicia sesión para acceder.'
login_manager.login_message_category = 'warning'


@login_manager.user_loader
def load_user(user_id):
    return Usuario.query.get(int(user_id))


# ─── DECORADORES DE ROL ────────────────────────────────────────────────────────

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.es_admin():
            abort(403)
        return f(*args, **kwargs)
    return decorated


def ciudadano_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.es_admin():
            abort(403)
        return f(*args, **kwargs)
    return decorated


# ─── HELPERS DE ARCHIVOS ───────────────────────────────────────────────────────

def extension_permitida(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in EXTENSIONES_PERMITIDAS


def get_upload_folder(tramite_id):
    """Devuelve (y crea si hace falta) la carpeta del trámite."""
    anio = datetime.now().year
    folder = os.path.join(UPLOAD_BASE, str(anio), f'tramite_{str(tramite_id).zfill(3)}')
    os.makedirs(folder, exist_ok=True)
    return folder


def guardar_archivo(file, tramite_id):
    """
    Guarda el archivo en disco con nombre único.
    Devuelve (nombre_seguro, ruta_relativa, extension, tamaño) o None si error.
    """
    if not file or file.filename == '':
        return None
    if not extension_permitida(file.filename):
        return None

    ext = file.filename.rsplit('.', 1)[1].lower()
    nombre_unico = f'{uuid.uuid4().hex}.{ext}'
    folder = get_upload_folder(tramite_id)
    ruta_abs = os.path.join(folder, nombre_unico)
    file.save(ruta_abs)
    tamano = os.path.getsize(ruta_abs)

    # Ruta relativa para guardar en DB (relativa a UPLOAD_BASE)
    anio = datetime.now().year
    ruta_rel = os.path.join(str(anio), f'tramite_{str(tramite_id).zfill(3)}', nombre_unico)
    return nombre_unico, ruta_rel, ext, tamano


# ─── AUTENTICACIÓN ────────────────────────────────────────────────────────────

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('admin_dashboard') if current_user.es_admin() else url_for('ciudadano_dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        usuario = Usuario.query.filter_by(email=email, activo=True).first()
        if usuario and usuario.check_password(password):
            login_user(usuario)
            flash(f'¡Bienvenido/a, {usuario.nombres}!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        flash('Correo o contraseña incorrectos.', 'danger')
    return render_template('auth/login.html')


@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        nombres   = request.form.get('nombres', '').strip()
        apellidos = request.form.get('apellidos', '').strip()
        dni       = request.form.get('dni', '').strip()
        email     = request.form.get('email', '').strip().lower()
        telefono  = request.form.get('telefono', '').strip()
        direccion = request.form.get('direccion', '').strip()
        password  = request.form.get('password', '')
        password2 = request.form.get('password2', '')

        errores = []
        if not all([nombres, apellidos, dni, email, password]):
            errores.append('Todos los campos obligatorios deben ser completados.')
        if len(dni) != 8 or not dni.isdigit():
            errores.append('El DNI debe tener 8 dígitos numéricos.')
        if password != password2:
            errores.append('Las contraseñas no coinciden.')
        if len(password) < 6:
            errores.append('La contraseña debe tener al menos 6 caracteres.')
        if Usuario.query.filter_by(email=email).first():
            errores.append('Ya existe una cuenta con ese correo electrónico.')
        if Usuario.query.filter_by(dni=dni).first():
            errores.append('Ya existe una cuenta con ese DNI.')

        if errores:
            for e in errores:
                flash(e, 'danger')
        else:
            rol_ciudadano = Rol.query.filter_by(nombre='Ciudadano').first()
            nuevo = Usuario(nombres=nombres, apellidos=apellidos, dni=dni,
                            email=email, telefono=telefono, direccion=direccion,
                            rol_id=rol_ciudadano.id)
            nuevo.set_password(password)
            db.session.add(nuevo)
            db.session.commit()
            flash('¡Cuenta creada exitosamente! Ya puedes iniciar sesión.', 'success')
            return redirect(url_for('login'))
    return render_template('auth/registro.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Has cerrado sesión correctamente.', 'info')
    return redirect(url_for('login'))


# ─── CIUDADANO ────────────────────────────────────────────────────────────────

@app.route('/ciudadano')
@login_required
@ciudadano_required
def ciudadano_dashboard():
    tramites = Tramite.query.filter_by(usuario_id=current_user.id).order_by(Tramite.fecha_creacion.desc()).all()
    notifs_no_leidas = Notificacion.query.filter_by(usuario_id=current_user.id, leida=False).count()
    stats = {
        'total': len(tramites),
        'pendientes': sum(1 for t in tramites if t.estado in ['Recibido', 'En revisión']),
        'aprobados':  sum(1 for t in tramites if t.estado == 'Aprobado'),
        'rechazados': sum(1 for t in tramites if t.estado == 'Rechazado'),
    }
    return render_template('user/dashboard.html', tramites=tramites[:5],
                           stats=stats, notifs_no_leidas=notifs_no_leidas)


@app.route('/ciudadano/tramites')
@login_required
@ciudadano_required
def ciudadano_tramites():
    tramites = Tramite.query.filter_by(usuario_id=current_user.id).order_by(Tramite.fecha_creacion.desc()).all()
    notifs_no_leidas = Notificacion.query.filter_by(usuario_id=current_user.id, leida=False).count()
    return render_template('user/tramites.html', tramites=tramites, notifs_no_leidas=notifs_no_leidas)


@app.route('/ciudadano/nuevo-tramite', methods=['GET', 'POST'])
@login_required
@ciudadano_required
def nuevo_tramite():
    tipos = TipoTramite.query.filter_by(activo=True).all()
    notifs_no_leidas = Notificacion.query.filter_by(usuario_id=current_user.id, leida=False).count()

    if request.method == 'POST':
        tipo_id       = request.form.get('tipo_tramite_id')
        descripcion   = request.form.get('descripcion', '').strip()
        nivel_urgencia = int(request.form.get('nivel_urgencia', 1))
        archivos      = request.files.getlist('documentos[]')

        if not tipo_id or not descripcion:
            flash('Completa todos los campos obligatorios.', 'danger')
            return render_template('user/nuevo_tramite.html', tipos=tipos,
                                   notifs_no_leidas=notifs_no_leidas)

        tipo = TipoTramite.query.get(tipo_id)
        if not tipo:
            flash('Tipo de trámite inválido.', 'danger')
            return redirect(url_for('nuevo_tramite'))

        # Validar que al menos un archivo fue adjuntado
        archivos_validos = [f for f in archivos if f and f.filename]
        if not archivos_validos:
            flash('Debes adjuntar al menos un documento.', 'danger')
            return render_template('user/nuevo_tramite.html', tipos=tipos,
                                   notifs_no_leidas=notifs_no_leidas)

        # Validar extensiones antes de continuar
        for f in archivos_validos:
            if not extension_permitida(f.filename):
                flash(f'El archivo "{f.filename}" no es válido. Formatos: PDF, DOCX, JPG, JPEG, PNG.', 'danger')
                return render_template('user/nuevo_tramite.html', tipos=tipos,
                                       notifs_no_leidas=notifs_no_leidas)

        config = TIPOS_TRAMITE_CONFIG.get(tipo.nombre, {})
        resultado_ml = predecir_prioridad(
            tipo_tramite=tipo.nombre,
            tiempo_estimado=config.get('tiempo_estimado', tipo.tiempo_estimado_dias),
            cantidad_documentos=len(archivos_validos),
            historial_retrasos=config.get('historial_retrasos', tipo.historial_retrasos),
            nivel_urgencia=nivel_urgencia,
            cantidad_observaciones=0,
            area=tipo.area_responsable
        )

        total  = Tramite.query.count() + 1
        codigo = f'MYU-{datetime.now().year}-{str(total).zfill(4)}'

        tramite = Tramite(
            codigo=codigo,
            usuario_id=current_user.id,
            tipo_tramite_id=tipo.id,
            descripcion=descripcion,
            estado='Recibido',
            prioridad=resultado_ml['prioridad'],
            nivel_urgencia=nivel_urgencia,
            confianza_ml=resultado_ml['confianza']
        )
        db.session.add(tramite)
        db.session.flush()   # genera tramite.id

        # Guardar documentos en disco y en BD
        docs_guardados = 0
        for archivo in archivos_validos:
            resultado = guardar_archivo(archivo, tramite.id)
            if resultado:
                nombre_unico, ruta_rel, ext, tamano = resultado
                doc = Documento(
                    tramite_id=tramite.id,
                    usuario_id=current_user.id,
                    nombre_original=secure_filename(archivo.filename),
                    nombre_archivo=nombre_unico,
                    ruta_archivo=ruta_rel,
                    tipo_archivo=ext,
                    tamano_archivo=tamano,
                    estado_documento='Pendiente'
                )
                db.session.add(doc)
                docs_guardados += 1

        hist = HistorialEstado(
            tramite_id=tramite.id, estado_anterior=None, estado_nuevo='Recibido',
            observacion='Trámite registrado por el ciudadano.', usuario_id=current_user.id
        )
        db.session.add(hist)

        crear_notificacion(
            usuario_id=current_user.id,
            titulo='Trámite registrado exitosamente',
            mensaje=(f'Tu solicitud {codigo} fue recibida con {docs_guardados} documento(s). '
                     f'Prioridad ML: {resultado_ml["prioridad"]} ({resultado_ml["confianza"]}% confianza).'),
            tipo='success',
            tramite_id=tramite.id
        )

        flash(f'✅ Trámite {codigo} registrado con {docs_guardados} documento(s). '
              f'Prioridad ML: {resultado_ml["prioridad"]}.', 'success')
        return redirect(url_for('ciudadano_tramites'))

    return render_template('user/nuevo_tramite.html', tipos=tipos, notifs_no_leidas=notifs_no_leidas,
                           ext_permitidas=', '.join(e.upper() for e in EXTENSIONES_PERMITIDAS),
                           tamano_max_mb=TAMANO_MAXIMO // (1024 * 1024))


@app.route('/ciudadano/tramite/<int:tramite_id>')
@login_required
@ciudadano_required
def ciudadano_detalle_tramite(tramite_id):
    tramite = Tramite.query.filter_by(id=tramite_id, usuario_id=current_user.id).first_or_404()
    historial = HistorialEstado.query.filter_by(tramite_id=tramite_id).order_by(HistorialEstado.fecha.asc()).all()
    notifs_no_leidas = Notificacion.query.filter_by(usuario_id=current_user.id, leida=False).count()
    return render_template('user/detalle_tramite.html', tramite=tramite,
                           historial=historial, notifs_no_leidas=notifs_no_leidas)


# ─── CIUDADANO: GESTIÓN DOCUMENTAL ────────────────────────────────────────────

@app.route('/ciudadano/tramite/<int:tramite_id>/subir-documento', methods=['POST'])
@login_required
@ciudadano_required
def ciudadano_subir_documento(tramite_id):
    """El ciudadano adjunta documentos extra mientras el trámite esté en Recibido."""
    tramite = Tramite.query.filter_by(id=tramite_id, usuario_id=current_user.id).first_or_404()

    if tramite.estado != 'Recibido':
        flash('Solo puedes agregar documentos mientras el trámite esté en estado "Recibido".', 'warning')
        return redirect(url_for('ciudadano_detalle_tramite', tramite_id=tramite_id))

    archivos = request.files.getlist('documentos[]')
    archivos_validos = [f for f in archivos if f and f.filename]

    if not archivos_validos:
        flash('Selecciona al menos un archivo.', 'warning')
        return redirect(url_for('ciudadano_detalle_tramite', tramite_id=tramite_id))

    guardados = 0
    errores = []
    for archivo in archivos_validos:
        if not extension_permitida(archivo.filename):
            errores.append(f'"{archivo.filename}" no permitido.')
            continue
        resultado = guardar_archivo(archivo, tramite.id)
        if resultado:
            nombre_unico, ruta_rel, ext, tamano = resultado
            doc = Documento(
                tramite_id=tramite.id,
                usuario_id=current_user.id,
                nombre_original=secure_filename(archivo.filename),
                nombre_archivo=nombre_unico,
                ruta_archivo=ruta_rel,
                tipo_archivo=ext,
                tamano_archivo=tamano,
                estado_documento='Pendiente'
            )
            db.session.add(doc)
            guardados += 1
        else:
            errores.append(f'Error al guardar "{archivo.filename}".')

    db.session.commit()

    if guardados:
        flash(f'✅ {guardados} documento(s) agregado(s) correctamente.', 'success')
    for e in errores:
        flash(e, 'danger')

    return redirect(url_for('ciudadano_detalle_tramite', tramite_id=tramite_id))


@app.route('/ciudadano/documento/<int:doc_id>/reemplazar', methods=['POST'])
@login_required
@ciudadano_required
def ciudadano_reemplazar_documento(doc_id):
    """Reemplaza un documento propio si el trámite está en Recibido."""
    doc = Documento.query.get_or_404(doc_id)
    tramite = Tramite.query.filter_by(id=doc.tramite_id, usuario_id=current_user.id).first_or_404()

    if tramite.estado != 'Recibido':
        flash('Solo puedes reemplazar documentos mientras el trámite esté en "Recibido".', 'warning')
        return redirect(url_for('ciudadano_detalle_tramite', tramite_id=tramite.id))

    archivo = request.files.get('nuevo_documento')
    if not archivo or archivo.filename == '':
        flash('Selecciona un archivo para reemplazar.', 'warning')
        return redirect(url_for('ciudadano_detalle_tramite', tramite_id=tramite.id))

    if not extension_permitida(archivo.filename):
        flash('Formato de archivo no permitido.', 'danger')
        return redirect(url_for('ciudadano_detalle_tramite', tramite_id=tramite.id))

    # Eliminar archivo anterior
    ruta_antigua = os.path.join(UPLOAD_BASE, doc.ruta_archivo)
    if os.path.exists(ruta_antigua):
        os.remove(ruta_antigua)

    resultado = guardar_archivo(archivo, tramite.id)
    if resultado:
        nombre_unico, ruta_rel, ext, tamano = resultado
        doc.nombre_original = secure_filename(archivo.filename)
        doc.nombre_archivo  = nombre_unico
        doc.ruta_archivo    = ruta_rel
        doc.tipo_archivo    = ext
        doc.tamano_archivo  = tamano
        doc.estado_documento = 'Pendiente'
        doc.observacion     = None
        doc.fecha_subida    = datetime.utcnow()
        db.session.commit()
        flash('✅ Documento reemplazado correctamente.', 'success')
    else:
        flash('Error al guardar el nuevo archivo.', 'danger')

    return redirect(url_for('ciudadano_detalle_tramite', tramite_id=tramite.id))


@app.route('/ciudadano/documento/<int:doc_id>/descargar')
@login_required
@ciudadano_required
def ciudadano_descargar_documento(doc_id):
    """Descarga segura — solo el propietario del trámite."""
    doc = Documento.query.get_or_404(doc_id)
    tramite = Tramite.query.filter_by(id=doc.tramite_id, usuario_id=current_user.id).first_or_404()

    if doc.simulado:
        flash('Este documento fue generado como dato de prueba y no tiene archivo real.', 'info')
        return redirect(url_for('ciudadano_detalle_tramite', tramite_id=tramite.id))

    ruta_abs = os.path.join(UPLOAD_BASE, doc.ruta_archivo)
    if not os.path.exists(ruta_abs):
        flash('El archivo no se encontró en el servidor.', 'danger')
        return redirect(url_for('ciudadano_detalle_tramite', tramite_id=tramite.id))

    return send_file(ruta_abs, as_attachment=True, download_name=doc.nombre_original)


@app.route('/ciudadano/mis-documentos')
@login_required
@ciudadano_required
def ciudadano_mis_documentos():
    """Vista global de todos los documentos del ciudadano, agrupados por trámite."""
    notifs_no_leidas = Notificacion.query.filter_by(usuario_id=current_user.id, leida=False).count()
    tramites = (Tramite.query
                .filter_by(usuario_id=current_user.id)
                .order_by(Tramite.fecha_creacion.desc()).all())
    return render_template('user/mis_documentos.html', tramites=tramites,
                           notifs_no_leidas=notifs_no_leidas)


@app.route('/ciudadano/notificaciones')
@login_required
@ciudadano_required
def ciudadano_notificaciones():
    Notificacion.query.filter_by(usuario_id=current_user.id, leida=False).update({'leida': True})
    db.session.commit()
    notifs = Notificacion.query.filter_by(usuario_id=current_user.id).order_by(Notificacion.fecha.desc()).all()
    return render_template('user/notificaciones.html', notificaciones=notifs, notifs_no_leidas=0)


# ─── ADMINISTRADOR: TRÁMITES ──────────────────────────────────────────────────

@app.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    total         = Tramite.query.count()
    pendientes    = Tramite.query.filter(Tramite.estado.in_(['Recibido', 'En revisión'])).count()
    aprobados     = Tramite.query.filter_by(estado='Aprobado').count()
    rechazados    = Tramite.query.filter_by(estado='Rechazado').count()
    alta_prioridad = Tramite.query.filter_by(prioridad='Alta').count()
    observados    = Tramite.query.filter_by(estado='Observado').count()
    docs_pendientes = Documento.query.filter_by(estado_documento='Pendiente').count()

    tramites_recientes = Tramite.query.order_by(Tramite.fecha_creacion.desc()).limit(8).all()
    alertas = Tramite.query.filter_by(prioridad='Alta', estado='Recibido').all()

    stats = dict(total=total, pendientes=pendientes, aprobados=aprobados,
                 rechazados=rechazados, alta_prioridad=alta_prioridad,
                 observados=observados, docs_pendientes=docs_pendientes)
    return render_template('admin/dashboard.html', stats=stats,
                           tramites_recientes=tramites_recientes, alertas=alertas)


@app.route('/admin/tramites')
@login_required
@admin_required
def admin_tramites():
    estado     = request.args.get('estado', '')
    prioridad  = request.args.get('prioridad', '')
    tipo_id    = request.args.get('tipo', '')
    fecha_desde = request.args.get('fecha_desde', '')

    q = Tramite.query
    if estado:    q = q.filter_by(estado=estado)
    if prioridad: q = q.filter_by(prioridad=prioridad)
    if tipo_id:   q = q.filter_by(tipo_tramite_id=int(tipo_id))
    if fecha_desde:
        try:
            fd = datetime.strptime(fecha_desde, '%Y-%m-%d')
            q = q.filter(Tramite.fecha_creacion >= fd)
        except Exception:
            pass

    tramites = q.order_by(Tramite.fecha_creacion.desc()).all()
    tipos = TipoTramite.query.all()
    return render_template('admin/tramites.html', tramites=tramites, tipos=tipos,
                           filtros=dict(estado=estado, prioridad=prioridad,
                                        tipo=tipo_id, fecha_desde=fecha_desde))


@app.route('/admin/tramite/<int:tramite_id>')
@login_required
@admin_required
def admin_detalle_tramite(tramite_id):
    tramite  = Tramite.query.get_or_404(tramite_id)
    historial = HistorialEstado.query.filter_by(tramite_id=tramite_id).order_by(HistorialEstado.fecha.asc()).all()
    return render_template('admin/detalle_tramite.html', tramite=tramite, historial=historial)


@app.route('/admin/tramite/<int:tramite_id>/actualizar', methods=['POST'])
@login_required
@admin_required
def admin_actualizar_tramite(tramite_id):
    tramite = Tramite.query.get_or_404(tramite_id)
    nuevo_estado = request.form.get('estado')
    observacion  = request.form.get('observacion', '').strip()
    estados_validos = ['Recibido', 'En revisión', 'Observado', 'Aprobado', 'Rechazado']

    if nuevo_estado not in estados_validos:
        flash('Estado no válido.', 'danger')
        return redirect(url_for('admin_detalle_tramite', tramite_id=tramite_id))

    estado_anterior = tramite.estado
    tramite.estado  = nuevo_estado
    tramite.observacion_admin = observacion
    tramite.fecha_actualizacion = datetime.utcnow()

    if nuevo_estado in ['Aprobado', 'Rechazado']:
        tramite.fecha_resolucion = datetime.utcnow()

    db.session.add(HistorialEstado(
        tramite_id=tramite.id, estado_anterior=estado_anterior,
        estado_nuevo=nuevo_estado,
        observacion=observacion or f'Estado cambiado a {nuevo_estado}',
        usuario_id=current_user.id
    ))

    mensajes_notif = {
        'En revisión': ('Trámite en revisión',
                        f'Tu solicitud {tramite.codigo} está siendo revisada.', 'info'),
        'Observado':   ('⚠️ Trámite con observaciones',
                        f'Tu solicitud {tramite.codigo} requiere atención. Obs: {observacion}', 'warning'),
        'Aprobado':    ('✅ ¡Trámite aprobado!',
                        f'Tu solicitud {tramite.codigo} ha sido aprobada.', 'success'),
        'Rechazado':   ('❌ Trámite rechazado',
                        f'Tu solicitud {tramite.codigo} fue rechazada. Motivo: {observacion}', 'danger'),
    }
    if nuevo_estado in mensajes_notif:
        titulo, mensaje, tipo = mensajes_notif[nuevo_estado]
        crear_notificacion(tramite.usuario_id, titulo, mensaje, tipo, tramite.id)
    else:
        db.session.commit()

    flash(f'Trámite {tramite.codigo} actualizado a "{nuevo_estado}".', 'success')
    return redirect(url_for('admin_detalle_tramite', tramite_id=tramite_id))


@app.route('/admin/usuarios')
@login_required
@admin_required
def admin_usuarios():
    rol_ciudadano = Rol.query.filter_by(nombre='Ciudadano').first()
    usuarios = Usuario.query.filter_by(rol_id=rol_ciudadano.id).order_by(Usuario.fecha_registro.desc()).all()
    return render_template('admin/usuarios.html', usuarios=usuarios)


@app.route('/admin/usuario/<int:usuario_id>/toggle', methods=['POST'])
@login_required
@admin_required
def admin_toggle_usuario(usuario_id):
    usuario = Usuario.query.get_or_404(usuario_id)
    usuario.activo = not usuario.activo
    db.session.commit()
    flash(f'Usuario {usuario.nombre_completo} {"activado" if usuario.activo else "desactivado"}.', 'success')
    return redirect(url_for('admin_usuarios'))


@app.route('/admin/reportes')
@login_required
@admin_required
def admin_reportes():
    from sqlalchemy import func
    por_tipo      = db.session.query(TipoTramite.nombre, func.count(Tramite.id)).join(Tramite).group_by(TipoTramite.nombre).all()
    por_estado    = db.session.query(Tramite.estado, func.count(Tramite.id)).group_by(Tramite.estado).all()
    por_prioridad = db.session.query(Tramite.prioridad, func.count(Tramite.id)).group_by(Tramite.prioridad).all()
    return render_template('admin/reportes.html', por_tipo=por_tipo,
                           por_estado=por_estado, por_prioridad=por_prioridad)


# ─── ADMINISTRADOR: GESTIÓN DOCUMENTAL ────────────────────────────────────────

@app.route('/admin/documentos')
@login_required
@admin_required
def admin_documentos():
    """Panel general de revisión documental con filtros."""
    estado_doc = request.args.get('estado', '')
    tramite_cod = request.args.get('tramite', '').strip()

    q = Documento.query
    if estado_doc:
        q = q.filter_by(estado_documento=estado_doc)
    if tramite_cod:
        tramite_match = Tramite.query.filter(Tramite.codigo.ilike(f'%{tramite_cod}%')).all()
        ids = [t.id for t in tramite_match]
        if ids:
            q = q.filter(Documento.tramite_id.in_(ids))
        else:
            q = q.filter(Documento.id == -1)   # ningún resultado

    documentos = q.order_by(Documento.fecha_subida.desc()).all()
    stats_docs = {
        'pendientes': Documento.query.filter_by(estado_documento='Pendiente').count(),
        'aprobados':  Documento.query.filter_by(estado_documento='Aprobado').count(),
        'observados': Documento.query.filter_by(estado_documento='Observado').count(),
        'rechazados': Documento.query.filter_by(estado_documento='Rechazado').count(),
    }
    return render_template('admin/documentos.html', documentos=documentos,
                           stats_docs=stats_docs,
                           filtros=dict(estado=estado_doc, tramite=tramite_cod))


@app.route('/admin/documento/<int:doc_id>/revisar', methods=['POST'])
@login_required
@admin_required
def admin_revisar_documento(doc_id):
    """Aprueba, observa o rechaza un documento específico."""
    doc   = Documento.query.get_or_404(doc_id)
    accion = request.form.get('accion')  # Aprobado | Observado | Rechazado
    observacion = request.form.get('observacion', '').strip()
    estados_validos = ['Aprobado', 'Observado', 'Rechazado', 'Pendiente']

    if accion not in estados_validos:
        flash('Acción no válida.', 'danger')
    else:
        doc.estado_documento = accion
        doc.observacion      = observacion if observacion else None
        doc.fecha_revision   = datetime.utcnow()
        db.session.commit()

        # Notificar al ciudadano si hay cambio relevante
        if accion in ('Observado', 'Rechazado'):
            motivo = observacion or f'Documento {doc.nombre_original} {accion.lower()}.'
            crear_notificacion(
                usuario_id=doc.tramite.usuario_id,
                titulo=f'📎 Documento {accion}',
                mensaje=f'Tu documento "{doc.nombre_original}" del trámite {doc.tramite.codigo} fue marcado como {accion}. {motivo}',
                tipo='warning' if accion == 'Observado' else 'danger',
                tramite_id=doc.tramite_id
            )
        elif accion == 'Aprobado':
            crear_notificacion(
                usuario_id=doc.tramite.usuario_id,
                titulo='✅ Documento aprobado',
                mensaje=f'Tu documento "{doc.nombre_original}" del trámite {doc.tramite.codigo} fue aprobado.',
                tipo='success',
                tramite_id=doc.tramite_id
            )
        flash(f'Documento "{doc.nombre_original}" marcado como {accion}.', 'success')

    # Volver al detalle del trámite o al panel de documentos
    origen = request.form.get('origen', 'tramite')
    if origen == 'panel':
        return redirect(url_for('admin_documentos'))
    return redirect(url_for('admin_detalle_tramite', tramite_id=doc.tramite_id))


@app.route('/admin/documento/<int:doc_id>/descargar')
@login_required
@admin_required
def admin_descargar_documento(doc_id):
    doc = Documento.query.get_or_404(doc_id)

    if doc.simulado:
        flash('Este documento es un dato de prueba y no tiene archivo físico.', 'info')
        return redirect(url_for('admin_detalle_tramite', tramite_id=doc.tramite_id))

    ruta_abs = os.path.join(UPLOAD_BASE, doc.ruta_archivo)
    if not os.path.exists(ruta_abs):
        flash('El archivo no se encontró en el servidor.', 'danger')
        return redirect(url_for('admin_detalle_tramite', tramite_id=doc.tramite_id))

    return send_file(ruta_abs, as_attachment=True, download_name=doc.nombre_original)


@app.route('/admin/documento/<int:doc_id>/preview')
@login_required
@admin_required
def admin_preview_documento(doc_id):
    """Sirve el archivo para vista previa inline (PDF e imágenes)."""
    doc = Documento.query.get_or_404(doc_id)

    if doc.simulado:
        return jsonify({'error': 'Documento simulado, sin archivo físico.'}), 404

    ruta_abs = os.path.join(UPLOAD_BASE, doc.ruta_archivo)
    if not os.path.exists(ruta_abs):
        return jsonify({'error': 'Archivo no encontrado.'}), 404

    mime_map = {
        'pdf': 'application/pdf',
        'jpg': 'image/jpeg', 'jpeg': 'image/jpeg',
        'png': 'image/png',
        'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'doc': 'application/msword',
    }
    mimetype = mime_map.get(doc.tipo_archivo.lower(), 'application/octet-stream')
    return send_file(ruta_abs, mimetype=mimetype, as_attachment=False)


# ─── API ──────────────────────────────────────────────────────────────────────

@app.route('/api/tipo-tramite/<int:tipo_id>')
@login_required
def api_tipo_tramite(tipo_id):
    tipo = TipoTramite.query.get_or_404(tipo_id)
    return jsonify({
        'id': tipo.id, 'nombre': tipo.nombre, 'descripcion': tipo.descripcion,
        'area_responsable': tipo.area_responsable,
        'tiempo_estimado_dias': tipo.tiempo_estimado_dias,
        'documentos_requeridos': tipo.documentos_requeridos,
    })


@app.route('/api/notificaciones/count')
@login_required
def api_notif_count():
    count = Notificacion.query.filter_by(usuario_id=current_user.id, leida=False).count()
    return jsonify({'count': count})


# ─── ERRORES ──────────────────────────────────────────────────────────────────

@app.errorhandler(403)
def forbidden(e):
    return render_template('auth/403.html'), 403

@app.errorhandler(404)
def not_found(e):
    return render_template('auth/404.html'), 404

@app.errorhandler(413)
def file_too_large(e):
    flash(f'El archivo supera el tamaño máximo permitido ({TAMANO_MAXIMO // (1024*1024)} MB).', 'danger')
    return redirect(request.referrer or url_for('index'))


# ─── FILTROS JINJA ─────────────────────────────────────────────────────────────

@app.template_filter('fecha_format')
def fecha_format(dt):
    return dt.strftime('%d/%m/%Y %H:%M') if dt else '-'

@app.template_filter('fecha_corta')
def fecha_corta(dt):
    return dt.strftime('%d/%m/%Y') if dt else '-'

@app.template_filter('bytes_legibles')
def bytes_legibles(n):
    if not n: return '0 B'
    if n < 1024: return f'{n} B'
    if n < 1024**2: return f'{n//1024} KB'
    return f'{n//(1024**2):.1f} MB'


if __name__ == '__main__':
    os.makedirs('instance', exist_ok=True)
    os.makedirs(UPLOAD_BASE, exist_ok=True)
    from ml_model import train_model
    print("🤖 Entrenando modelo ML...")
    train_model()
    init_db(app)
    print("🚀 Iniciando servidor en http://127.0.0.1:5000")
    app.run(debug=True, port=5000)
