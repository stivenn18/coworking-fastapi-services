import sys
import os
from pathlib import Path
from typing import List, Dict, Any, Optional

# Asegurar que el directorio de ai_service esté en sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import uvicorn

# Importar funciones de IA (OpenAI / LAB 12)
from openai_client import (
    recommend_space,
    generate_space_description,
    analyze_booking_pattern
)

# Importar funciones de Análisis de Sentimientos (Azure AI / LAB 13)
from azure_client import (
    analyze_sentiment,
    extract_key_phrases,
    detect_language
)

# ------------------------------------------------------------------------------
# 1. CONFIGURACIÓN DE LA APLICACIÓN FASTAPI
# ------------------------------------------------------------------------------
app = FastAPI(
    title="Coworking AI Service (LAB 13 & 14)",
    version="1.0.0",
    description="Microservicio integrado de Inteligencia Artificial que combina OpenAI (GPT-4o-mini) y Azure Cognitive Services (Text Analytics) para recomendaciones, descripciones comerciales y análisis de sentimientos de clientes."
)

# CORS para consumo desde cualquier cliente o frontend web
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = Path(__file__).resolve().parent / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# ------------------------------------------------------------------------------
# 2. MODELOS PYDANTIC (LAB 12, 13 Y 14)
# ------------------------------------------------------------------------------
class RecommendationRequest(BaseModel):
    user_preferences: Optional[Dict[str, Any]] = None
    available_spaces: Optional[List[Dict[str, Any]]] = None
    # Compatibilidad con LAB 12
    preferences: Optional[Dict[str, Any]] = None
    spaces: Optional[List[Dict[str, Any]]] = None

class FeedbackRequest(BaseModel):
    text: str = Field(..., description="Comentario o reseña del cliente sobre el espacio")
    space_id: Optional[str] = Field(None, description="Identificador del espacio")
    user_email: Optional[str] = Field(None, description="Correo opcional del usuario")

class SpaceDescriptionRequest(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    capacity: Optional[int] = None
    amenities: Optional[List[str]] = None
    price_per_hour: Optional[float] = None
    # Soporte para objeto anidado space
    space: Optional[Dict[str, Any]] = None

class BookingAnalysisRequest(BaseModel):
    usage_data: List[Dict[str, Any]]


# ------------------------------------------------------------------------------
# 3. RUTAS WEB Y SALUD
# ------------------------------------------------------------------------------
@app.get("/", include_in_schema=False)
def serve_ui():
    """Sirve la interfaz web interactiva (Frontend) del microservicio de IA."""
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return RedirectResponse(url="/docs")

@app.get("/ui", include_in_schema=False)
def serve_ui_alias():
    return serve_ui()

@app.get("/health")
def health():
    """
    Endpoint de salud que verifica el estado operativo del microservicio.
    Cumple con el formato especificado en LAB 14:
    {"status": "healthy", "service": "ai", "version": "1.0.0"}
    """
    return {
        "status": "healthy",
        "service": "ai",
        "version": "1.0.0"
    }


# ------------------------------------------------------------------------------
# 4. ENDPOINT DE RECOMENDACIONES INTELIGENTES (OPENAI)
# ------------------------------------------------------------------------------
@app.post("/ai/recommend")
async def recommend(request: RecommendationRequest):
    """
    Recomienda el espacio ideal basado en las necesidades del usuario
    y los espacios disponibles usando IA generativa.
    """
    user_prefs = request.user_preferences or request.preferences or {}
    spaces_list = request.available_spaces or request.spaces or []

    if not spaces_list:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debe proporcionar una lista de espacios disponibles (available_spaces o spaces)."
        )

    try:
        result = await recommend_space(user_prefs, spaces_list)
        return {
            "success": True,
            "recommendation": result
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error en recomendación con IA: {str(e)}"
        )


# ------------------------------------------------------------------------------
# 5. ENDPOINT DE ANÁLISIS DE SENTIMIENTOS (AZURE AI LANGUAGE - LAB 13 & 14)
# ------------------------------------------------------------------------------
@app.post("/ai/analyze-feedback")
def analyze_feedback(request: FeedbackRequest):
    """
    Analiza el sentimiento de un comentario de usuario, extrae frases clave
    y detecta aspectos (Opinion Mining) utilizando Azure Cognitive Services.
    Nota: Función síncrona para ejecución eficiente en el threadpool de FastAPI.
    """
    if not request.text or not request.text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El texto del comentario es obligatorio."
        )

    try:
        sentiment = analyze_sentiment(request.text)
        key_phrases = extract_key_phrases(request.text)
        language = detect_language(request.text)

        # Inyectar el idioma detectado en el análisis si no está presente
        if isinstance(sentiment, dict) and "language" not in sentiment:
            sentiment["language"] = language

        return {
            "success": True,
            "analysis": {
                "sentiment": sentiment,
                "key_phrases": key_phrases,
                "space_id": request.space_id,
                "user_email": request.user_email
            }
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"No fue posible analizar el comentario: {str(e)}"
        )


# ------------------------------------------------------------------------------
# 6. ENDPOINT DE GENERACIÓN DE DESCRIPCIONES (OPENAI)
# ------------------------------------------------------------------------------
@app.post("/ai/generate-description")
async def generate_description(request: SpaceDescriptionRequest):
    """
    Genera automáticamente una descripción comercial atractiva para un espacio.
    """
    space_data = request.space or request.model_dump(exclude_unset=True, exclude={"space"})
    if not space_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debe proporcionar los datos del espacio de coworking."
        )

    try:
        description = await generate_space_description(space_data)
        return {
            "success": True,
            "description": description
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generando descripción con IA: {str(e)}"
        )

# Alias de compatibilidad con LAB 12
@app.post("/ai/describe", include_in_schema=False)
async def describe_alias(request: SpaceDescriptionRequest):
    return await generate_description(request)


# ------------------------------------------------------------------------------
# 7. ENDPOINT DE ANÁLISIS DE PATRONES DE RESERVA (LAB 12)
# ------------------------------------------------------------------------------
@app.post("/ai/analyze")
async def analyze_bookings(request: BookingAnalysisRequest):
    """
    Analiza datos históricos de reservas para detectar horas pico y optimización.
    """
    try:
        analysis = await analyze_booking_pattern(request.usage_data)
        return {
            "success": True,
            "analysis": analysis
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error en análisis de reservas con IA: {str(e)}"
        )


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8004)
