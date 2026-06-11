# Tareas pendientes

Backlog priorizado del proyecto. Al completar una tarea, moverla a la sección
**Completadas** con la fecha y el commit/PR.

---

## 🎯 Funcionalidades (por prioridad)

### Alta

- [ ] **Onboarding del primer mes** — wizard de 3 pasos para usuarios nuevos
  (ingresos → gastos fijos → crear presupuesto desde plantilla con montos).
  Reduce el abandono inicial del rol INDEPENDIENTE que llega a un presupuesto vacío.
- [ ] **Vista multi-cliente para el asesor** — tabla de todos los clientes con
  estado del mes (verde/rojo), % de ejecución registrada y última actividad.
  Hoy el asesor debe entrar cliente por cliente.
- [ ] **Análisis IA del cierre de mes** — al cerrar, generar narrativa DeepSeek
  con el contexto del cierre (déficit/superávit, rubros sobregirados, rachas).
  Ya existe la integración IA (`/ia/.../analisis-narrativo`) para reutilizar.

### Media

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
