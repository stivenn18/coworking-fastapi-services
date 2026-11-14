Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "  DEMOSTRACION EN VIVO: CIRCUIT BREAKER + RETRY WITH BACKOFF" -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan

# 1. Registrar usuario de prueba (si ya existe, ignoramos el 400 Bad Request)
Write-Host "`n[1] Asegurando usuario de prueba en la base de datos..." -ForegroundColor Yellow
$userPayload = '{"email":"demo@coworking.com","full_name":"Usuario Demo","password":"DemoPassword2026!","role":"admin"}'
try {
    $registered = Invoke-RestMethod -Uri "http://localhost:8002/auth/register" -Method Post -ContentType "application/json" -Body $userPayload
    Write-Host "    [OK] Usuario 'demo@coworking.com' registrado exitosamente." -ForegroundColor Green
} catch {
    Write-Host "    [INFO] Usuario ya existe en la base de datos. Continuando..." -ForegroundColor DarkGray
}

# 2. Iniciar sesión y obtener el Token JWT
Write-Host "`n[2] Iniciando sesion para obtener Token JWT..." -ForegroundColor Yellow
$loginResponse = Invoke-RestMethod -Uri "http://localhost:8002/auth/login" -Method Post -Body @{
    username = "demo@coworking.com"
    password = "DemoPassword2026!"
}
$token = $loginResponse.access_token
Write-Host "    [OK] Token JWT obtenido: $($token.Substring(0, 35))..." -ForegroundColor Green

# 3. Disparar 6 llamadas a /orders para probar el Circuit Breaker y Backoff
Write-Host "`n[3] Enviando 6 peticiones a /orders (simulando falla en catalog-service)..." -ForegroundColor Yellow
$orderBody = '{"space_id":999,"hours":2}'

1..6 | ForEach-Object {
    $i = $_
    Write-Host "`n--- Intento $i de 6 ---" -ForegroundColor Cyan
    try {
        $res = Invoke-RestMethod -Uri "http://localhost:8002/orders" -Method Post -Headers @{ Authorization = "Bearer $token" } -ContentType "application/json" -Body $orderBody
        Write-Host "Respuesta exitosa: $res" -ForegroundColor Green
    } catch {
        $status = $_.Exception.Response.StatusCode.value__
        $stream = $_.Exception.Response.GetResponseStream()
        $reader = New-Object System.IO.StreamReader($stream)
        $msg = $reader.ReadToEnd()
        Write-Host "    HTTP Status: $status" -ForegroundColor Red
        Write-Host "    Detalle: $msg" -ForegroundColor Yellow
    }
}

# 4. Consultar y mostrar el estado final del Circuit Breaker
Write-Host "`n======================================================================" -ForegroundColor Cyan
Write-Host "  ESTADO FINAL DEL CIRCUIT BREAKER (/resilience/status)" -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan

$statusRes = Invoke-RestMethod -Uri "http://localhost:8002/resilience/status" -Method Get
$cb = $statusRes.circuit_breaker
Write-Host "Estado del circuito : $($cb.state.ToUpper())" -ForegroundColor $(if ($cb.state -eq "open") { "Red" } else { "Green" })
Write-Host "Fallos acumulados   : $($cb.failure_count) (Umbral para abrir: $($cb.failure_threshold))" -ForegroundColor Yellow
Write-Host "Tiempo de cooldown  : $($cb.recovery_timeout) segundos" -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan
