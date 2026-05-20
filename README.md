# FinTrack

Plataforma de gestión financiera personal con soporte multi-cliente y doble moneda (CRC / USD).

**Stack:** Nuxt 3 (Vue 3 + TypeScript) · FastAPI (Python) · PostgreSQL · Alembic · Chart.js

---

## Inicio rápido

### 1. Base de datos (Docker)

```bash
docker-compose up -d db
```

### 2. Backend

```bash
cd backend

# Instalar dependencias
pip install -r requirements.txt

# Ejecutar migraciones
alembic upgrade head

# Importar datos de Carolina (usuario de prueba)
python scripts/seed_carolina.py

# Iniciar servidor
uvicorn main:app --reload --port 8000
```

Documentación de la API disponible en: http://localhost:8000/docs

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Accede en: http://localhost:3000

---

## Credenciales de prueba

| Rol     | Email                 | Contraseña    |
|---------|-----------------------|---------------|
| Asesor  | asesor@fintrack.com   | FinTrack2026! |
| Cliente | carolina@fintrack.com | Carolina2026! |

---

## Estructura del proyecto

```
FinTrack/
├── frontend/          # Nuxt 3 app (Puerto 3000)
├── backend/           # FastAPI app (Puerto 8000)
│   ├── app/
│   │   ├── models/    # ORM SQLAlchemy
│   │   ├── routers/   # Endpoints FastAPI
│   │   ├── schemas/   # Pydantic schemas
│   │   └── services/  # Lógica de negocio e importación Excel
│   ├── alembic/       # Migraciones de base de datos
│   ├── scripts/       # Seed de datos
│   └── tests/         # Suite de tests (pytest)
└── docker-compose.yml # PostgreSQL
```

---

## Módulos implementados

### Frontend

| Módulo | Ruta | Descripción |
|---|---|---|
| Login | `/login` | Autenticación JWT con roles ASESOR / CLIENTE |
| Dashboard | `/dashboard` | Resumen mensual con gráfica presupuestado vs ejecutado |
| Presupuesto | `/presupuesto` | Lista de años disponibles por cliente |
| Presupuesto anual | `/presupuesto/[anio]` | Tabla por categorías con filtro de mes, celdas editables y registro de transacciones |
| Ahorros | `/ahorros` | Bolsillos de ahorro con saldo actual |
| Ledger | `/ahorros/[id]` | Historial de movimientos con filtros de fecha y paginación |
| Préstamos | `/prestamos` | CRUD de préstamos con progreso de cuotas |
| Metas | `/metas` | Metas financieras vinculables a bolsillos o rubros de presupuesto |
| Diagnóstico | `/diagnostico` | Formulario de perfil financiero del cliente |
| Recomendaciones | `/recomendaciones` | Historial de recomendaciones del asesor |
| Predicción IA | `/prediccion` | Forecast del siguiente mes con indicadores de confianza y tendencia |
| Admin clientes | `/admin/clientes` | Panel multi-cliente exclusivo para asesores |

### Backend — Endpoints principales

```
POST   /auth/login
GET    /auth/me
GET    /auth/me/cliente

GET    /clientes
POST   /clientes
GET    /clientes/{id}
PUT    /clientes/{id}

GET    /presupuesto/{cliente_id}/lista
GET    /presupuesto/{cliente_id}/{anio}
PUT    /presupuesto/{cliente_id}/{anio}
PATCH  /presupuesto/ejecucion/{rubro_id}/{mes}
PATCH  /presupuesto/presupuestado/{rubro_id}/{mes}
POST   /presupuesto/categoria/{cat_id}/rubro
DELETE /presupuesto/rubro/{rubro_id}
POST   /presupuesto/movimiento
GET    /presupuesto/{cliente_id}/{anio}/movimientos
PATCH  /presupuesto/movimiento/{id}
DELETE /presupuesto/movimiento/{id}
GET    /presupuesto/{cliente_id}/{anio}/resumen

GET    /ahorros/{cliente_id}
POST   /ahorros/{cliente_id}
GET    /ahorros/bolsillo/{id}/movimientos
POST   /ahorros/bolsillo/{id}/movimientos
DELETE /ahorros/movimiento/{id}

GET    /prestamos/{cliente_id}
POST   /prestamos/{cliente_id}
PUT    /prestamos/{id}
DELETE /prestamos/{id}

GET    /metas/{cliente_id}
POST   /metas/{cliente_id}
PUT    /metas/{id}
DELETE /metas/{id}

GET    /diagnostico/{cliente_id}
PUT    /diagnostico/{cliente_id}
GET    /recomendaciones/{cliente_id}
POST   /recomendaciones/{cliente_id}

GET    /prediccion/{cliente_id}?anio=&mes=

POST   /importar/excel
```

---

## Predicción IA

El módulo de predicción usa un algoritmo de tres niveles basado en el histórico de ejecución del presupuesto:

| Puntos de datos | Algoritmo | Confianza |
|---|---|---|
| < 4 | Promedio ponderado exponencial | BAJA |
| 4 – 7 | Promedio ponderado exponencial | MEDIA |
| 8 – 11 | Holt-Winters Exponential Smoothing | MEDIA |
| ≥ 12 | Holt-Winters Exponential Smoothing | ALTA |

Cada predicción incluye intervalo de confianza (95%) y tendencia (ALZA / BAJA / ESTABLE).

---

## Tests

```bash
cd backend

# Crear base de datos de test (solo la primera vez)
# Requiere que PostgreSQL esté corriendo
python -c "
import psycopg2
conn = psycopg2.connect('postgresql://fintrack:fintrack123@localhost:5432/postgres')
conn.autocommit = True
conn.cursor().execute('CREATE DATABASE fintrack_test OWNER fintrack')
"

# Ejecutar tests
python -m pytest tests/ -v

# Con reporte de coverage
python -m pytest tests/ --cov=app --cov-report=term-missing
```

**Resultados:** 151 tests · 82% coverage · 0 fallos

Los tests usan rollback por transacción para aislamiento completo sin necesidad de truncar tablas entre tests.

---

## Variables de entorno

Crear `backend/.env` basándose en `backend/.env.example`:

```env
DATABASE_URL=postgresql://fintrack:fintrack123@localhost:5432/fintrack
JWT_SECRET=fintrack-dev-secret-2026-cambiar-en-produccion
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=1440
CORS_ORIGINS=http://localhost:3000
```
