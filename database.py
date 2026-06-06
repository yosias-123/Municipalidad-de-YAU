"""
database.py - Inicialización y datos de prueba
Municipalidad Provincial de Yau
"""

from models import db, Rol, Usuario, TipoTramite, Tramite, Documento, HistorialEstado, Notificacion
from datetime import datetime, timedelta
import random


def init_db(app):
    """Inicializa la base de datos y crea datos de prueba."""
    with app.app_context():
        db.create_all()
        if Rol.query.count() == 0:
            _crear_roles()
            _crear_usuarios()
            _crear_tipos_tramite()
            _crear_tramites_ejemplo()
            db.session.commit()
            print("✅ Base de datos inicializada con datos de prueba.")


# ─── ROLES ────────────────────────────────────────────

def _crear_roles():
    db.session.add_all([
        Rol(nombre='Administrador', descripcion='Personal municipal con acceso total'),
        Rol(nombre='Ciudadano',     descripcion='Usuario común que realiza trámites'),
    ])
    db.session.flush()


# ─── USUARIOS ─────────────────────────────────────────

def _crear_usuarios():
    rol_admin     = Rol.query.filter_by(nombre='Administrador').first()
    rol_ciudadano = Rol.query.filter_by(nombre='Ciudadano').first()

    admin = Usuario(
        nombres='Carlos Alberto', apellidos='Mendoza Quispe',
        dni='12345678', email='admin@muyau.gob.pe',
        telefono='956123456', direccion='Jr. Lima 123, Yau',
        rol_id=rol_admin.id, activo=True
    )
    admin.set_password('admin123')
    db.session.add(admin)

    ciudadanos_data = [
        dict(nombres='María Elena',  apellidos='Torres Vega',
             dni='45678901', email='maria.torres@gmail.com',
             telefono='987654321', direccion='Av. Principal 456, Yau'),
        dict(nombres='Juan Carlos',  apellidos='Ramos Flores',
             dni='56789012', email='juan.ramos@gmail.com',
             telefono='976543210', direccion='Calle Los Pinos 789, Yau'),
        dict(nombres='Ana Lucía',    apellidos='Pérez Huanca',
             dni='67890123', email='ana.perez@gmail.com',
             telefono='965432109', direccion='Jr. Ayacucho 321, Yau'),
    ]
    for data in ciudadanos_data:
        u = Usuario(rol_id=rol_ciudadano.id, activo=True, **data)
        u.set_password('ciudadano123')
        db.session.add(u)

    db.session.flush()


# ─── TIPOS DE TRÁMITE ──────────────────────────────────

def _crear_tipos_tramite():
    tipos = [
        TipoTramite(nombre='Licencia de Construcción',
                    descripcion='Autorización para iniciar obras de construcción civil',
                    area_responsable='Obras', tiempo_estimado_dias=30,
                    documentos_requeridos=8, historial_retrasos=2),
        TipoTramite(nombre='Certificado de Residencia',
                    descripcion='Constancia de domicilio del ciudadano',
                    area_responsable='Registro Civil', tiempo_estimado_dias=3,
                    documentos_requeridos=2, historial_retrasos=0),
        TipoTramite(nombre='Permiso de Funcionamiento',
                    descripcion='Autorización para operar un establecimiento comercial',
                    area_responsable='Comercio', tiempo_estimado_dias=15,
                    documentos_requeridos=6, historial_retrasos=1),
        TipoTramite(nombre='Regularización de Propiedad',
                    descripcion='Regularización de título de propiedad inmueble',
                    area_responsable='Catastro', tiempo_estimado_dias=60,
                    documentos_requeridos=12, historial_retrasos=4),
        TipoTramite(nombre='Certificado de Matrimonio',
                    descripcion='Copia certificada del acta de matrimonio',
                    area_responsable='Registro Civil', tiempo_estimado_dias=5,
                    documentos_requeridos=3, historial_retrasos=0),
        TipoTramite(nombre='Licencia de Demolición',
                    descripcion='Autorización para demoler edificaciones',
                    area_responsable='Obras', tiempo_estimado_dias=25,
                    documentos_requeridos=8, historial_retrasos=1),
        TipoTramite(nombre='Permiso de Espectáculo',
                    descripcion='Autorización para realización de eventos públicos',
                    area_responsable='Comercio', tiempo_estimado_dias=10,
                    documentos_requeridos=4, historial_retrasos=0),
        TipoTramite(nombre='Certificado de No Adeudo',
                    descripcion='Constancia de no tener deudas con la municipalidad',
                    area_responsable='Rentas', tiempo_estimado_dias=7,
                    documentos_requeridos=3, historial_retrasos=1),
    ]
    db.session.add_all(tipos)
    db.session.flush()


# ─── TRÁMITES DE EJEMPLO ───────────────────────────────

