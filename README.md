# 🏛️ Sistema de Gestión de Trámites Municipales con Machine Learning
### Municipalidad Provincial de Yau — Trabajo Final SENATI

---

## 📋 Descripción del Proyecto

Aplicación web desarrollada con **Flask (Python)** que automatiza la gestión de trámites municipales. Utiliza **Machine Learning (Random Forest)** para clasificar y priorizar solicitudes en tiempo real, reduciendo tiempos de espera y mejorando la atención ciudadana.

---

## 🏗️ Arquitectura del Sistema

```
Ciudadano                    Flask Backend                   SQLite DB
   │                              │                              │
   ├─ Registrar trámite ────────► │                              │
   │                              ├─ ml_model.py ──── predice ──►│
   │                              │   (RandomForest)             │
   │ ◄─── prioridad asignada ────┤                              │
   │                              ├─ Guarda tramite ────────────►│
   │ ◄─── notificación ──────────┤                              │
   │                              │                              │
Admin ─── revisa/actualiza ──────►│                              │
   │                              ├─ Cambia estado ─────────────►│
Ciudadano ◄── notificación ──────┤                              │
```

---

## 🚀 Instalación y Ejecución

### Requisitos previos
- Python 3.9 o superior
- pip (gestor de paquetes Python)

### Pasos

```bash
# 1. Clonar o descomprimir el proyecto
cd municipalidad_ml

# 2. (Recomendado) Crear entorno virtual
python -m venv venv
# En Windows:
venv\Scripts\activate
# En Linux/Mac:
source venv/bin/activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Ejecutar la aplicación
python app.py
```

La aplicación se iniciará en: **http://127.0.0.1:5000**

---

## 👤 Cuentas de Prueba

| Rol          | Email                       | Contraseña     |
|--------------|-----------------------------|----------------|
| Administrador | admin@muyau.gob.pe         | admin123       |
| Ciudadana 1  | maria.torres@gmail.com      | ciudadano123   |
| Ciudadano 2  | juan.ramos@gmail.com        | ciudadano123   |
| Ciudadana 3  | ana.perez@gmail.com         | ciudadano123   |

---

## 🤖 Módulo de Machine Learning

### Algoritmo: Random Forest Classifier

El modelo analiza **7 características** de cada trámite:

| Característica        | Descripción                              |
|-----------------------|------------------------------------------|
| tipo_tramite          | Categoría del trámite (codificado)       |
| tiempo_estimado_dias  | Días promedio para resolución            |
| cantidad_documentos   | Número de documentos requeridos          |
| historial_retrasos    | Retrasos históricos del tipo de trámite  |
| nivel_urgencia        | Urgencia declarada por ciudadano (1–5)   |
| cantidad_observaciones| Observaciones previas en tipos similares |
| area_responsable      | Área municipal responsable (codificada)  |

### Clases de salida:
- 🔴 **Alta** — Requiere atención inmediata
- 🟡 **Media** — Atención normal
- 🟢 **Baja** — Sin urgencia especial

### Dataset
Ubicado en `dataset/tramites_dataset.csv` — 50 registros de ejemplo con datos balanceados.

---

## 📁 Estructura del Proyecto

```
municipalidad_ml/
│
├── app.py                  # Aplicación Flask principal + rutas
├── models.py               # Modelos SQLAlchemy (DB)
├── database.py             # Inicialización y datos de prueba
├── ml_model.py             # Modelo ML: entrenamiento y predicción
├── requirements.txt        # Dependencias Python
├── README.md               # Este archivo
│
├── templates/
│   ├── base.html           # Plantilla HTML base
│   ├── auth/
│   │   ├── login.html      # Inicio de sesión
│   │   ├── registro.html   # Registro ciudadano
│   │   ├── 403.html        # Error acceso denegado
│   │   └── 404.html        # Error no encontrado
│   ├── admin/
│   │   ├── base_admin.html # Layout con sidebar
│   │   ├── dashboard.html  # Dashboard con estadísticas
│   │   ├── tramites.html   # Listado con filtros
│   │   ├── detalle_tramite.html  # Detalle + cambio de estado
│   │   ├── usuarios.html   # Gestión de ciudadanos
│   │   └── reportes.html   # Reportes y gráficos
│   └── user/
│       ├── base_user.html  # Layout con navbar
│       ├── dashboard.html  # Panel del ciudadano
│       ├── tramites.html   # Lista de mis trámites
│       ├── nuevo_tramite.html    # Registrar trámite
│       ├── detalle_tramite.html  # Ver seguimiento
│       └── notificaciones.html  # Notificaciones
│
├── static/
│   ├── css/style.css       # Estilos responsive
│   └── js/main.js          # JavaScript interactivo
│
├── dataset/
│   └── tramites_dataset.csv  # Dataset para entrenamiento ML
│
└── instance/
    ├── database.db         # Base de datos SQLite (auto-generada)
    └── tramite_model.pkl   # Modelo ML entrenado (auto-generado)
```

