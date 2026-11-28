# Coworking Services - De Microservicios a Sistemas Distribuidos Inteligentes

Proyecto integral que abarca la evolución arquitectónica completa a través de 6 talleres:
1. **Taller 1:** Microservicios con FastAPI, Docker Compose y Chaos Engineering.
2. **Taller 2:** Migración Serverless y Event-Driven con AWS SAM, API Gateway, EventBridge, SQS y Lambdas.
3. **Taller 3:** Bases de Datos en la Nube con PostgreSQL en AWS RDS (SQLAlchemy + Alembic) y MongoDB Atlas para Analytics.
4. **Taller 4:** Backend Avanzado FastAPI - Autenticación JWT, Hashes bcrypt, Jerarquía RBAC y Protección de Rutas (LAB 10).
5. **Taller 5:** Resiliencia y Alta Disponibilidad - Rate Limiting (429), Circuit Breaker (503) y Retry with Exponential Backoff (LAB 11).
6. **Taller 6:** APIs de Inteligencia Artificial - Integración de OpenAI GPT-4o-mini con AsyncOpenAI para Recomendación Inteligente, Marketing Automático y Analítica Predictiva (LAB 12).
7. **Taller 7:** Azure Cognitive Services & Endpoints Integrados de IA en FastAPI - Análisis de Sentimientos, Minería de Opiniones (Opinion Mining), Extracción de Frases Clave y Lambda Integration (LAB 13 & LAB 14).

---

## 🏗 Arquitectura Global del Sistema

```
                        [ Clientes / API ]
                                │
               ┌────────────────┴────────────────┐
               │                                 │
               ▼                                 ▼
       [ catalog-service ]               [ orders-service ]
     (FastAPI / AWS Lambda)                (FastAPI / ECS)
               │                                 │
               │ (EventBridge / SQS)             ├──────────────────────────┐
               ▼                                 ▼                          ▼
       [ consumer-fn ]                ┌─────────────────────┐    ┌────────────────────┐
               │                      │   PostgreSQL RDS    │    │   analytics-svc    │
               └─► [ Webhook Sync ]──►│  (órdenes, usuarios)│    │     (FastAPI)      │
                                      └─────────────────────┘    └──────────┬─────────┘
                                                                            │
                                                                            ▼
                                                                 ┌────────────────────┐
                                                                 │   MongoDB Atlas    │
                                                                 │  (métricas y logs) │
                                                                 └────────────────────┘
```

---

## 📁 Estructura del Proyecto

```text
coworking-fastapi-services/
├── README.md
├── docker-compose.yml                     # Orquestación de servicios y BDs locales
├── template.yaml                          # AWS SAM (Serverless: Lambdas + EventBridge + SQS)
├── architecture-diagram.png
├── chaos-report.md                        # Informe técnico de Chaos Engineering
├── chaos-test.sh / chaos-test.ps1         # Scripts de prueba de caos (Lab 4)
├── coworking.postman_collection.json      # Colección Postman de los 3 talleres
│
├── catalog-service/                       # Taller 1: Catálogo de espacios original
│   ├── main.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── orders-service/                        # Talleres 1, 2 y 3: Servicio de Órdenes
│   ├── main.py                            # Endpoints + persistencia en PostgreSQL
│   ├── database.py                        # Modelos SQLAlchemy + Connection Pooling
│   ├── alembic.ini                        # Configuración de migraciones
│   ├── alembic/                           # Entorno y versiones de migraciones
│   ├── requirements.txt                   # Incluye sqlalchemy, alembic, psycopg2
│   └── Dockerfile
│
├── analytics-service/                     # Taller 3 (Lab 9): Servicio de Analytics
│   ├── main.py                            # Endpoints de eventos y agregación
│   ├── mongodb_client.py                  # Conexión MongoDB Atlas + Índices + Pipelines
│   ├── requirements.txt                   # Incluye pymongo, fastapi
│   └── Dockerfile
│
├── lambda-catalog/                        # Taller 2 (Lab 6): Lambda catalog-service
│   ├── handler.py
│   └── requirements.txt
│
├── lambda-consumer/                       # Taller 2 (Lab 7): Lambda consumer de SQS
│   ├── handler.py
│   └── requirements.txt
│
├── run_workshop3_tests.py                 # Suite de validación Taller 3 (BDs)
├── test_serverless_event_flow.py          # Suite de validación Taller 2 (Serverless)
└── run_workshop_tests.py                  # Suite de validación Taller 1 (Chaos)
```

---

## 💾 Taller 3: Bases de Datos en la Nube (Labs 8 y 9)