def _crear_tramites_ejemplo():
    from ml_model import predecir_prioridad, TIPOS_TRAMITE_CONFIG

    ciudadanos = Usuario.query.filter(Usuario.email != 'admin@muyau.gob.pe').all()
    tipos      = TipoTramite.query.all()
    admin      = Usuario.query.filter_by(email='admin@muyau.gob.pe').first()

    def tipo_por_nombre(frag):
        return next(t for t in tipos if frag in t.nombre)

    tramites_data = [
        dict(usuario=ciudadanos[0], tipo=tipo_por_nombre('Construcción'),
             descripcion='Solicito licencia para construcción de vivienda de dos pisos en Jr. Los Álamos 234',
             nivel_urgencia=4, estado='Aprobado',    dias_atras=15),
        dict(usuario=ciudadanos[0], tipo=tipo_por_nombre('Residencia'),
             descripcion='Requiero certificado de residencia para trámite bancario',
             nivel_urgencia=2, estado='Recibido',    dias_atras=2),
        dict(usuario=ciudadanos[1], tipo=tipo_por_nombre('Funcionamiento'),
             descripcion='Solicito permiso para apertura de bodega en Av. Central 567',
             nivel_urgencia=3, estado='En revisión', dias_atras=8),
        dict(usuario=ciudadanos[1], tipo=tipo_por_nombre('Propiedad'),
             descripcion='Regularización de propiedad heredada sin documentos previos registrados',
             nivel_urgencia=5, estado='Observado',   dias_atras=20),
        dict(usuario=ciudadanos[1], tipo=tipo_por_nombre('Matrimonio'),
             descripcion='Necesito copia certificada de acta de matrimonio para trámite notarial',
             nivel_urgencia=1, estado='Aprobado',    dias_atras=5),
        dict(usuario=ciudadanos[2], tipo=tipo_por_nombre('Demolición'),
             descripcion='Solicito licencia para demoler estructura antigua en Jr. Huallaga 890',
             nivel_urgencia=3, estado='En revisión', dias_atras=10),
        dict(usuario=ciudadanos[2], tipo=tipo_por_nombre('Espectáculo'),
             descripcion='Permiso para festival musical en Plaza de Armas, fecha: próximo sábado',
             nivel_urgencia=4, estado='Recibido',    dias_atras=1),
        dict(usuario=ciudadanos[0], tipo=tipo_por_nombre('Adeudo'),
             descripcion='Necesito constancia de no adeudo para gestión de préstamo hipotecario',
             nivel_urgencia=2, estado='Rechazado',   dias_atras=12),
        dict(usuario=ciudadanos[2], tipo=tipo_por_nombre('Construcción'),
             descripcion='Licencia para ampliación de local comercial en Av. Progreso 112',
             nivel_urgencia=4, estado='En revisión', dias_atras=7),
        dict(usuario=ciudadanos[1], tipo=tipo_por_nombre('Funcionamiento'),
             descripcion='Renovación de permiso de funcionamiento para restaurante El Sabor Yauino',
             nivel_urgencia=3, estado='Recibido',    dias_atras=3),
    ]

    # Nombres de documentos simulados por tipo de archivo
    doc_pool = [
        ('DNI.pdf',                    'pdf'),
        ('Solicitud_Firmada.pdf',      'pdf'),
        ('Planos_Arquitectonicos.pdf', 'pdf'),
        ('Memoria_Descriptiva.pdf',    'pdf'),
        ('Titulo_de_Propiedad.pdf',    'pdf'),
        ('Recibo_de_Pago.pdf',        'pdf'),
        ('Carta_de_Autorizacion.docx', 'docx'),
        ('Presupuesto_Obra.docx',      'docx'),
        ('Foto_Fachada.jpg',           'jpg'),
        ('Foto_Interior.jpg',          'jpg'),
        ('Plano_Ubicacion.png',        'png'),
        ('RUC.pdf',                    'pdf'),
    ]

    estados_doc_pool = ['Pendiente', 'Aprobado', 'Observado', 'Rechazado']

    for i, data in enumerate(tramites_data, start=1):
        tipo   = data['tipo']
        config = TIPOS_TRAMITE_CONFIG.get(tipo.nombre, {})

        resultado_ml = predecir_prioridad(
            tipo_tramite=tipo.nombre,
            tiempo_estimado=config.get('tiempo_estimado', tipo.tiempo_estimado_dias),
            cantidad_documentos=config.get('cantidad_documentos', tipo.documentos_requeridos),
            historial_retrasos=config.get('historial_retrasos', tipo.historial_retrasos),
            nivel_urgencia=data['nivel_urgencia'],
            cantidad_observaciones=random.randint(0, 3),
            area=tipo.area_responsable
        )

        fecha_creacion = datetime.utcnow() - timedelta(days=data['dias_atras'])
        fecha_act      = fecha_creacion + timedelta(hours=random.randint(1, 48))

        tramite = Tramite(
            codigo=f'MYU-2024-{str(i).zfill(4)}',
            usuario_id=data['usuario'].id,
            tipo_tramite_id=tipo.id,
            descripcion=data['descripcion'],
            estado=data['estado'],
            prioridad=resultado_ml['prioridad'],
            nivel_urgencia=data['nivel_urgencia'],
            confianza_ml=resultado_ml['confianza'],
            fecha_creacion=fecha_creacion,
            fecha_actualizacion=fecha_act
        )
        if data['estado'] in ['Aprobado', 'Rechazado']:
            tramite.fecha_resolucion = fecha_creacion + timedelta(days=random.randint(1, data['dias_atras']))

        db.session.add(tramite)
        db.session.flush()

        # ── Documentos simulados (nuevos campos) ──────────────
        docs_count = min(tipo.documentos_requeridos, random.randint(2, max(2, tipo.documentos_requeridos)))
        random.shuffle(doc_pool)
        for j in range(min(docs_count, len(doc_pool))):
            nombre_orig, tipo_arch = doc_pool[j]
            # Estado coherente con el estado del trámite
            if data['estado'] == 'Recibido':
                estado_doc = 'Pendiente'
            elif data['estado'] == 'Observado':
                estado_doc = random.choice(['Observado', 'Pendiente'])
            elif data['estado'] == 'Aprobado':
                estado_doc = 'Aprobado'
            elif data['estado'] == 'Rechazado':
                estado_doc = random.choice(['Rechazado', 'Aprobado'])
            else:
                estado_doc = random.choice(['Pendiente', 'Aprobado'])

            obs_doc = None
            if estado_doc == 'Observado':
                obs_doc = 'El documento está incompleto o ilegible. Por favor reenvíe una versión clara.'
            elif estado_doc == 'Rechazado':
                obs_doc = 'El documento no corresponde al trámite solicitado.'

            doc = Documento(
                tramite_id=tramite.id,
                usuario_id=data['usuario'].id,
                nombre_original=nombre_orig,
                nombre_archivo=f'sim_{tramite.id}_{j}_{nombre_orig}',
                ruta_archivo=f'simulado/{tramite.id}/{nombre_orig}',
                tipo_archivo=tipo_arch,
                tamano_archivo=random.randint(50_000, 2_500_000),
                estado_documento=estado_doc,
                observacion=obs_doc,
                simulado=True,
                fecha_subida=fecha_creacion + timedelta(minutes=random.randint(1, 30))
            )
            db.session.add(doc)

        # ── Historial de estados ───────────────────────────────
        db.session.add(HistorialEstado(
            tramite_id=tramite.id, estado_anterior=None, estado_nuevo='Recibido',
            observacion='Trámite registrado por el ciudadano.',
            usuario_id=data['usuario'].id, fecha=fecha_creacion
        ))
        if data['estado'] != 'Recibido':
            db.session.add(HistorialEstado(
                tramite_id=tramite.id, estado_anterior='Recibido',
                estado_nuevo=data['estado'],
                observacion='Estado actualizado por personal municipal.',
                usuario_id=admin.id, fecha=fecha_act
            ))

        # ── Notificaciones ─────────────────────────────────────
        _crear_notif_tramite(tramite, data['usuario'], data['estado'])

    db.session.flush()


