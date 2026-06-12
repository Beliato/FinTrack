# FinTrack

![CI](https://github.com/Beliato/FinTrack/actions/workflows/ci.yml/badge.svg)

Plataforma de gestión financiera personal orientada a asesores financieros y sus clientes. Soporta múltiples clientes, doble moneda (CRC / USD), análisis con IA y reportes en PDF.

**Stack:** Nuxt 3 · FastAPI · PostgreSQL · SQLAlchemy · Alembic · Chart.js · DeepSeek AI

---

## Inicio rápido

### Requisitos previos

- Python 3.13+
- Node.js 22+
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
│   ├── types/api.ts           # Tipos TypeScript sincronizados con el backend
│   └── tests/                 # Suite vitest
│
├── backend/                   # FastAPI (Python 3.13)
│   ├── app/
│   │   ├── routers/           # Endpoints por módulo
│   │   ├── models/            # ORM SQLAlchemy
│   │   ├── schemas/           # Pydantic (validación y serialización)
│   │   ├── services/          # Lógica de negocio (presupuesto, predicción, cierre, IA, Excel)
│   │   └── core/              # Config, JWT, base de datos, dependencias
│   ├── alembic/               # Migraciones
│   ├── scripts/               # Seed de datos de prueba
│   └── tests/                 # Suite pytest
│
├── .github/workflows/ci.yml   # CI: pytest + typecheck + vitest
└── docker-compose.yml         # PostgreSQL
```

---

## Módulos

### Autenticación y roles

- Roles **ASESOR**, **CLIENTE** e **INDEPENDIENTE** (usuario autogestionado, sin asesor) con permisos separados
- Registro de usuarios independientes y recuperación de contraseña por email (forgot/reset password con tokens de un solo uso)
- JWT en cookie `ft_token` (24 h de vigencia)
- Rate limiting en todos los endpoints de autenticación
- Middleware Nuxt protege todas las rutas excepto las públicas
- Perfil editable: nombre, email, contraseña, moneda preferida, recurrencias personalizadas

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
- **Multimoneda por movimiento**: cada movimiento puede registrarse en CRC o USD con su tipo de cambio; el ejecutado se calcula convirtiendo por fila
- **Movimientos recurrentes**: frecuencias estándar (quincenal, mensual, etc.) o personalizadas, reaplicables al mes siguiente con un clic
- **Depositar a / pagar desde un ahorro** directamente desde el presupuesto (los gastos cubiertos por ahorro no duplican el ejecutado)
- **Cierre de mes**: indica déficit/superávit del mes, resalta rubros sobregirados y propone el presupuesto del mes siguiente usando la predicción; el usuario acepta, edita o rechaza cada ajuste por partida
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
- **Generar nuevo mes**: desde la predicción se abre el flujo de cierre para aplicar los valores proyectados al presupuesto del mes siguiente

### Situación financiera

- Patrimonio neto = total ahorros − total deudas (conversión CRC/USD con TC en vivo)
- Desglose de bolsillos y préstamos por moneda

### Gestión multi-cliente (solo ASESOR)

- Lista de todos los clientes asignados
- Crear nuevo cliente con credenciales de acceso
- Editar datos del cliente (nombre, país, celular, Instagram)
- Resetear contraseña de cualquier cliente
- Seleccionar cliente activo para operar en su nombre

### Importación Excel

- Endpoint `POST /importar/excel` que parsea un archivo `.xlsx` con el formato de asesoría financiera
- Importa: diagnóstico, recomendaciones, presupuesto 2025/2026, ahorros, préstamos y metas

---

## API

La referencia completa y siempre actualizada está en Swagger: http://localhost:8000/docs (requiere `DEBUG=true`).

Resumen por router:

| Router | Prefijo | Funcionalidad |
|---|---|---|
| auth | `/auth` | Login, registro, forgot/reset password, perfil, recurrencias custom |
| clientes | `/clientes` | CRUD de clientes del asesor, reset de contraseña |
| presupuesto | `/presupuesto` | Presupuestos, rubros, ejecución, movimientos, recurrentes, alertas, tendencia, CSV, depósitos/pagos con ahorro |
| cierre | `/cierre` | Análisis de cierre de mes y aplicación de ajustes al mes siguiente |
| ahorros | `/ahorros` | Bolsillos y movimientos de ahorro |
| prestamos | `/prestamos` | CRUD de préstamos |
| metas | `/metas` | CRUD de metas financieras |
| diagnostico | `/diagnostico`, `/recomendaciones` | Diagnóstico financiero y recomendaciones |
| prediccion | `/prediccion` | Forecast por rubro/categoría |
| ia | `/ia` | Análisis narrativo y borrador de recomendación |
| configuracion | `/configuracion` | Tipo de cambio CRC/USD |
| importar | `/importar` | Importación desde Excel |

---

## Variables de entorno

`backend/.env`:
```env
DATABASE_URL=postgresql://fintrack:fintrack123@localhost:5432/fintrack
# Generar con: python -c "import secrets; print(secrets.token_hex(32))"
# En producción (DEBUG=false) se exige un valor no trivial de 32+ caracteres.
JWT_SECRET=<token-de-64-hex-generado>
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

### Backend (pytest)

Los tests usan una base de datos dedicada `fintrack_test` (crearla una sola vez):

```bash
docker exec fintrack_db psql -U fintrack -c "CREATE DATABASE fintrack_test"

cd backend
python -m pytest tests/ -v
python -m pytest tests/ --cov=app --cov-report=term-missing
```

Aislamiento por transacción (SAVEPOINT) — sin truncar tablas entre tests.

### Frontend (vitest + typecheck)

```bash
cd frontend
npm test                # suite vitest
npm run typecheck       # nuxi typecheck (vue-tsc), debe quedar en 0 errores
```

### CI

Cada PR y push a `main` ejecuta automáticamente pytest (contra Postgres 16), typecheck y vitest vía GitHub Actions ([ci.yml](.github/workflows/ci.yml)).

---

## Convenciones

- **Commits**: [Conventional Commits](https://www.conventionalcommits.org/) — `feat:`, `fix:`, `chore:`, `refactor:`, `test:`, `docs:`, `ci:`, `perf:`; scope opcional (`fix(auth): ...`) y `!` para breaking changes.
- **Ramas**: trabajar en `feature/<nombre>` o `fix/<nombre>` y abrir PR hacia `main`.
- **Calidad**: la suite de pytest y el typecheck del frontend deben quedar en verde antes de mergear (el CI lo verifica).
