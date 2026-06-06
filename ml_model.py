"""
ml_model.py - Módulo de Machine Learning para clasificación de trámites
Municipalidad Provincial de Yau
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
import joblib
import os

MODEL_PATH = os.path.join(os.path.dirname(__file__), 'instance', 'tramite_model.pkl')
ENCODERS_PATH = os.path.join(os.path.dirname(__file__), 'instance', 'encoders.pkl')

TIPO_TRAMITE_MAP = {
    'Licencia de Construcción': 0,
    'Certificado de Residencia': 1,
    'Permiso de Funcionamiento': 2,
    'Regularización de Propiedad': 3,
    'Certificado de Matrimonio': 4,
    'Licencia de Demolición': 5,
    'Permiso de Espectáculo': 6,
    'Certificado de No Adeudo': 7,
}

AREA_MAP = {
    'Obras': 0,
    'Registro Civil': 1,
    'Comercio': 2,
    'Catastro': 3,
    'Rentas': 4,
}

PRIORIDAD_MAP = {'Baja': 0, 'Media': 1, 'Alta': 2}
PRIORIDAD_INV = {0: 'Baja', 1: 'Media', 2: 'Alta'}


def train_model():
    """Entrena el modelo con el dataset de trámites."""
    dataset_path = os.path.join(os.path.dirname(__file__), 'dataset', 'tramites_dataset.csv')
    df = pd.read_csv(dataset_path)

    # Codificar variables categóricas
    df['tipo_tramite_enc'] = df['tipo_tramite'].map(TIPO_TRAMITE_MAP).fillna(0)
    df['area_enc'] = df['area_responsable'].map(AREA_MAP).fillna(0)
    df['prioridad_enc'] = df['prioridad'].map(PRIORIDAD_MAP)

    features = ['tipo_tramite_enc', 'tiempo_estimado_dias', 'cantidad_documentos',
                'historial_retrasos', 'nivel_urgencia', 'cantidad_observaciones', 'area_enc']

    X = df[features]
    y = df['prioridad_enc']

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    model = RandomForestClassifier(n_estimators=100, random_state=42, max_depth=5)
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)

    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump(model, MODEL_PATH)

    print(f"✅ Modelo entrenado con precisión: {accuracy:.2%}")
    print("\nReporte de clasificación:")
    print(classification_report(y_test, y_pred, target_names=['Baja', 'Media', 'Alta']))

    return model, accuracy


def load_model():
    """Carga el modelo entrenado."""
    if not os.path.exists(MODEL_PATH):
        print("Modelo no encontrado. Entrenando nuevo modelo...")
        train_model()
    return joblib.load(MODEL_PATH)


def predecir_prioridad(tipo_tramite, tiempo_estimado, cantidad_documentos,
                       historial_retrasos, nivel_urgencia, cantidad_observaciones, area):
    """
    Predice la prioridad de un trámite dado sus características.
    
    Parámetros:
        tipo_tramite (str): Tipo de trámite
        tiempo_estimado (int): Días estimados para resolución
        cantidad_documentos (int): Número de documentos requeridos
        historial_retrasos (int): Número de retrasos históricos del tipo de trámite
        nivel_urgencia (int): Urgencia del ciudadano (1-5)
        cantidad_observaciones (int): Observaciones previas similares
        area (str): Área responsable del trámite
    
    Retorna:
        dict: {'prioridad': 'Alta'|'Media'|'Baja', 'probabilidades': {...}}
    """
    try:
        model = load_model()

        tipo_enc = TIPO_TRAMITE_MAP.get(tipo_tramite, 0)
        area_enc = AREA_MAP.get(area, 0)

        features = pd.DataFrame([[
            tipo_enc, int(tiempo_estimado), int(cantidad_documentos),
            int(historial_retrasos), int(nivel_urgencia), int(cantidad_observaciones), area_enc
        ]], columns=['tipo_tramite_enc', 'tiempo_estimado_dias', 'cantidad_documentos',
                     'historial_retrasos', 'nivel_urgencia', 'cantidad_observaciones', 'area_enc'])

        pred = model.predict(features)[0]
        proba = model.predict_proba(features)[0]

        clases = model.classes_
        prob_dict = {PRIORIDAD_INV[int(c)]: round(float(p) * 100, 1) for c, p in zip(clases, proba)}

        return {
            'prioridad': PRIORIDAD_INV[int(pred)],
            'probabilidades': prob_dict,
            'confianza': round(float(max(proba)) * 100, 1)
        }

    except Exception as e:
        print(f"Error en predicción ML: {e}")
        # Fallback con reglas simples
        if nivel_urgencia >= 4 or historial_retrasos >= 3:
            prioridad = 'Alta'
        elif nivel_urgencia >= 3 or historial_retrasos >= 1:
            prioridad = 'Media'
        else:
            prioridad = 'Baja'
        return {'prioridad': prioridad, 'probabilidades': {}, 'confianza': 0}


# Mapas de configuración de tipos de trámite
TIPOS_TRAMITE_CONFIG = {
    'Licencia de Construcción': {
        'tiempo_estimado': 30,
        'cantidad_documentos': 8,
        'historial_retrasos': 2,
        'area': 'Obras'
    },
    'Certificado de Residencia': {
        'tiempo_estimado': 3,
        'cantidad_documentos': 2,
        'historial_retrasos': 0,
        'area': 'Registro Civil'
    },
    'Permiso de Funcionamiento': {
        'tiempo_estimado': 15,
        'cantidad_documentos': 6,
        'historial_retrasos': 1,
        'area': 'Comercio'
    },
    'Regularización de Propiedad': {
        'tiempo_estimado': 60,
        'cantidad_documentos': 12,
        'historial_retrasos': 4,
        'area': 'Catastro'
    },
    'Certificado de Matrimonio': {
        'tiempo_estimado': 5,
        'cantidad_documentos': 3,
        'historial_retrasos': 0,
        'area': 'Registro Civil'
    },
    'Licencia de Demolición': {
        'tiempo_estimado': 25,
        'cantidad_documentos': 8,
        'historial_retrasos': 1,
        'area': 'Obras'
    },
    'Permiso de Espectáculo': {
        'tiempo_estimado': 10,
        'cantidad_documentos': 4,
        'historial_retrasos': 0,
        'area': 'Comercio'
    },
    'Certificado de No Adeudo': {
        'tiempo_estimado': 7,
        'cantidad_documentos': 3,
        'historial_retrasos': 1,
        'area': 'Rentas'
    },
}


if __name__ == '__main__':
    print("🔧 Entrenando modelo de Machine Learning...")
    train_model()
    print("\n🧪 Probando predicción de ejemplo...")
    resultado = predecir_prioridad(
        tipo_tramite='Licencia de Construcción',
        tiempo_estimado=30,
        cantidad_documentos=8,
        historial_retrasos=2,
        nivel_urgencia=4,
        cantidad_observaciones=1,
        area='Obras'
    )
    print(f"Resultado: {resultado}")
