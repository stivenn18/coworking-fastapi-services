import os
import sys
import time
import asyncio
from pathlib import Path

# Agregar directorio de orders-service al path
orders_service_dir = Path(__file__).resolve().parent / "orders-service"
sys.path.insert(0, str(orders_service_dir))

from fastapi.testclient import TestClient
from middleware import RateLimiter, CircuitBreaker, retry_with_backoff, rate_limiter, catalog_circuit
from main import app

print("=" * 70)
print("  TALLER 5: RESILIENCIA EN FASTAPI - LAB 11")
print("  (Rate Limiting + Circuit Breaker + Retry with Backoff)")
print("=" * 70)

# ==============================================================================
# 1. PRUEBA DEL RATE LIMITER
# ==============================================================================
print("\n[1] Probando mecanismo RateLimiter (Ventana deslizante)...")
custom_limiter = RateLimiter(max_requests=3, window_seconds=2)
client_ip = "192.168.1.50"

# Primeras 3 solicitudes deben permitirse
assert custom_limiter.is_allowed(client_ip) is True
assert custom_limiter.is_allowed(client_ip) is True
assert custom_limiter.is_allowed(client_ip) is True
print("    [OK] 3 solicitudes iniciales permitidas (dentro del limite)")

# La 4ta solicitud en la misma ventana debe bloquearse
assert custom_limiter.is_allowed(client_ip) is False
print("    [OK] 4ta solicitud bloqueada correctamente (limite excedido)")

# Otra IP diferente debe tener su propio contador independiente
other_ip = "192.168.1.99"
assert custom_limiter.is_allowed(other_ip) is True
print("    [OK] IP independiente 192.168.1.99 permitida correctamente")

# Probar expiración de la ventana (esperar 2.1 segundos)
print("    - Esperando 2.1s para expiracion de la ventana de tiempo...")
time.sleep(2.1)
assert custom_limiter.is_allowed(client_ip) is True
print("    [OK] Solicitud permitida tras expirar la ventana de tiempo")

# ==============================================================================
# 2. PRUEBA DEL CIRCUIT BREAKER (Estados CLOSED, OPEN, HALF_OPEN)
# ==============================================================================
print("\n[2] Probando patron Circuit Breaker...")
breaker = CircuitBreaker(failure_threshold=5, recovery_timeout=2)

# 2.1 Estado inicial CLOSED
assert breaker.state == CircuitBreaker.STATE_CLOSED
assert breaker.can_execute() is True
print("    [OK] Estado inicial: CLOSED (permite solicitudes)")

# 2.2 Registrar 4 fallos (umbral es 5) -> Debe mantenerse CLOSED
for i in range(4):
    breaker.record_failure()
assert breaker.state == CircuitBreaker.STATE_CLOSED
assert breaker.failure_count == 4
assert breaker.can_execute() is True
print("    [OK] 4 fallos acumulados: circuito sigue CLOSED (threshold=5)")

# 2.3 Quinto fallo -> Debe pasar a OPEN y bloquear
breaker.record_failure()
assert breaker.state == CircuitBreaker.STATE_OPEN
assert breaker.failure_count == 5
assert breaker.can_execute() is False
print("    [OK] 5to fallo registrado: circuito cambia a OPEN (bloquea solicitudes)")

# 2.4 Recuperación tras timeout (2 segundos) -> Pasa a HALF_OPEN
print("    - Esperando 2.1s de recovery_timeout para prueba de recuperacion...")
time.sleep(2.1)
assert breaker.can_execute() is True
assert breaker.state == CircuitBreaker.STATE_HALF_OPEN
print("    [OK] recovery_timeout cumplido: circuito pasa a HALF_OPEN")

# 2.5 Registro de éxito en HALF_OPEN -> Vuelve a CLOSED
breaker.record_success()
assert breaker.state == CircuitBreaker.STATE_CLOSED
assert breaker.failure_count == 0
assert breaker.can_execute() is True
print("    [OK] Exito registrado: circuito restablecido a CLOSED con fallos en 0")

# ==============================================================================
# 3. PRUEBA DEL RETRY WITH BACKOFF
# ==============================================================================
print("\n[3] Probando Retry with Backoff...")

# 3.1 Operación que falla 2 veces y triunfa en el 3er intento
attempt_count = 0
async def flaky_service():
    global attempt_count
    attempt_count += 1
    if attempt_count < 3:
        raise ValueError(f"Fallo transitorio intento {attempt_count}")
    return "Operacion exitosa en intento 3"

result = asyncio.run(retry_with_backoff(flaky_service, max_retries=3, base_delay=0.1))
assert result == "Operacion exitosa en intento 3"
assert attempt_count == 3
print("    [OK] Reintentos con éxito en intento 3 tras 2 fallos transitorios")

# 3.2 Operación que falla siempre (debe lanzar la última excepción tras 3 intentos)
fail_count = 0
async def always_failing_service():
    global fail_count
    fail_count += 1
    raise RuntimeError(f"Fallo definitivo {fail_count}")

failed_as_expected = False
try:
    asyncio.run(retry_with_backoff(always_failing_service, max_retries=3, base_delay=0.1))
except RuntimeError as ex:
    failed_as_expected = True
    assert "Fallo definitivo 3" in str(ex)

assert failed_as_expected is True
assert fail_count == 3
print("    [OK] Operacion permanentemente fallida aborto tras exactamente 3 intentos")

# ==============================================================================
# 4. PRUEBA DE INTEGRACIÓN HTTP EN FASTAPI
# ==============================================================================
print("\n[4] Probando integracion de Middleware y Endpoint en FastAPI...")
client = TestClient(app)

# 4.1 Endpoint de estado de resiliencia
res_status = client.get("/resilience/status")
assert res_status.status_code == 200
data = res_status.json()
print("    [OK] GET /resilience/status responde 200 OK:")
print(f"         Circuit Breaker: {data['circuit_breaker']['state']}")
print(f"         Rate Limiter max_requests: {data['rate_limiter']['max_requests']}")

# 4.2 Probar Rate Limiting HTTP (forzar límite con rate_limiter local)
rate_limiter.reset()
rate_limiter.max_requests = 2  # Configurar temporalmente en 2 para la prueba

r1 = client.get("/resilience/status")
r2 = client.get("/resilience/status")
r3 = client.get("/resilience/status")

assert r1.status_code == 200
assert r2.status_code == 200
assert r3.status_code == 429
assert r3.json() == {"error": "Too many requests"}
assert r3.headers.get("retry-after") == "60"
print("    [OK] Middleware HTTP intercepta y responde 429 Too Many Requests con Retry-After: 60")

# Restaurar límite por defecto
rate_limiter.reset()
rate_limiter.max_requests = 100

print("\n" + "=" * 70)
print("  TODAS LAS PRUEBAS DEL TALLER 5 (LAB 11) PASARON CON EXITO!")
print("=" * 70)
