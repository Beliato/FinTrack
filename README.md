# FinTrack

Plataforma de gestión financiera personal orientada a asesores financieros y sus clientes. Soporta múltiples clientes, doble moneda (CRC / USD), análisis con IA y reportes en PDF.

**Stack:** Nuxt 3 · FastAPI · PostgreSQL · SQLAlchemy · Alembic · Chart.js · DeepSeek AI

---

## Inicio rápido

### Requisitos previos

- Python 3.12+
- Node.js 20+
- Docker (para PostgreSQL)

### 1. Base de datos

```bash
docker-compose up -d db
```

### 2. Backend

```bash
cd backend

# Variables de entorno
cp .env.example .env          # editar DATABASE_URL, JWT_SECRET, DEEPSEEK_API_KEY, CORS_ORIGINS

# Dependencias
pip install -r requirements.txt

# Migraciones
python -m alembic upgrade head

# Datos de prueba (usuario asesor + cliente Carolina Vargas)
python scripts/seed_carolina.py

# Servidor (puerto 8000)
uvicorn main:app --reload --port 8000
```

Documentación Swagger: http://localhost:8000/docs

### 3. Frontend

```bash
cd frontend
npm install
npm run dev        # http://localhost:3000
```

---

## Credenciales de prueba

| Rol     | Email                   | Contraseña      |
|---------|-------------------------|-----------------|
| Asesor  | `asesor@fintrack.com`   | `FinTrack2026!` |
| Cliente | `carolina@fintrack.com` | `Carolina2026!` |

---

## Arquitectura

```
FinTrack/
├── frontend/                  # Nuxt 3 (TypeScript)
│   ├── pages/                 # Rutas de la aplicación
│   ├── components/            # Componentes Vue reutilizables
│   ├── composables/           # Lógica reutilizable (useApi, useCurrency, etc.)
│   ├── stores/                # Estado global Pinia (auth, cliente)
│   └── types/api.ts           # Tipos TypeScript sincronizados con el backend
│
├── backend/                   # FastAPI (Python 3.12)
│   ├── app/
│   │   ├── routers/           # Endpoints por módulo
│   │   ├── models/            # ORM SQLAlchemy
│   │   ├── schemas/           # Pydantic (validación y serialización)
│   │   ├── services/          # Lógica de negocio (presupuesto, IA, Excel)
│   │   └── core/              # Config, JWT, base de datos, dependencias
│   ├── alembic/               # Migraciones
│   ├── scripts/               # Seed de datos de prueba
│   └── tests/                 # Suite pytest (151 tests, 82% coverage)
│
└── docker-compose.yml         # PostgreSQL
```

---

## Módulos

### Autenticación y roles

- Roles **ASESOR** y **CLIENTE** con permisos separados
- JWT en cookie `ft_token` (24 h de vigencia)
- Middleware Nuxt protege todas las rutas excepto `/login`
- Perfil editable: nombre, email, contraseña, moneda preferida

### Dashboard

- Resumen mensual: ingresos, ahorros, gastos y estado (superávit / déficit / equilibrio)
- Gráfica de barras: presupuestado vs ejecutado por mes (año completo)
- **Alertas automáticas**: categorías que superaron el 80% o 100% del presupuesto
- **Tipo de cambio en tiempo real** CRC/USD desde la API de Hacienda (caché 1 hora)
- **Análisis narrativo IA** vía DeepSeek — resumen conversacional del mes
- **Reporte mensual PDF** con cards de resumen, análisis IA y tabla de categorías
- **Reporte anual PDF** con totales del año y tabla de los 12 meses

### Presupuesto

- Tabla anual por categorías con 12 columnas de meses + total del año
- Celdas editables de ejecución con colores de desvío:
  - 🟢 Verde: 0–115% del presupuesto
  - 🟡 Amarillo: >115% hasta 125%
  - 🔴 Rojo: >125%
- Registro de movimientos/transacciones por mes con tipos GASTO / INGRESO
- **Movimientos recurrentes**: marcar un movimiento y reaplicarlo al mes siguiente con un clic
- **Exportación CSV** de movimientos con filtros de mes
- Crear rubros personalizados dentro de cada categoría
- Crear desde plantilla (estructura típica costarricense preconfigurada)
- Gráfico donut de distribución de gastos por categoría (por mes)
- **Filtro por estado** (superávit / déficit / equilibrio) para navegar entre meses

### Tendencia histórica

- Gráfica de barras agrupadas: gasto ejecutado por categoría para los 12 meses
- Selector de categorías activas (activa automáticamente el top 5 por gasto)
- Tabla de desglose con colores de desvío por mes y totales anuales

### Ahorros

- Bolsillos de ahorro en CRC o USD con saldo calculado desde movimientos
- Ledger completo con paginación y filtros por fecha
- Registro de depósitos y retiros con descripción

### Préstamos

- CRUD de préstamos con tasa de interés, cuota mensual y progreso de cuotas
- **Tabla de amortización** con cuota a cuota: capital, intereses y saldo
- Gráfica de línea del saldo decreciente a lo largo del tiempo
- Total de intereses a pagar calculado automáticamente

### Metas financieras

- Metas con plazo (CORTO / MEDIANO / LARGO) y año objetivo
- Seguimiento por bolsillo de ahorro o por rubro del presupuesto
- Tipos: ahorro directo o cancelación de crédito
- Barra de progreso con porcentaje alcanzado