### Objetivo
Reemplazar el almacenamiento volátil en memoria por bases de datos de producción:
* **PostgreSQL (AWS RDS)**: Para datos relacionales estructurados y transaccionales (órdenes, usuarios) usando **SQLAlchemy ORM** y control de esquema con **Alembic**.
* **MongoDB Atlas**: Para datos no estructurados y de alta ingesta (eventos de uso, analítica de ocupación, métricas y agregaciones).

---

### 1. LAB 8: PostgreSQL con SQLAlchemy + Alembic

#### Componentes:
* **`orders-service/database.py`**:
  * Motor `create_engine` con Connection Pooling configurado (`pool_size=10`, `max_overflow=20`, `pool_pre_ping=True`, `pool_recycle=3600`).
  * Modelo declarativo `OrderModel` con tabla `orders`, índices en `space_id` y `user_email`, y enum de estado (`OrderStatus: PENDING, CONFIRMED, CANCELLED`).
  * Dependencia `get_db()` para inyección limpia de sesión por petición.
* **Migraciones con Alembic**:
  * `alembic.ini` y `alembic/env.py` configurados para autogeneración basada en `Base.metadata`.
  * Migración inicial: `001_initial_schema.py`.

#### Comandos de Migración:
```bash
cd orders-service
# Aplicar migraciones pendientes
alembic upgrade head

# Revertir última migración si es necesario
alembic downgrade -1
```

---

### 2. LAB 9: MongoDB Atlas para Analytics

#### Componentes:
* **`analytics-service/mongodb_client.py`**:
  * Cliente `MongoClient` configurado con Connection Pool (`maxPoolSize=50`, `minPoolSize=10`) y reintentos automáticos (`retryWrites=True`, `retryReads=True`).
  * Creación declarativa de índices compuestos (`event_type`, `space_id`, `timestamp`).
  * Pipelines de agregación (`$match`, `$group`, `$sort`) para calcular métricas de negocio:
    * Total de reservas confirmadas.
    * Ingresos totales generados.
    * Total de horas de coworking contratadas.
    * Ranking de espacios más rentables / demandados.
* **`analytics-service/main.py`**:
  * `POST /analytics/events`: Ingesta de eventos en tiempo real.
  * `GET /analytics/summary`: Retorna el reporte agregado de analítica.
  * `GET /health`: Estado del servicio y ping a MongoDB.

---

### 3. Ejecución Completa con Docker Compose

Para levantar toda la arquitectura con PostgreSQL, MongoDB y los 3 microservicios:

```bash
docker-compose up --build -d
```

#### Pruebas de Endpoints:
```bash
# 1. Crear una orden (se persiste en PostgreSQL y envía evento a Analytics)
curl -X POST "http://localhost:8002/orders?space_id=1&user_email=juan@test.com&hours=3"

# 2. Consultar órdenes persistidas en PostgreSQL
curl http://localhost:8002/orders

# 3. Consultar métricas y analíticas agregadas desde MongoDB
curl http://localhost:8003/analytics/summary
```

---

### 4. Conexión a AWS RDS y MongoDB Atlas en la Nube

Para conectar los servicios a tus instancias reales en la nube:
1. **PostgreSQL en AWS RDS**:
   Configura la variable `DATABASE_URL`:
   ```bash
   DATABASE_URL=postgresql://<usuario>:<password>@<endpoint-rds.amazonaws.com>:5432/<nombre_bd>
   ```
2. **MongoDB Atlas**:
   Configura la variable `MONGODB_URI`:
   ```bash
   MONGODB_URI=mongodb+srv://<usuario>:<password>@<cluster.mongodb.net>/coworking_analytics?retryWrites=true&w=majority
   ```

---

## 🔐 Taller 4: Backend Avanzado FastAPI (LAB 10: Autenticación JWT + RBAC)

Implementación integral de seguridad empresarial en `orders-service`:

### 1. Componentes Clave (`orders-service/auth.py` y `database.py`)
* **Cifrado de contraseñas:** Algoritmo `bcrypt` con `passlib.context.CryptContext`.
* **Firma de Tokens:** JSON Web Tokens (JWT) usando `python-jose`, algoritmo `HS256`, clave secreta configurable y tiempo de expiración unificado a **60 minutos**.
* **Jerarquía de Roles (RBAC):**
  * `user` (Nivel 1): Usuario regular. Puede ver y crear únicamente sus propias órdenes y perfil.
  * `admin` (Nivel 2): Administrador. Puede gestionar órdenes y acceder a `/admin` o `/admin/panel`.
  * `superadmin` (Nivel 3): Administrador con permisos totales sobre el sistema.
* **Manejo de Errores Estándar:**
  * `401 Unauthorized`: Token inválido, expirado o credenciales incorrectas.
  * `403 Forbidden`: Nivel de rol insuficiente para la ruta solicitada.
  * `400 Bad Request`: Email duplicado en el registro.