---

## 🗃️ Diagrama de Base de Datos

```
roles            usuarios              tramites
─────────        ────────────          ────────────────
id               id                    id
nombre           nombres               codigo
descripcion      apellidos             usuario_id ────► usuarios
                 dni                   tipo_tramite_id ► tipos_tramite
                 email                 descripcion
                 telefono              estado
                 direccion             prioridad
                 password_hash         nivel_urgencia
                 rol_id ────► roles    observacion_admin
                 activo                confianza_ml
                 fecha_registro        fecha_creacion
                                       fecha_actualizacion
                                       fecha_resolucion

tipos_tramite         documentos            historial_estados
──────────────        ──────────            ─────────────────
id                    id                    id
nombre                tramite_id ►tramites  tramite_id ►tramites
descripcion           nombre                estado_anterior
area_responsable      tipo_archivo          estado_nuevo
tiempo_estimado       ruta                  observacion
documentos_requeridos simulado              usuario_id ►usuarios
historial_retrasos    fecha_subida          fecha
activo

notificaciones
──────────────
id
usuario_id ────► usuarios
tramite_id ────► tramites
titulo
mensaje
tipo
leida
fecha
```

---

## 🔄 Flujo Completo del Trámite

```
1. REGISTRO CIUDADANO
   └─► El ciudadano crea su cuenta con DNI, email y contraseña

2. INICIO DE SESIÓN
   └─► Accede al panel personalizado

3. REGISTRO DE TRÁMITE
   ├─► Selecciona tipo de trámite
   ├─► Escribe descripción detallada
   ├─► Indica nivel de urgencia (1–5)
   └─► Adjunta nombres de documentos

4. PREDICCIÓN ML (automático)
   ├─► El modelo RandomForest analiza las características
   ├─► Asigna prioridad: Alta / Media / Baja
   └─► Se registra el porcentaje de confianza

5. REVISIÓN ADMINISTRATIVA
   ├─► El admin ve el trámite en su dashboard
   ├─► Puede filtrar por estado, prioridad y tipo
   └─► Accede al detalle completo

6. ACTUALIZACIÓN DE ESTADO
   ├─► Admin cambia estado: En revisión / Observado / Aprobado / Rechazado
   ├─► Agrega observaciones si es necesario
   └─► Se genera historial del cambio

7. NOTIFICACIÓN AL CIUDADANO
   └─► El ciudadano recibe notificación interna automática

8. CONSULTA DEL CIUDADANO
   └─► Ve el estado actualizado y el historial en su panel
```

---

## 🛡️ Seguridad Implementada

- ✅ Contraseñas cifradas con Werkzeug (pbkdf2:sha256)
- ✅ Control de acceso por rol (Flask-Login)
- ✅ Protección de rutas con decoradores
- ✅ Validación de formularios en backend
- ✅ Separación de vistas admin/ciudadano
- ✅ Manejo de errores 403 y 404

---

## 🎓 Tecnologías Utilizadas

| Capa       | Tecnología                    |
|------------|-------------------------------|
| Frontend   | HTML5, CSS3, JavaScript       |
| Backend    | Python 3.x, Flask             |
| Base de datos | SQLite + Flask-SQLAlchemy  |
| ML         | scikit-learn, pandas, numpy   |
| Autenticación | Flask-Login, Werkzeug      |
| ORM        | SQLAlchemy                    |

---

*Desarrollado para SENATI — Taller de Desarrollo de Aplicaciones con Machine Learning*