### Diagnóstico y recomendaciones

- Formulario de diagnóstico financiero del cliente (método, sentimiento, objetivos)
- Historial de recomendaciones del asesor con fecha
- **Borrador de recomendación con IA**: DeepSeek genera un texto basado en el contexto financiero actual

### Predicción IA

- Forecast del siguiente mes por categoría usando histórico de ejecución
- Algoritmo adaptativo según cantidad de datos disponibles:

| Datos disponibles | Algoritmo | Confianza |
|---|---|---|
| < 4 meses | Promedio ponderado exponencial | BAJA |
| 4–7 meses | Promedio ponderado exponencial | MEDIA |
| 8–11 meses | Holt-Winters Exponential Smoothing | MEDIA |
| ≥ 12 meses | Holt-Winters Exponential Smoothing | ALTA |

- Indicadores de tendencia por categoría (ALZA / BAJA / ESTABLE) con intervalo de confianza al 95%

### Situación financiera

- Patrimonio neto = total ahorros − total deudas (conversión CRC/USD con TC en vivo)
- Desglose de bolsillos y préstamos por moneda

### Gestión multi-cliente (solo ASESOR)

- Lista de todos los clientes asignados
- Crear nuevo cliente con credenciales de acceso
- Editar datos del cliente (nombre, país, celular, Instagram)
- Resetear contraseña de cualquier cliente
- Seleccionar cliente activo para operar en su nombre

### Perfil de usuario

- Cambiar nombre, email y moneda preferida
- Cambiar contraseña con verificación de la actual

### Importación Excel

- Endpoint `POST /importar/excel` que parsea un archivo `.xlsx` con el formato de asesoría financiera
- Importa: diagnóstico, recomendaciones, presupuesto 2025/2026, ahorros, préstamos y metas

---

## API — Endpoints completos

### Auth
```
POST   /auth/login
GET    /auth/me
PATCH  /auth/me
GET    /auth/me/cliente
```

### Clientes
```
GET    /clientes
POST   /clientes
GET    /clientes/{id}
PUT    /clientes/{id}
PATCH  /clientes/{id}/reset-password
```

### Presupuesto
```
GET    /presupuesto/{cliente_id}/lista
GET    /presupuesto/{cliente_id}/{anio}
PUT    /presupuesto/{cliente_id}/{anio}
POST   /presupuesto/{cliente_id}/{anio}/desde-plantilla
PATCH  /presupuesto/ejecucion/{rubro_id}/{mes}
PATCH  /presupuesto/presupuestado/{rubro_id}/{mes}
POST   /presupuesto/categoria/{cat_id}/rubro
DELETE /presupuesto/rubro/{rubro_id}
POST   /presupuesto/movimiento
GET    /presupuesto/{cliente_id}/{anio}/movimientos
GET    /presupuesto/{cliente_id}/{anio}/movimientos/csv
PATCH  /presupuesto/movimiento/{id}
DELETE /presupuesto/movimiento/{id}
POST   /presupuesto/{cliente_id}/{anio}/{mes}/aplicar-recurrentes
GET    /presupuesto/{cliente_id}/{anio}/{mes}/alertas
GET    /presupuesto/{cliente_id}/{anio}/tendencia
GET    /presupuesto/{cliente_id}/{anio}/resumen
```

### Ahorros
```
GET    /ahorros/{cliente_id}
POST   /ahorros/{cliente_id}
GET    /ahorros/bolsillo/{id}/movimientos
POST   /ahorros/bolsillo/{id}/movimientos
DELETE /ahorros/movimiento/{id}
```

### Préstamos
```
GET    /prestamos/{cliente_id}
POST   /prestamos/{cliente_id}
PUT    /prestamos/{id}
DELETE /prestamos/{id}
```

### Metas
```
GET    /metas/{cliente_id}
POST   /metas/{cliente_id}
PUT    /metas/{id}
DELETE /metas/{id}
```

### Diagnóstico y recomendaciones
```
GET    /diagnostico/{cliente_id}
PUT    /diagnostico/{cliente_id}
GET    /recomendaciones/{cliente_id}
POST   /recomendaciones/{cliente_id}
```

### IA
```
POST   /ia/{cliente_id}/{anio}/{mes}/analisis-narrativo
POST   /ia/{cliente_id}/borrador-recomendacion
```

### Predicción
```
GET    /prediccion/{cliente_id}?anio={anio}&mes={mes}
```

### Configuración
```
GET    /configuracion/tipo-cambio
```

### Importación
```
POST   /importar/excel
```

---

## Variables de entorno

`backend/.env`:
```env
DATABASE_URL=postgresql://fintrack:fintrack123@localhost:5432/fintrack
JWT_SECRET=cambiar-en-produccion
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=1440
CORS_ORIGINS=http://localhost:3000
DEEPSEEK_API_KEY=sk-...
DEBUG=true
```

`frontend/.env`:
```env
NUXT_PUBLIC_API_BASE=http://localhost:8000
```

---

## Tests

```bash
cd backend
python -m pytest tests/ -v
python -m pytest tests/ --cov=app --cov-report=term-missing
```

**151 tests · 82% coverage · 0 fallos**

Aislamiento por transacción — sin truncar tablas entre tests.
