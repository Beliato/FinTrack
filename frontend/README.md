# FinTrack — Frontend

Aplicación Nuxt 3 (Vue 3 + TypeScript) para la gestión financiera personal.

---

## Stack

| Tecnología | Uso |
|---|---|
| **Nuxt 3** | Framework SSR/SPA con file-based routing |
| **Vue 3 + TypeScript** | Composition API con `<script setup>` |
| **Nuxt UI** | Componentes UI (basado en Tailwind + Headless UI) |
| **Pinia** | Estado global (auth, cliente activo) |
| **Chart.js + vue-chartjs** | Gráficas (barras, línea, donut) |
| **jsPDF + jspdf-autotable** | Exportación a PDF cliente |
| **Zod** | Validación de formularios |

---

## Desarrollo

```bash
npm install
npm run dev       # http://localhost:3000
npm run build
npm run preview
```

Requiere el backend corriendo en `http://localhost:8000` (configurable en `.env`).

```env
NUXT_PUBLIC_API_BASE=http://localhost:8000
```

---

## Estructura de páginas

| Ruta | Componente | Acceso | Descripción |
|---|---|---|---|
| `/login` | `pages/login.vue` | Público | Autenticación JWT |
| `/dashboard` | `pages/dashboard.vue` | Ambos | Resumen mensual, alertas, IA, PDF |
| `/presupuesto` | `pages/presupuesto/index.vue` | Ambos | Lista de años con presupuesto |
| `/presupuesto/[anio]` | `pages/presupuesto/[anio].vue` | Ambos | Tabla anual editable |
| `/ahorros` | `pages/ahorros/index.vue` | Ambos | Bolsillos de ahorro |
| `/ahorros/[id]` | `pages/ahorros/[id].vue` | Ambos | Ledger de movimientos |
| `/prestamos` | `pages/prestamos/index.vue` | Ambos | CRUD + amortización |
| `/metas` | `pages/metas/index.vue` | Ambos | Metas financieras |
| `/situacion` | `pages/situacion/index.vue` | Ambos | Patrimonio neto |
| `/tendencia` | `pages/tendencia/index.vue` | Ambos | Historial por categoría |
| `/prediccion` | `pages/prediccion/index.vue` | Ambos | Forecast IA |
| `/diagnostico` | `pages/diagnostico/index.vue` | Ambos | Diagnóstico financiero |
| `/recomendaciones` | `pages/recomendaciones/index.vue` | Ambos | Recomendaciones del asesor |
| `/perfil` | `pages/perfil/index.vue` | Ambos | Datos personales y contraseña |
| `/admin/clientes` | `pages/admin/clientes/index.vue` | Solo ASESOR | Gestión de clientes |

---

## Composables

| Archivo | Descripción |
|---|---|
| `useApi.ts` | Cliente HTTP autenticado (`get`, `post`, `put`, `patch`, `del`, `upload`) |
| `useAuth.ts` | Acceso al store de autenticación |
| `useClienteId.ts` | Resuelve el `cliente_id` activo (propio si es CLIENTE, seleccionado si es ASESOR) |
| `useCurrency.ts` | Formateo de moneda (`formatCRC`, `formatUSD`, `formatMoneda`, `convertir`) usando TC en vivo |
| `useTipoCambio.ts` | Obtiene el TC CRC/USD desde `/configuracion/tipo-cambio`, comparte estado vía `useState` |
| `usePdfExport.ts` | Genera PDF mensual (`exportarResumenMes`) y anual (`exportarResumenAnual`) |
| `usePresupuestoConstants.ts` | Constantes de categorías, labels y meses |
| `useConfirm.ts` | Diálogos de confirmación reutilizables |

---

## Stores (Pinia)

| Store | Estado | Acciones |
|---|---|---|
| `auth.ts` | `usuario`, `token` | `login`, `logout`, `fetchMe`, `updateUser` |
| `cliente.ts` | `clienteActivo` (id + nombre) | `setCliente`, `clearCliente` |

---

## Componentes

### `components/charts/`
| Componente | Descripción |
|---|---|
| `BarrasPresupuesto.vue` | Barras agrupadas: presupuestado vs ejecutado por mes |
| `DonutCategorias.vue` | Donut de distribución de gastos (excluye ingresos y ahorros) |

### `components/presupuesto/`
| Componente | Descripción |
|---|---|
| `CeldaValor.vue` | Celda editable con colores de desvío (verde / amarillo / rojo) |
| `ModalTransaccion.vue` | Modal para crear/editar movimientos con opción de recurrente |
| `ModalEditarMovimiento.vue` | Modal simplificado de edición de movimiento |
| `EstadoBadge.vue` | Badge SUPERÁVIT / DÉFICIT / EQUILIBRIO |

### `components/ahorros/`
| Componente | Descripción |
|---|---|
| `TarjetaBolsillo.vue` | Card de bolsillo con saldo y moneda, modo `compact` para dashboard |

### `components/shared/`
| Componente | Descripción |
|---|---|
| `SkeletonTabla.vue` | Skeleton loader para tablas mientras carga |

---

## Tipos TypeScript (`types/api.ts`)

Todos los tipos están sincronizados con los schemas Pydantic del backend:

```
Usuario, TokenResponse
ClienteResumen
Presupuesto, Categoria, Rubro, ValorMensual
MovimientoPresupuesto, MovimientosPaginados
ResumenMensual, ResumenAnual
ResumenCategoriaPdf
Bolsillo, Movimiento, LedgerResponse
Prestamo
Meta
ResumenPrediccion
```

---

## Flujo de autenticación

1. `middleware/auth.global.ts` intercepta todas las rutas
2. Si no hay cookie `ft_token` → redirige a `/login`
3. Si hay token pero no hay `usuario` en el store → llama `GET /auth/me` para hidratar
4. Según el rol del usuario:
   - `ASESOR` → puede acceder a `/admin/clientes` y operar en nombre de cualquier cliente asignado
   - `CLIENTE` → solo ve sus propios datos, `useClienteId` resuelve automáticamente su `cliente_id`

---

## Reglas de color en presupuesto

| Desvío sobre el presupuesto | Color |
|---|---|
| 0% – 115% | 🟢 `#06c22b` |
| >115% – 125% | 🟡 `#ffcc00` |
| >125% | 🔴 `#c20606` |
| Sin ejecutado o presupuesto = 0 | Sin color |
