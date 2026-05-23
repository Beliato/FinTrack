# FinTrack — Backend

API REST construida con FastAPI (Python 3.12), SQLAlchemy y PostgreSQL.

---

## Stack

| Tecnología | Uso |
|---|---|
| **FastAPI** | Framework web async con validación automática |
| **SQLAlchemy 2** | ORM con `Mapped` / `mapped_column` |
| **Alembic** | Migraciones de base de datos |
| **Pydantic v2** | Schemas de validación y serialización |
| **PyJWT** | Autenticación JWT |
| **bcrypt** | Hash de contraseñas |
| **httpx** | Cliente HTTP async (tipo de cambio BCCR) |
| **openai** | Cliente DeepSeek (API compatible OpenAI) |
| **slowapi** | Rate limiting por IP |
| **pytest** | Suite de tests (151 tests, 82% coverage) |

---

## Estructura

```
backend/
├── main.py                    # App FastAPI, CORS, routers
├── requirements.txt
├── .env                       # Variables de entorno (no en git)
├── .env.example
│
├── app/
│   ├── core/
│   │   ├── config.py          # Settings desde .env
│   │   ├── database.py        # Engine + SessionLocal
│   │   ├── deps.py            # Dependencias: get_current_user, require_asesor, check_acceso_cliente
│   │   └── security.py        # JWT (crear/verificar) + bcrypt
│   │
│   ├── models/                # ORM SQLAlchemy
│   │   ├── usuario.py         # Usuario (roles: ASESOR, CLIENTE)
│   │   ├── cliente.py         # Perfil de cliente (vinculado a usuario)
│   │   ├── presupuesto.py     # Presupuesto, CategoriaPresupuesto, RubroPresupuesto,
│   │   │                      # ValorMensual, MovimientoPresupuesto
│   │   ├── ahorro.py          # BolsilloAhorro, MovimientoAhorro
│   │   ├── prestamo.py        # Prestamo
│   │   ├── meta.py            # Meta
│   │   └── diagnostico.py     # Diagnostico, Recomendacion
│   │
│   ├── schemas/               # Pydantic v2
│   │   ├── usuario.py         # UsuarioOut, LoginRequest, TokenResponse, UsuarioUpdateMe
│   │   ├── cliente.py         # ClienteCreate, ClienteOut, ClienteResumen, ClienteUpdate
│   │   ├── presupuesto.py     # PresupuestoOut, RubroOut, ValorMensualUpdate,
│   │   │                      # MovimientoCreate/Out/Update, ResumenMensual, ResumenAnual
│   │   ├── ahorro.py          # BolsilloCreate/Out, MovimientoCreate/Out, LedgerOut
│   │   ├── prestamo.py        # PrestamoCreate/Out/Update
│   │   ├── meta.py            # MetaCreate/Out/Update
│   │   └── diagnostico.py     # DiagnosticoBase/Out, RecomendacionCreate/Out
│   │
│   ├── routers/               # APIRouter por módulo
│   │   ├── auth.py            # login, /me, /me/cliente
│   │   ├── clientes.py        # CRUD + reset-password
│   │   ├── presupuesto.py     # CRUD, ejecución, movimientos, CSV, recurrentes,
│   │   │                      # alertas, tendencia, resumen
│   │   ├── ahorros.py         # Bolsillos + movimientos
│   │   ├── prestamos.py       # CRUD préstamos
│   │   ├── metas.py           # CRUD metas
│   │   ├── diagnostico.py     # Diagnóstico + recomendaciones
│   │   ├── ia.py              # Análisis narrativo + borrador recomendación (DeepSeek)
│   │   ├── prediccion.py      # Forecast Holt-Winters / promedio ponderado
│   │   ├── importar.py        # Importación de Excel (.xlsx)
│   │   └── configuracion.py   # Tipo de cambio CRC/USD (Hacienda API)
│   │
│   └── services/
│       ├── presupuesto_service.py  # calcular_resumen_mes, calcular_resumen_anual, PLANTILLA
│       ├── llm_service.py          # Integración DeepSeek
│       └── excel_import.py         # Parser del .xlsx de asesoría financiera
│
├── alembic/
│   └── versions/              # Migraciones generadas
│
├── scripts/
│   └── seed_carolina.py       # Carga datos de prueba desde Excel
│
└── tests/
    ├── conftest.py             # Fixtures: engine, session, client, usuarios seed
    ├── test_auth.py
    ├── test_clientes.py
    ├── test_presupuesto.py
    ├── test_ahorros.py
    ├── test_prestamos.py
    ├── test_metas.py
    └── test_diagnostico.py
```

