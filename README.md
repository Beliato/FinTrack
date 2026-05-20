# FinTrack

Plataforma de gestión financiera personal con soporte multi-cliente y doble moneda (CRC / USD).

**Stack:** Nuxt 3 (Vue 3 + TypeScript) · FastAPI (Python) · PostgreSQL · Alembic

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
# Copia el archivo Excel en la raíz del proyecto primero:
#   FinTrack/A. Carolina (1).xlsx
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

| Rol     | Email                    | Contraseña      |
|---------|--------------------------|-----------------|
| Asesor  | asesor@fintrack.com      | FinTrack2026!   |
| Cliente | carolina@fintrack.com    | Carolina2026!   |

---

## Estructura del proyecto

```
FinTrack/
├── frontend/          # Nuxt 3 app (Puerto 3000)
├── backend/           # FastAPI app (Puerto 8000)
├── docker-compose.yml # PostgreSQL
└── A. Carolina (1).xlsx  # Excel de seed (colocar aquí)
```

## Módulos implementados

- Dashboard con resumen mensual y gráficas
- Presupuesto anual (2025 / 2026) con celdas de ejecución editables
- Bolsillos de ahorro con ledger de movimientos
- Préstamos con progreso de cuotas
- Metas financieras por plazo (corto / mediano / largo)
- Diagnóstico financiero del cliente
- Recomendaciones del asesor
- Panel multi-cliente para el asesor
- Importación desde Excel (.xlsx)