### 2. Endpoints de Autenticación
| Método | Endpoint | Acceso | Descripción |
| :--- | :--- | :--- | :--- |
| `POST` | `/auth/register` | Público | Registra usuario con password hasheada en PostgreSQL |
| `POST` | `/auth/login` | Público (OAuth2) | Valida credenciales y emite Token JWT (`access_token`) |
| `GET` | `/users/me` | Autenticado | Retorna el perfil del usuario autenticado vía `Bearer Token` |
| `GET` | `/admin` | `admin` / `superadmin` | Ruta protegida RBAC (Retorna 403 para rol `user`) |
| `GET` | `/admin/panel` | `admin` / `superadmin` | Panel de control administrativo detallado |
| `GET` | `/orders` | Autenticado | Filtro por usuario (usuarios ven solo las suyas; admin ve todas) |
| `POST` | `/orders` | Autenticado | Crea orden vinculada automáticamente al email del JWT |

### 3. Suite Automatizada de Pruebas
Para ejecutar las pruebas completas del Taller 4 en cualquier momento:
```bash
python test_taller4_auth.py
```
Valida de extremo a extremo:
1. Creación de usuarios con roles jerárquicos.
2. Login y obtención del JWT (60 minutos de expiración UTC).
3. Rechazo de credenciales incorrectas (401).
4. Consulta del perfil autenticado (`/users/me`).
5. Restricción 403 Forbidden a usuarios normales en `/admin` y `/admin/panel`.
6. Autorización 200 OK a usuarios administradores.
7. Rechazo de tokens manipulados/falsos (401).

---

## 🛡️ Taller 5: Resiliencia en FastAPI (LAB 11: Rate Limiting + Circuit Breaker + Retry)

Implementación de patrones de estabilidad y tolerancia a fallos en `orders-service`:

### 1. Componentes Clave (`orders-service/middleware.py`)
* **Rate Limiter (Ventana Deslizante):**
  * Controla hasta **100 solicitudes por minuto por cada IP**.
  * Al superar el umbral, devuelve de inmediato un código HTTP **`429 Too Many Requests`** con cabecera `Retry-After: 60`.
* **Circuit Breaker:**
  * Protege las llamadas hacia `catalog-service`.
  * Estados:
    * `CLOSED`: Operación normal.
    * `OPEN`: Se activa tras **5 fallos consecutivos**, bloqueando llamadas de inmediato con **`503 Service Unavailable`** para no sobrecargar el servicio caído.
    * `HALF_OPEN`: Tras **60 segundos de recuperación**, permite una prueba para verificar si el servicio externo se recuperó.
* **Retry with Exponential Backoff:**
  * Reintenta llamadas transitorias hasta **3 veces** esperando progresivamente: `1s`, `2s`, etc.

### 2. Endpoints y Monitoreo de Resiliencia
| Método | Endpoint | Descripción |
| :--- | :--- | :--- |
| `GET` | `/resilience/status` | Monitorea en tiempo real el estado del Circuit Breaker (`closed`, `open`, `half_open`, fallos) y métricas de IPs del Rate Limiter |
| `POST` | `/orders` | Protegido con `call_catalog_with_breaker` y `retry_with_backoff` al consultar disponibilidad |

### 3. Suite Automatizada de Pruebas
Para ejecutar las pruebas completas del Taller 5 en cualquier momento:
```bash
python test_taller5_resilience.py
```

---

## 🤖 Taller 6: APIs de Inteligencia Artificial (LAB 12: Integración OpenAI GPT-4o-mini)

Microservicio inteligente de recomendaciones, marketing automático y analítica predictiva en `ai_service`:

### 1. Componentes Clave (`ai_service/openai_client.py`)
* **Cliente Asíncrono (`AsyncOpenAI`):** Maneja llamadas no bloqueantes hacia los modelos de OpenAI para alto rendimiento.
* **1. Recomendación Inteligente (`recommend_space`):**
  * Analiza las necesidades expresadas en lenguaje natural por el usuario (personas, presupuesto, horas, requerimientos) y los espacios disponibles.
  * Devuelve una respuesta JSON estructurada con: `recommended_space_id`, `confidence`, `reasoning`, `alternatives` y `tips`.
* **2. Generación de Descripciones Comerciales (`generate_space_description`):**
  * Redacta automáticamente descripciones persuasivas y profesionales (< 100 palabras) para publicar espacios en el catálogo.
* **3. Análisis de Patrones de Uso (`analyze_booking_pattern`):**
  * Procesa historiales de reservas y detecta horas pico (`peak_hours`), espacios subutilizados (`underutilized_spaces`), recomendaciones comerciales y predicción de demanda.

