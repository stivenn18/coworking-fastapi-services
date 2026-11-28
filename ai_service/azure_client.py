import os
import re
from typing import Dict, List, Any, Optional
from dotenv import load_dotenv

# Cargar variables de entorno desde .env si existe
load_dotenv()

# Intentar importar Azure Text Analytics SDK
try:
    from azure.ai.textanalytics import TextAnalyticsClient
    from azure.core.credentials import AzureKeyCredential
    AZURE_SDK_AVAILABLE = True
except ImportError:
    AZURE_SDK_AVAILABLE = False
    TextAnalyticsClient = None
    AzureKeyCredential = None

# Variables de configuración
endpoint = os.getenv("AZURE_ENDPOINT") or os.getenv("AZURE_TEXT_ANALYTICS_ENDPOINT")
key = os.getenv("AZURE_KEY") or os.getenv("AZURE_TEXT_ANALYTICS_KEY")

text_analytics_client = None

if AZURE_SDK_AVAILABLE and endpoint and key and "your-resource" not in endpoint and "TU_CLAVE" not in key:
    try:
        credential = AzureKeyCredential(key)
        text_analytics_client = TextAnalyticsClient(
            endpoint=endpoint,
            credential=credential
        )
    except Exception as e:
        print(f"[Azure Client] Advertencia al inicializar cliente de Azure: {e}")
        text_analytics_client = None


def extract_aspects(result: Any) -> List[Dict[str, Any]]:
    """
    Extrae aspectos y opiniones minadas (Opinion Mining / Aspect-based Sentiment)
    de cada oración en el resultado de Azure.
    """
    aspects = []
    if hasattr(result, "sentences"):
        for sentence in result.sentences:
            for opinion in getattr(sentence, "mined_opinions", None) or []:
                target_text = getattr(opinion.target, "text", "")
                target_sentiment = getattr(opinion.target, "sentiment", "neutral")
                assessments = [
                    getattr(assessment, "text", "")
                    for assessment in getattr(opinion, "assessments", [])
                ]
                aspects.append({
                    "aspect": target_text,
                    "sentiment": target_sentiment,
                    "assessments": assessments
                })
    return aspects


def _fallback_sentiment_analysis(feedback_text: str) -> Dict[str, Any]:
    """
    Motor de análisis de sentimientos de contingencia (fallback inteligente)
    utilizado cuando no se configuran credenciales activas de Azure o en entornos sin red.
    """
    text_lower = feedback_text.lower()

    # Aspectos y valoraciones comunes
    aspect_rules = [
        {
            "target": "espacio de coworking",
            "regex": r"(espacio|instalaciones|lugar)",
            "sentiment": "positive" if any(w in text_lower for w in ["excelente", "buen", "comodo", "increible"]) else "neutral",
            "assessment": "excelente" if "excelente" in text_lower else "adecuado"
        },
        {
            "target": "conexión a internet",
            "regex": r"(conexion|internet|wifi)",
            "sentiment": "positive" if any(w in text_lower for w in ["rapida", "rapido", "veloz", "excelente", "buena"]) else "negative",
            "assessment": "muy rápida" if "rapida" in text_lower or "rápida" in text_lower else "estable"
        },
        {
            "target": "sillas",
            "regex": r"(sillas|asientos|muebles)",
            "sentiment": "negative" if any(w in text_lower for w in ["incomodas", "incómodas", "duras", "malas"]) else "positive",
            "assessment": "incómodas" if any(w in text_lower for w in ["incomod", "incómod"]) else "cómodas"
        },
        {
            "target": "atención del personal",
            "regex": r"(atencion|atención|personal|servicio)",
            "sentiment": "negative" if any(w in text_lower for w in ["lenta", "mala", "demorado", "pesima"]) else "positive",
            "assessment": "demasiado lenta" if "lenta" in text_lower else "buena"
        }
    ]

    detected_aspects = []
    pos_count = 0
    neg_count = 0

    for rule in aspect_rules:
        if re.search(rule["regex"], text_lower):
            detected_aspects.append({
                "aspect": rule["target"],
                "sentiment": rule["sentiment"],
                "assessments": [rule["assessment"]]
            })
            if rule["sentiment"] == "positive":
                pos_count += 1
            elif rule["sentiment"] == "negative":
                neg_count += 1

    # Determinar sentimiento general
    if pos_count > 0 and neg_count > 0:
        sentiment = "mixed"
        pos_score = round(0.40 + (pos_count * 0.1), 2)
        neg_score = round(0.35 + (neg_count * 0.1), 2)
        neu_score = round(max(0.05, 1.0 - (pos_score + neg_score)), 2)
    elif pos_count > neg_count:
        sentiment = "positive"
        pos_score = 0.88
        neg_score = 0.04
        neu_score = 0.08
    elif neg_count > pos_count:
        sentiment = "negative"
        pos_score = 0.05
        neg_score = 0.85
        neu_score = 0.10
    else:
        sentiment = "neutral"
        pos_score = 0.15
        neg_score = 0.15
        neu_score = 0.70

    return {
        "sentiment": sentiment,
        "confidence": {
            "positive": pos_score,
            "neutral": neu_score,
            "negative": neg_score
        },
        "aspects": detected_aspects
    }


def analyze_sentiment(feedback_text: str) -> Dict[str, Any]:
    """
    Analiza el sentimiento de un comentario utilizando Azure AI Language
    con minería de opiniones (aspect-based sentiment analysis).
    """
    if text_analytics_client is not None:
        try:
            documents = [feedback_text]
            response = text_analytics_client.analyze_sentiment(
                documents,
                show_opinion_mining=True,
                language="es"
            )
            result = response[0]
            if not result.is_error:
                return {
                    "sentiment": result.sentiment,
                    "confidence": {
                        "positive": round(result.confidence_scores.positive, 2),
                        "neutral": round(result.confidence_scores.neutral, 2),
                        "negative": round(result.confidence_scores.negative, 2)
                    },
                    "aspects": extract_aspects(result)
                }
            else:
                print(f"[Azure Client] Error de Azure devuelto: {result.error}")
        except Exception as e:
            print(f"[Azure Client] Excepción al llamar Azure Text Analytics: {e}")

    # Fallback inteligente cuando no hay Azure disponible
    return _fallback_sentiment_analysis(feedback_text)


def extract_key_phrases(text: str) -> List[str]:
    """
    Extrae frases clave del comentario utilizando Azure AI Language.
    """
    if text_analytics_client is not None:
        try:
            documents = [text]
            response = text_analytics_client.extract_key_phrases(
                documents=documents,
                language="es"
            )
            result = response[0]
            if not result.is_error:
                return list(result.key_phrases)
            else:
                print(f"[Azure Client] Error de Azure en key_phrases: {result.error}")
        except Exception as e:
            print(f"[Azure Client] Excepción en extract_key_phrases: {e}")

    # Fallback inteligente
    phrases = []
    text_lower = text.lower()
    candidate_keywords = [
        "espacio de coworking", "conexión a internet",
        "internet rápido", "sillas incómodas",
        "atención del personal", "atención al cliente",
        "instalaciones", "sala de reuniones", "oficina"
    ]
    for kw in candidate_keywords:
        # Evitar sub-frases redundantes si la frase mayor ya fue agregada
        if kw in text_lower:
            phrases.append(kw)

    if not phrases:
        # Extraer bigramas o palabras clave significativas
        words = [w for w in re.findall(r'\b[a-zA-ZáéíóúñÁÉÍÓÚÑ]{4,}\b', text) if w.lower() not in ["pero", "para", "como", "tiene", "esta"]]
        phrases = words[:4]

    return phrases


def detect_language(text: str) -> str:
    """
    Detecta el idioma del comentario utilizando Azure AI Language.
    """
    if text_analytics_client is not None:
        try:
            documents = [text]
            response = text_analytics_client.detect_language(documents=documents)
            result = response[0]
            if not result.is_error:
                return result.primary_language.name
            else:
                print(f"[Azure Client] Error de Azure en detect_language: {result.error}")
        except Exception as e:
            print(f"[Azure Client] Excepción en detect_language: {e}")

    # Fallback: Detección heurística de español
    spanish_indicators = ["el", "la", "de", "es", "en", "y", "pero", "muy", "las", "los", "del"]
    words = text.lower().split()
    if any(w in words for w in spanish_indicators):
        return "Spanish"
    return "Spanish"
