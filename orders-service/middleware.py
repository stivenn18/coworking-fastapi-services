import time
import asyncio
from collections import defaultdict
from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
import httpx

# ==============================================================================
# 2. RATE LIMITER: Limitar la cantidad de solicitudes por dirección IP
# ==============================================================================
class RateLimiter:
    """
    Controla la tasa de peticiones entrantes agrupadas por IP.
    Aplica una ventana deslizante de tiempo.
    """
    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests = defaultdict(list)

    def is_allowed(self, client_id: str) -> bool:
        now = time.time()
        # Eliminar las solicitudes que tengan más de window_seconds (60 segundos)
        self.requests[client_id] = [
            req_time for req_time in self.requests[client_id]
            if now - req_time < self.window_seconds
        ]

        # Comprobar si ya alcanzó el límite permitido
        if len(self.requests[client_id]) >= self.max_requests:
            return False

        # Registrar la solicitud actual y permitirla
        self.requests[client_id].append(now)
        return True

    def reset(self):
        """Reinicia los contadores de solicitudes (útil para pruebas)."""
        self.requests.clear()

# Instancia global del Rate Limiter
rate_limiter = RateLimiter(max_requests=100, window_seconds=60)

async def rate_limit_middleware(request: Request, call_next):
    """
    Middleware HTTP para FastAPI.
    Intercepta cada solicitud, identifica la IP y devuelve 429 si supera el límite.
    """
    client_ip = request.client.host if request.client else "127.0.0.1"

    if not rate_limiter.is_allowed(client_ip):
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={"error": "Too many requests"},
            headers={"Retry-After": "60"}
        )

    response = await call_next(request)
    return response


# ==============================================================================
# 3. CIRCUIT BREAKER: Proteger la comunicación con servicios externos
# ==============================================================================
class CircuitBreaker:
    """
    Implementa el patrón Circuit Breaker con tres estados:
      - CLOSED: Operación normal, permite solicitudes.
      - OPEN: Servicio fallando, bloquea llamadas de inmediato sin esperar timeouts.
      - HALF_OPEN: Estado de prueba de recuperación tras cumplirse recovery_timeout.
    """
    STATE_CLOSED = "closed"
    STATE_OPEN = "open"
    STATE_HALF_OPEN = "half_open"

    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = 0
        self.state = self.STATE_CLOSED

    def can_execute(self) -> bool:
        """Decide si se permite llamar al servicio externo."""
        # 1. Si está en CLOSED, permitir la solicitud
        if self.state == self.STATE_CLOSED:
            return True

        # 2. Si está en OPEN, comprobar si ya transcurrieron recovery_timeout segundos
        if self.state == self.STATE_OPEN:
            if time.time() - self.last_failure_time >= self.recovery_timeout:
                # 3. Transcurrió el tiempo, cambiar a HALF_OPEN y permitir prueba
                self.state = self.STATE_HALF_OPEN
                return True
            # 4. No ha transcurrido el tiempo, bloquear solicitud
            return False

        # 5. Si está en HALF_OPEN, permitir prueba de recuperación
        if self.state == self.STATE_HALF_OPEN:
            return True

        return True

    def record_success(self):
        """Reinicia el contador y cierra el circuito al recibir respuesta correcta."""
        self.failure_count = 0
        self.state = self.STATE_CLOSED

    def record_failure(self):
        """Incrementa fallos y abre el circuito si alcanza el umbral."""
        self.failure_count += 1
        self.last_failure_time = time.time()
        if self.failure_count >= self.failure_threshold:
            self.state = self.STATE_OPEN

    def reset(self):
        """Restablece el circuito al estado inicial (cerrado)."""
        self.failure_count = 0
        self.last_failure_time = 0
        self.state = self.STATE_CLOSED

# Controlador de Circuit Breaker específico para catalog-service
catalog_circuit = CircuitBreaker(failure_threshold=5, recovery_timeout=60)

async def call_catalog_with_breaker(url: str) -> dict:
    """
    Conecta con catalog-service protegiéndose con el Circuit Breaker.
    Si el circuito está abierto, rechaza de inmediato con 503.
    """
    # 1. Comprobar si el circuito permite ejecutar la solicitud
    if not catalog_circuit.can_execute():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Circuit breaker is OPEN: catalog-service unavailable"
        )

    # 2. Si está permitido, realizar la petición HTTP con timeout de 5 segundos
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(url)

            if response.status_code == 200:
                catalog_circuit.record_success()
                return response.json()
            elif response.status_code == 404:
                # 404 es recurso inexistente en catálogo, no caída del servicio
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Resource not found in catalog"
                )
            else:
                catalog_circuit.record_failure()
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail=f"Catalog service returned error status {response.status_code}"
                )

    except (httpx.RequestError, httpx.TimeoutException) as exc:
        catalog_circuit.record_failure()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Catalog service communication failure: {str(exc)}"
        )


# ==============================================================================
# 4. RETRY WITH BACKOFF: Reintentar operaciones con espera exponencial
# ==============================================================================
async def retry_with_backoff(func, max_retries: int = 3, base_delay: float = 1.0):
    """
    Ejecuta una función asíncrona reintentando hasta max_retries veces.
    El tiempo de espera se incrementa exponencialmente: base_delay * (2 ** attempt).
    Si todos los intentos fallan, eleva la última excepción capturada.
    """
    last_exception = None

    for attempt in range(max_retries):
        try:
            return await func()
        except Exception as e:
            last_exception = e
            if attempt < max_retries - 1:
                delay = base_delay * (2 ** attempt)
                print(f"Retry {attempt + 1}/{max_retries} after {delay}s: {str(e)}")
                await asyncio.sleep(delay)

    raise last_exception
