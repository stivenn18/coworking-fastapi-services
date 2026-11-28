import sys
from pathlib import Path
from starlette.testclient import TestClient

# Asegurar importación de ai_service
ROOT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT_DIR / "ai_service"))

from main import app

client = TestClient(app)

def test_health():
    print("\n--- PROBANDO GET /health ---")
    response = client.get("/health")
    assert response.status_code == 200, f"Error {response.status_code}: {response.text}"
    data = response.json()
    print("Respuesta:", data)
    assert data["status"] == "healthy"
    assert data["service"] == "ai"
    assert data["version"] == "1.0.0"
    print("  [OK] GET /health verificado con éxito.")

def test_recommend():
    print("\n--- PROBANDO POST /ai/recommend ---")
    payload = {
        "user_preferences": {
            "budget": 500000,
            "location": "Mocoa",
            "capacity": 4,
            "internet": True
        },
        "available_spaces": [
            {
                "id": "SPACE001",
                "name": "Coworking Centro",
                "price": 350000,
                "capacity": 4,
                "internet": True
            },
            {
                "id": "SPACE002",
                "name": "Coworking Premium",
                "price": 600000,
                "capacity": 8,
                "internet": True
            }
        ]
    }
    response = client.post("/ai/recommend", json=payload)
    assert response.status_code == 200, f"Error {response.status_code}: {response.text}"
    data = response.json()
    print("Respuesta:", data)
    assert data.get("success") is True
    assert "recommendation" in data
    print("  [OK] POST /ai/recommend verificado con éxito.")

def test_analyze_feedback():
    print("\n--- PROBANDO POST /ai/analyze-feedback ---")
    payload = {
        "text": "El espacio es excelente, tiene internet rápido y las instalaciones son cómodas, pero la atención al cliente es muy lenta.",
        "space_id": "SPACE001",
        "user_email": "usuario@correo.com"
    }
    response = client.post("/ai/analyze-feedback", json=payload)
    assert response.status_code == 200, f"Error {response.status_code}: {response.text}"
    data = response.json()
    print("Respuesta:", data)
    assert data.get("success") is True
    assert "analysis" in data
    analysis = data["analysis"]
    assert "sentiment" in analysis
    assert "key_phrases" in analysis
    assert analysis["space_id"] == "SPACE001"
    assert analysis["user_email"] == "usuario@correo.com"
    print("  [OK] POST /ai/analyze-feedback verificado con éxito.")

def test_generate_description():
    print("\n--- PROBANDO POST /ai/generate-description ---")
    payload = {
        "name": "Coworking Centro",
        "location": "Mocoa, Putumayo",
        "capacity": 6,
        "amenities": [
            "Internet de alta velocidad",
            "Aire acondicionado",
            "Sala de reuniones",
            "Cafetería"
        ]
    }
    response = client.post("/ai/generate-description", json=payload)
    assert response.status_code == 200, f"Error {response.status_code}: {response.text}"
    data = response.json()
    print("Respuesta:", data)
    assert data.get("success") is True
    assert "description" in data
    assert len(data["description"]) > 20
    print("  [OK] POST /ai/generate-description verificado con éxito.")

if __name__ == "__main__":
    print("=" * 70)
    print("  VERIFICACIÓN DE ENDPOINTS LAB 14 - FASTAPI + AZURE & OPENAI")
    print("=" * 70)
    test_health()
    test_recommend()
    test_analyze_feedback()
    test_generate_description()
    print("\n" + "=" * 70)
    print("  ¡TODOS LOS ENDPOINTS DE LAB 14 RESPONDIERON CORRECTAMENTE!")
    print("=" * 70)
