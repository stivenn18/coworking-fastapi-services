import asyncio
import os
import sys
from pathlib import Path

# Asegurar que el directorio raíz esté en sys.path para importar ai_service
root_dir = Path(__file__).resolve().parent
sys.path.insert(0, str(root_dir))

from ai_service.openai_client import (
    recommend_space,
    generate_space_description,
    analyze_booking_pattern
)

async def main():
    print("=" * 70)
    print("  TALLER 6: APIS DE INTELIGENCIA ARTIFICIAL (LAB 12)")
    print("  Integracion de OpenAI (GPT-4o-mini) en Plataforma de Coworking")
    print("=" * 70)

    # 1. Datos del usuario
    preferences = {
        "need": "Sala de reuniones",
        "hours": 3,
        "budget": 150000,
        "people": 5,
        "notes": "Buena conexión a internet y ambiente tranquilo"
    }

    # 2. Espacios disponibles
    spaces = [
        {
            "id": "ESP001",
            "name": "Sala Ejecutiva",
            "capacity": 6,
            "price_per_hour": 40000,
            "wifi": True
        },
        {
            "id": "ESP002",
            "name": "Oficina Privada",
            "capacity": 2,
            "price_per_hour": 25000,
            "wifi": True
        },
        {
            "id": "ESP003",
            "name": "Sala de Conferencias",
            "capacity": 10,
            "price_per_hour": 60000,
            "wifi": True
        }
    ]

    # --------------------------------------------------------------------------
    # Prueba 1: Recomendar espacio de coworking
    # --------------------------------------------------------------------------
    print("\n[1] PROBANDO RECOMENDACION INTELIGENTE (recommend_space)...")
    recommendation = await recommend_space(preferences, spaces)

    print("\nRECOMENDACION:")
    print(f"  - Espacio Recomendado : {recommendation.get('recommended_space_id')}")
    print(f"  - Nivel de Confianza   : {recommendation.get('confidence')}")
    print(f"  - Justificacion (IA)   : {recommendation.get('reasoning')}")
    print(f"  - Alternativas         : {recommendation.get('alternatives')}")
    print(f"  - Consejos al Usuario  : {recommendation.get('tips')}")
    if "source" in recommendation:
        print(f"  - Motor Utilizado      : {recommendation.get('source')}")

    assert "recommended_space_id" in recommendation
    assert "reasoning" in recommendation
    print("  [OK] Funcion recommend_space() ejecuto exitosamente.")

    # --------------------------------------------------------------------------
    # Prueba 2: Generar descripción comercial atractiva
    # --------------------------------------------------------------------------
    print("\n[2] PROBANDO GENERACION DE DESCRIPCION (generate_space_description)...")
    description = await generate_space_description(spaces[0])

    print("\nDESCRIPCION:")
    print(f"  \"{description}\"")

    assert len(description) > 20
    print("  [OK] Funcion generate_space_description() ejecuto exitosamente.")

    # --------------------------------------------------------------------------
    # Prueba 3: Analizar patrones históricos de reservas
    # --------------------------------------------------------------------------
    print("\n[3] PROBANDO ANALISIS DE RESERVAS (analyze_booking_pattern)...")
    usage = [
        {"space_id": "ESP001", "hour": 10, "bookings": 8},
        {"space_id": "ESP001", "hour": 14, "bookings": 5},
        {"space_id": "ESP002", "hour": 10, "bookings": 1},
        {"space_id": "ESP003", "hour": 16, "bookings": 12},
        {"space_id": "ESP002", "hour": 18, "bookings": 2}
    ]

    analysis = await analyze_booking_pattern(usage)

    print("\nANALISIS:")
    print(f"  - Horas Pico           : {analysis.get('peak_hours')}")
    print(f"  - Espacios Subusados   : {analysis.get('underutilized_spaces')}")
    print(f"  - Sugerencias (IA)     : {analysis.get('recommendations')}")
    print(f"  - Demanda Proxima Sem. : {analysis.get('predicted_demand_next_week')}")

    assert "peak_hours" in analysis
    assert "recommendations" in analysis
    print("  [OK] Funcion analyze_booking_pattern() ejecuto exitosamente.")

    print("\n" + "=" * 70)
    print("  TODAS LAS PRUEBAS DE INTELIGENCIA ARTIFICIAL (LAB 12) PASARON!")
    print("=" * 70)

if __name__ == "__main__":
    asyncio.run(main())