---

## Variables de entorno

```env
# Base de datos
DATABASE_URL=postgresql://fintrack:fintrack123@localhost:5432/fintrack

# JWT
JWT_SECRET=cambiar-en-produccion-minimo-32-chars
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=1440

# CORS (separar múltiples orígenes con coma)
CORS_ORIGINS=http://localhost:3000

# IA (DeepSeek)
DEEPSEEK_API_KEY=sk-...

# Modo debug (habilita /docs y /redoc)
DEBUG=true
```

---

## Comandos frecuentes

```bash
# Levantar servidor
uvicorn main:app --reload --port 8000

# Migraciones
python -m alembic upgrade head
python -m alembic revision --autogenerate -m "descripcion"
python -m alembic downgrade -1

# Seed de datos
python scripts/seed_carolina.py

# Tests
python -m pytest tests/ -v
python -m pytest tests/ --cov=app --cov-report=term-missing

# Tests de un módulo específico
python -m pytest tests/test_presupuesto.py -v
```

---

## Modelo de datos

### Usuarios y clientes
```
usuarios          id, email, hashed_password, nombre, rol, moneda_preferida
clientes          id, usuario_id → usuarios, asesor_id → usuarios, pais, celular, instagram
diagnosticos      id, cliente_id, metodo_financiero, sentimiento, objetivo_asesoria, ...
recomendaciones   id, cliente_id, asesor_id, contenido, created_at
```

### Presupuesto
```
presupuestos               id, cliente_id, anio, moneda
categorias_presupuesto     id, presupuesto_id, nombre (enum), orden
rubros_presupuesto         id, categoria_id, nombre, orden
valores_mensuales          id, rubro_id, mes (1-12), presupuestado, ejecutado
movimientos_presupuesto    id, rubro_id, mes, tipo (GASTO|INGRESO), monto, descripcion,
                           fecha, recurrente
```

### Ahorros
```
bolsillos_ahorro     id, cliente_id, nombre, moneda
movimientos_ahorro   id, bolsillo_id, fecha, monto (+depósito / -retiro), descripcion
```

### Préstamos y metas
```
prestamos   id, cliente_id, nombre, saldo_actual, tasa_interes, cuota_mensual,
            cuotas_pagadas, cuotas_totales, moneda
metas       id, cliente_id, nombre, anio_objetivo, valor_objetivo, moneda, plazo,
            tipo_seguimiento, en_progreso, bolsillo_id (nullable), rubro_id (nullable)
```

---

## Seguridad

- **Rate limiting**: 10 requests/minuto en `/auth/login`
- **Control de acceso por cliente**: `check_acceso_cliente` verifica que el usuario tenga permiso antes de cualquier operación; los ASESORES solo ven sus propios clientes, los CLIENTES solo ven sus propios datos
- **Passwords**: bcrypt con salt automático (pin a `4.0.1` por compatibilidad con Python 3.12)
- **CORS**: lista blanca configurable por variable de entorno
- **Errores**: handler genérico que oculta stack traces y preserva headers CORS

---

## Módulo de IA (DeepSeek)

El servicio usa la API de DeepSeek (compatible con el cliente OpenAI) con el modelo `deepseek-chat`.

**`POST /ia/{cliente_id}/{anio}/{mes}/analisis-narrativo`**
Genera un párrafo conversacional describiendo el estado financiero del mes: ingresos, gastos, ahorro y balance.

**`POST /ia/{cliente_id}/borrador-recomendacion`**
Genera un borrador de recomendación para el asesor basado en el presupuesto actual, bolsillos, préstamos y metas del cliente. Solo disponible para rol ASESOR.

---

## Tipo de cambio

`GET /configuracion/tipo-cambio` consume la API pública del Ministerio de Hacienda de Costa Rica (`api.hacienda.go.cr/indicadores/tc`) y cachea el resultado en memoria por 1 hora. Si la fuente externa falla, retorna el último valor cacheado (default: ₡520 / $1).

---

## Importación Excel

`POST /importar/excel` acepta un `.xlsx` con el formato de planilla de asesoría financiera y parsea:

1. Hoja **Diagnóstico** → tabla `diagnosticos`
2. Hoja **Recomendaciones** → tabla `recomendaciones`
3. Hoja **PRESUPUESTO 2025 / 2026** → categorías, rubros y valores mensuales
4. Hoja **Ahorros** → bolsillos y movimientos
5. Hoja **Préstamos** → tabla `prestamos`
6. Hoja **Metas** → tabla `metas`
