# Tareas pendientes

Backlog priorizado del proyecto. Al completar una tarea, moverla a la sección
**Completadas** con la fecha y el commit/PR.

---

## 🎯 Funcionalidades (por prioridad)

### Media

- [ ] **Plan de transferencias — fases siguientes** — sobre el MVP ya entregado:
  fondeo por cuenta origen (saldo neto del mes), auto-depósito a ahorros cuando
  el destino es AHORRO, recordatorios por día de pago (item Notificaciones),
  importador del Excel actual (item Importación CSV), **clonar el ruteo al
  cambiar de año** (enganchado al rollover de diciembre del cierre de mes, ya que
  los `PlanTransferencia` están atados a rubros que son por año), y **permitir
  varios ruteos por rubro** (hoy es 1:1 vía `UniqueConstraint(rubro_id)`; la hoja
  real tiene rubros con varias transferencias, p.ej. mantenimiento de 2 vehículos
  o Compass desde 2 cuentas, que en el pre-llenado quedaron como "conflicto").
- [ ] **Notificaciones / recordatorios** — recordatorio de fin de mes ("ya puedes
  cerrar octubre"), alerta al cruzar 80% del rubro en el momento del registro,
  resumen semanal para el asesor.
- [ ] **Importación CSV bancaria** — parsear estados de cuenta (BAC, BCR, BN) con
  mapeo de descripciones a rubros (posible asistencia IA). Hoy solo se importa
  el Excel propietario.
- [ ] **Captura rápida offline (PWA)** — formulario mínimo (monto + rubro) que
  encole en IndexedDB y sincronice al reconectar. `@vite-pwa/nuxt` ya está
  configurado.
- [ ] **Editar rubro/mes de un movimiento** — `ModalEditarMovimiento` no permite
  reclasificar (cambiar rubro o mes); el backend ya lo soporta vía
  `MovimientoUpdate.rubro_id/mes`.

### Baja

- [ ] **Deshacer un cierre de mes** — el historial ya guarda `valor_anterior` por
  ajuste en `cierres_mes.ajustes`; falta endpoint de reversión y UI.
- [ ] **Página de historial de cierres** — el endpoint `GET /cierre/{id}/historial`
  existe; falta una vista con la evolución déficit/superávit mes a mes.

---

## 🔧 Deuda técnica

- [ ] **`DEBUG` default a `False`** — en `backend/app/core/config.py` el default
  es `True`; las validaciones de `JWT_SECRET` solo corren con `DEBUG=False`.
  Más seguro: default `False` y activar explícito en dev.
- [ ] **Cierre con datos incompletos** — `calcular_resumen_mes` usa
  `ejecutado or presupuestado`: el cierre puede declarar superávit/déficit
  parcialmente sobre montos presupuestados de rubros sin ejecución registrada.
  Decidir: usar solo ejecutado, o avisar cuántos rubros no tienen datos.
  (El `or` también trata un ejecutado de `0` explícito como vacío.)
- [ ] **`.gitattributes`** — agregar `* text=auto eol=lf` para eliminar los
  warnings LF/CRLF en Windows.
- [ ] **Credenciales del docker-compose** — `fintrack123` hardcodeado; migrar a
  `env_file` si el compose se usa como base de despliegue.
- [ ] **Cobertura frontend** — solo 2 archivos de test (composables). La lógica
  de páginas y modales (incluido `ModalCierreMes`) está sin probar.
- [ ] **Warning Pydantic** — `PydanticDeprecatedSince20: class-based config` en
  la suite; migrar a `ConfigDict` antes de Pydantic V3.

---

## ✅ Completadas

- [x] **Plan de transferencias / pagos del mes (MVP)** (2026-06-12) — `CuentaFinanciera`,
  `PlanTransferencia` por rubro y `EjecucionTransferencia` por mes; checklist
  `efectuada` + `monto_real` que alimenta el `ejecutado` vía un MovimientoPresupuesto.
  Router `/transferencias` (cuentas CRUD, ruteo por rubro, checklist), migración
  `b2c3d4e5f6a7` y página `/transferencias` agrupada por cuenta origen.
- [x] **Onboarding del primer mes** (2026-06-12, PR #16) — wizard de 3 pasos
  (ingresos → gastos fijos → presupuesto desde plantilla con montos) +
  endpoint `POST /presupuesto/{cliente}/{anio}/onboarding`.
- [x] **Vista multi-cliente para el asesor** (2026-06-12, PR #15) — endpoint
  `GET /clientes/tablero` y tabla con estado del mes, % de ejecución y última actividad.
- [x] **Análisis IA del cierre de mes** (2026-06-12, `f9915a0`) — endpoint
  `POST /ia/{cliente}/{anio}/{mes}/analisis-cierre` con narrativa DeepSeek
  (déficit/superávit, rubros sobregirados, rachas) y botón en `ModalCierreMes`.
- [x] **Cierre de mes** (2026-06-07, `b704e8c`) — botón manual, déficit/superávit,
  rubros sobregirados, ajustes vía predicción con aceptar/editar/rechazar.
- [x] **Rate limit en reset-password** (2026-06-10, `c5d5ca0`).
- [x] **Typecheck frontend en cero** (2026-06-10, `7c8a5f5`) + vue-tsc como
  devDependency y script `npm run typecheck`.
- [x] **CI con GitHub Actions** (2026-06-10, `f4dd7d9`) — pytest + typecheck + vitest.
- [x] **README actualizado** (2026-06-10, `164a275`) — módulos, CI, convenciones.
- [x] **Historial de cierres** (2026-06-10, `81f0ee7`) — tabla `cierres_mes`,
  endpoint historial, candado en UI.
- [x] **Rollover de año asistido** (2026-06-10, `81f0ee7`) — cerrar diciembre crea
  el presupuesto siguiente clonando estructura.
- [x] **Superávit a ahorro** (2026-06-10, `81f0ee7`) — paso 2 del cierre para
  apartar el sobrante a un bolsillo.
- [x] **IDOR en clientes** (PR #12) — `check_acceso_cliente` centralizado.
