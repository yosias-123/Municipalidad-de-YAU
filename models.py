"""
models.py - Modelos de base de datos SQLAlchemy
Municipalidad Provincial de Yau
"""

from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()


class Rol(db.Model):
    __tablename__ = 'roles'
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(50), unique=True, nullable=False)
    descripcion = db.Column(db.String(200))
    usuarios = db.relationship('Usuario', backref='rol', lazy=True)

    def __repr__(self):
        return f'<Rol {self.nombre}>'


class Usuario(UserMixin, db.Model):
    __tablename__ = 'usuarios'
    id = db.Column(db.Integer, primary_key=True)
    nombres = db.Column(db.String(100), nullable=False)
    apellidos = db.Column(db.String(100), nullable=False)
    dni = db.Column(db.String(8), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    telefono = db.Column(db.String(15))
    direccion = db.Column(db.String(200))
    password_hash = db.Column(db.String(256), nullable=False)
    rol_id = db.Column(db.Integer, db.ForeignKey('roles.id'), nullable=False)
    activo = db.Column(db.Boolean, default=True)
    fecha_registro = db.Column(db.DateTime, default=datetime.utcnow)

    tramites = db.relationship('Tramite', backref='solicitante', lazy=True)
    notificaciones = db.relationship('Notificacion', backref='usuario', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def nombre_completo(self):
        return f'{self.nombres} {self.apellidos}'

    def es_admin(self):
        return self.rol.nombre == 'Administrador'

    def __repr__(self):
        return f'<Usuario {self.email}>'


class TipoTramite(db.Model):
    __tablename__ = 'tipos_tramite'
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), unique=True, nullable=False)
    descripcion = db.Column(db.Text)
    area_responsable = db.Column(db.String(100))
    tiempo_estimado_dias = db.Column(db.Integer, default=7)
    documentos_requeridos = db.Column(db.Integer, default=2)
    historial_retrasos = db.Column(db.Integer, default=0)
    activo = db.Column(db.Boolean, default=True)

    tramites = db.relationship('Tramite', backref='tipo', lazy=True)

    def __repr__(self):
        return f'<TipoTramite {self.nombre}>'


class Tramite(db.Model):
    __tablename__ = 'tramites'
    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(20), unique=True, nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False)
    tipo_tramite_id = db.Column(db.Integer, db.ForeignKey('tipos_tramite.id'), nullable=False)
    descripcion = db.Column(db.Text, nullable=False)
    estado = db.Column(db.String(20), default='Recibido')
    # Estados: Recibido, En revisión, Observado, Aprobado, Rechazado
    prioridad = db.Column(db.String(10), default='Media')
    # Prioridades: Alta, Media, Baja
    nivel_urgencia = db.Column(db.Integer, default=1)
    observacion_admin = db.Column(db.Text)
    confianza_ml = db.Column(db.Float, default=0.0)
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)
    fecha_actualizacion = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    fecha_resolucion = db.Column(db.DateTime)

    documentos = db.relationship('Documento', backref='tramite', lazy=True, cascade='all, delete-orphan')
    historial = db.relationship('HistorialEstado', backref='tramite', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Tramite {self.codigo}>'


class Documento(db.Model):
    """
    Modelo completo de Gestión Documental.
    Almacena metadatos y ruta real del archivo subido.
    """
    __tablename__ = 'documentos'

    id = db.Column(db.Integer, primary_key=True)
    tramite_id = db.Column(db.Integer, db.ForeignKey('tramites.id'), nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False)

    # Datos del archivo
    nombre_original = db.Column(db.String(255), nullable=False)   # nombre que subió el usuario
    nombre_archivo = db.Column(db.String(255), nullable=False)     # nombre seguro guardado en disco
    ruta_archivo = db.Column(db.String(500), nullable=False)       # ruta relativa en uploads/
    tipo_archivo = db.Column(db.String(10), nullable=False)        # pdf, docx, jpg, jpeg, png
    tamano_archivo = db.Column(db.Integer, default=0)              # bytes
    simulado = db.Column(db.Boolean, default=False)                # True solo en datos de prueba

    # Gestión documental
    estado_documento = db.Column(db.String(20), default='Pendiente')
    # Estados: Pendiente, Aprobado, Observado, Rechazado
    observacion = db.Column(db.Text)                               # nota del admin sobre este doc

    fecha_subida = db.Column(db.DateTime, default=datetime.utcnow)
    fecha_revision = db.Column(db.DateTime)

    # Relaciones
    subido_por = db.relationship('Usuario', foreign_keys=[usuario_id], backref='documentos_subidos')

    @property
    def icono(self):
        iconos = {
            'pdf': '📄',
            'docx': '📝',
            'doc': '📝',
            'jpg': '🖼️',
            'jpeg': '🖼️',
            'png': '🖼️',
        }
        return iconos.get(self.tipo_archivo.lower(), '📎')

    @property
    def es_imagen(self):
        return self.tipo_archivo.lower() in ('jpg', 'jpeg', 'png')

    @property
    def es_pdf(self):
        return self.tipo_archivo.lower() == 'pdf'

    @property
    def tamano_legible(self):
        if self.tamano_archivo < 1024:
            return f'{self.tamano_archivo} B'
        elif self.tamano_archivo < 1024 * 1024:
            return f'{self.tamano_archivo // 1024} KB'
        else:
            return f'{self.tamano_archivo // (1024*1024):.1f} MB'

    def __repr__(self):
        return f'<Documento {self.nombre_original} [{self.estado_documento}]>'


class HistorialEstado(db.Model):
    __tablename__ = 'historial_estados'
    id = db.Column(db.Integer, primary_key=True)
    tramite_id = db.Column(db.Integer, db.ForeignKey('tramites.id'), nullable=False)
    estado_anterior = db.Column(db.String(20))
    estado_nuevo = db.Column(db.String(20), nullable=False)
    observacion = db.Column(db.Text)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'))
    fecha = db.Column(db.DateTime, default=datetime.utcnow)

    usuario = db.relationship('Usuario', backref='cambios_estado')

    def __repr__(self):
        return f'<Historial {self.estado_anterior} -> {self.estado_nuevo}>'


class Notificacion(db.Model):
    __tablename__ = 'notificaciones'
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False)
    tramite_id = db.Column(db.Integer, db.ForeignKey('tramites.id'), nullable=True)
    titulo = db.Column(db.String(200), nullable=False)
    mensaje = db.Column(db.Text, nullable=False)
    tipo = db.Column(db.String(30), default='info')
    # Tipos: info, success, warning, danger
    leida = db.Column(db.Boolean, default=False)
    fecha = db.Column(db.DateTime, default=datetime.utcnow)

    tramite_rel = db.relationship('Tramite', backref='notificaciones')

    def __repr__(self):
        return f'<Notificacion {self.titulo}>'