### 2. Endpoints de la API (`ai_service/main.py` - Puerto 8004)
| Método | Endpoint | Descripción |
| :--- | :--- | :--- |
| `POST` | `/ai/recommend` | Recibe preferencias y espacios disponibles; retorna la recomendación en JSON |
| `POST` | `/ai/describe` | Recibe datos básicos de un espacio; genera su descripción comercial atractiva |
| `POST` | `/ai/analyze` | Recibe historial de reservas; retorna horas pico y sugerencias de negocio |
| `GET` | `/health` | Estado del microservicio y verificación de API Key de OpenAI |

### 3. Suite de Pruebas Automatizada
Para ejecutar las pruebas completas del Taller 6:
```bash
python test_ai.py
```
*(Funciona tanto con tu clave de OpenAI en el archivo `.env` como en modo autónomo de validación).*

---

## ☁️ Taller 7: Azure Cognitive Services & Endpoints Integrados de IA (LAB 13 & LAB 14)

Integración de procesamiento de lenguaje natural avanzado con **Microsoft Azure AI Language** y unificación arquitectónica mediante FastAPI y AWS Lambda:

### 1. Componentes Clave (`ai_service/azure_client.py`)
* **Cliente Azure Text Analytics (`TextAnalyticsClient`):** Conexión segura usando `AzureKeyCredential` con variables `AZURE_ENDPOINT` y `AZURE_KEY`.
* **1. Análisis de Sentimientos con Minería de Opiniones (`analyze_sentiment`):**
  * Habilita `show_opinion_mining=True` e idioma en español (`language="es"`).
  * Retorna el sentimiento general (`positive`, `negative`, `mixed`, `neutral`) y puntuaciones de confianza (`positive`, `neutral`, `negative`).
* **2. Extracción de Aspectos (`extract_aspects`):**
  * Recorre oraciones y `mined_opinions` para desglosar el target (p. ej. *conexión a internet*, *sillas*, *atención*), su sentimiento específico y las valoraciones textuales asociadas (*excelente*, *incómodas*, *demasiado lenta*).
* **3. Extracción de Frases Clave (`extract_key_phrases`):**
  * Detecta los conceptos y términos más relevantes del comentario del usuario.
* **4. Detección de Idioma (`detect_language`):**
  * Identifica el idioma original del texto (p. ej. *Spanish*).
* **5. Motor de Resiliencia / Fallback Inteligente:**
  * Si no hay credenciales activas o hay problemas de conectividad con Azure, un motor heurístico de contingencia garantiza la continuidad operativa y ejecución exitosa de pruebas y frontend.

### 2. Endpoints Unificados en FastAPI (`ai_service/main.py` - LAB 14)
| Método | Endpoint | Responsable | Descripción |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Monitoreo | Verifica salud del microservicio: `{"status": "healthy", "service": "ai", "version": "1.0.0"}` |
| `POST` | `/ai/recommend` | OpenAI | Recomendación inteligente de espacios según presupuesto y necesidades |
| `POST` | `/ai/analyze-feedback` | Azure AI | Análisis de sentimientos, minería de opiniones y frases clave de reseñas |
| `POST` | `/ai/generate-description` | OpenAI | Generación automática de descripciones comerciales de espacios |
| `POST` | `/ai/analyze` | OpenAI | Análisis predictivo de patrones de uso y ocupación |

*Nota arquitectónica:* El endpoint `/ai/analyze-feedback` se implementó como función síncrona `def` para que FastAPI lo ejecute en su threadpool optimizado, evitando el bloqueo del event loop principal.

### 3. Integración Serverless AWS Lambda (`ai_service/lambda_function.py`)
Permite desplegar la función de análisis de sentimientos directamente en **AWS Lambda (`AI Svc Lambda`)**, recibiendo eventos HTTP de API Gateway y procesándolos con Azure AI Language.

### 4. Interfaz Web Interactiva (Frontend UI Pro)
El frontend web (accesible en `http://localhost:8004/` o `http://localhost:8004/ui`) incluye la pestaña interactiva **"4. Análisis de Sentimientos (Azure AI)"**:
* Selector de reseñas predeterminadas (comentario mixto del LAB 13, cliente feliz, queja).
* Indicador visual de sentimiento con badge y emoji.
* Barras de porcentaje de confianza (Positivo %, Neutral %, Negativo %).
* Tarjetas dinámicas de aspectos identificados con iconos de pulgar arriba/abajo y valoraciones.
* Nube de chips de frases clave y badge de idioma detectado.
* Visor JSON interactivo de la respuesta cruda de la API.

### 5. Suites de Pruebas Automatizadas
Para verificar el funcionamiento de los laboratorios 13 y 14:
```bash
# Prueba unitaria de Azure Text Analytics (LAB 13)
python test_azure.py

# Verificación de endpoints FastAPI integrados (LAB 14)
python test_ai_endpoints.py
```