def _crear_notif_tramite(tramite, usuario, estado):
    mensajes = {
        'Recibido':    ('Tu trámite fue registrado',
                        f'Tu solicitud {tramite.codigo} fue recibida. Prioridad IA: {tramite.prioridad}.',
                        'info'),
        'En revisión': ('Trámite en revisión',
                        f'Tu solicitud {tramite.codigo} está siendo revisada.',
                        'info'),
        'Observado':   ('⚠️ Trámite observado',
                        f'Tu solicitud {tramite.codigo} tiene observaciones. Revisa los detalles.',
                        'warning'),
        'Aprobado':    ('✅ Trámite aprobado',
                        f'¡Tu solicitud {tramite.codigo} fue aprobada!',
                        'success'),
        'Rechazado':   ('❌ Trámite rechazado',
                        f'Tu solicitud {tramite.codigo} fue rechazada. Consulta las observaciones.',
                        'danger'),
    }
    titulo, mensaje, tipo = mensajes.get(estado, ('Actualización', 'Tu trámite fue actualizado.', 'info'))
    db.session.add(Notificacion(
        usuario_id=usuario.id, tramite_id=tramite.id,
        titulo=titulo, mensaje=mensaje, tipo=tipo,
        leida=(estado in ['Aprobado', 'Rechazado'])
    ))


# ─── HELPER PARA RUTAS ────────────────────────────────

def crear_notificacion(usuario_id, titulo, mensaje, tipo='info', tramite_id=None):
    """Crea y guarda una notificación. Llamado desde app.py."""
    db.session.add(Notificacion(
        usuario_id=usuario_id, tramite_id=tramite_id,
        titulo=titulo, mensaje=mensaje, tipo=tipo
    ))
    db.session.commit()
