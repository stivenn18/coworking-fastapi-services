import sys
from pathlib import Path

# Permitir importación directa desde ai_service o raíz
CURRENT_DIR = Path(__file__).resolve().parent
AI_SERVICE_DIR = CURRENT_DIR / "ai_service"
if AI_SERVICE_DIR.exists():
    sys.path.insert(0, str(AI_SERVICE_DIR))
else:
    sys.path.insert(0, str(CURRENT_DIR))

from azure_client import (
    analyze_sentiment,
    extract_key_phrases,
    detect_language
)

# Comentario de prueba (LAB 13)
feedback = """
El espacio de coworking es excelente.
La conexión a internet es muy rápida,
pero las sillas son incómodas y la atención
del personal es demasiado lenta.
"""

# 1. Analizar sentimiento
sentiment = analyze_sentiment(feedback)
print("\n--- ANÁLISIS DE SENTIMIENTOS ---")
print(sentiment)

# 2. Extraer frases clave
phrases = extract_key_phrases(feedback)
print("\n--- FRASES CLAVE ---")
print(phrases)

# 3. Detectar idioma
language = detect_language(feedback)
print("\n--- IDIOMA DETECTADO ---")
print(language)
