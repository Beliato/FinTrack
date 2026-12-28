<template>
  <div class="p-4 sm:p-6 space-y-4 sm:space-y-6">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-xl sm:text-2xl font-bold text-gray-900 dark:text-white">Transferencias del mes</h1>
        <p class="text-sm text-gray-500 dark:text-gray-400">Marcá lo que ya se ejecutó y registrá el monto real.</p>
      </div>
      <div class="flex items-center gap-2">
        <UButton size="sm" variant="soft" color="gray" icon="i-heroicons-credit-card" @click="modalCuentas = true">Cuentas</UButton>
        <UButton size="sm" variant="soft" icon="i-heroicons-arrows-right-left" @click="abrirRuteo">Ruteo por rubro</UButton>
      </div>
    </div>

    <!-- Selector de periodo -->
    <div class="flex flex-wrap items-center gap-2">
      <USelect v-model.number="anio" :options="opcionesAnios" class="w-28" aria-label="Año" />
      <USelect v-model.number="mes" :options="opcionesMeses" value-attribute="value" option-attribute="label" class="w-40" aria-label="Mes" />
    </div>

    <div v-if="loading" class="flex justify-center py-12" role="status" aria-label="Cargando transferencias">
      <UIcon name="i-heroicons-arrow-path" class="w-8 h-8 animate-spin text-primary-500" aria-hidden="true" />
    </div>

    <UAlert v-else-if="!clienteId" color="amber" icon="i-heroicons-exclamation-triangle" description="Selecciona un cliente primero." />

    <EmptyState
      v-else-if="!filas.length"
      icon="i-heroicons-arrows-right-left"
      title="Sin rubros ruteados"
      description="Configurá el ruteo de tus rubros (de qué cuenta sale, a cuál va y el día de pago) para verlos acá cada mes."
      action="Configurar ruteo"
      action-icon="i-heroicons-arrows-right-left"
      @action="abrirRuteo"
    />

    <!-- Checklist agrupado por cuenta origen -->
    <div v-else class="space-y-5">
      <!-- Banner: saldo neto del mes -->
      <div
        v-if="fondeo"
        class="rounded-lg p-4 flex flex-wrap items-center justify-between gap-3"
        :class="fondeo.saldo_neto_planificado >= 0 ? 'bg-green-50 dark:bg-green-900/20' : 'bg-amber-50 dark:bg-amber-900/20'"
      >
        <div>
          <p class="text-xs text-gray-500 dark:text-gray-400">Saldo neto del mes (ingresos − salidas presupuestadas)</p>
          <p class="text-xl font-bold" :class="fondeo.saldo_neto_planificado >= 0 ? 'text-green-600 dark:text-green-400' : 'text-amber-600 dark:text-amber-400'">
            {{ fmt(fondeo.saldo_neto_planificado) }}
          </p>
        </div>
        <div class="text-right text-xs text-gray-500 dark:text-gray-400 space-y-0.5">
          <p>Ingresos: <span class="font-medium text-gray-700 dark:text-gray-300">{{ fmt(fondeo.total_ingreso) }}</span></p>
          <p>Salidas: <span class="font-medium text-gray-700 dark:text-gray-300">{{ fmt(fondeo.total_presupuestado) }}</span></p>
          <p>Saldo real (vs. ejecutado): <span class="font-medium text-gray-700 dark:text-gray-300">{{ fmt(fondeo.saldo_neto_real) }}</span></p>
        </div>
      </div>

      <UCard v-for="grupo in grupos" :key="grupo.origen" :ui="{ body: { padding: 'p-0 sm:p-0' } }">
        <template #header>
          <div class="flex flex-wrap items-center justify-between gap-2">
            <h3 class="text-sm font-semibold text-gray-900 dark:text-white flex items-center gap-2">
              <UIcon name="i-heroicons-building-library" class="w-4 h-4 text-gray-400" aria-hidden="true" />
              {{ grupo.origen }}
            </h3>
            <div class="flex items-center gap-3 text-xs">
              <span v-if="grupo.ingreso > 0" class="text-gray-500 dark:text-gray-400">
                Ingreso <span class="font-medium text-gray-700 dark:text-gray-300">{{ fmt(grupo.ingreso) }}</span>
                · Saldo <span class="font-medium" :class="grupo.saldo >= 0 ? 'text-green-600 dark:text-green-400' : 'text-amber-600 dark:text-amber-400'">{{ fmt(grupo.saldo) }}</span>
              </span>
              <span class="text-gray-500 dark:text-gray-400">{{ grupo.hechos }}/{{ grupo.filas.length }} efectuadas</span>
            </div>
          </div>
        </template>

        <div class="overflow-x-auto">
          <table class="w-full text-sm">
            <thead>
              <tr class="border-b border-gray-200 dark:border-gray-700 text-xs text-gray-500">
                <th scope="col" class="text-center font-medium px-3 py-2 w-10">✓</th>
                <th scope="col" class="text-left font-medium px-3 py-2">Rubro</th>
                <th scope="col" class="text-center font-medium px-2 py-2 w-12">Día</th>
                <th scope="col" class="text-right font-medium px-3 py-2">Presupuestado</th>
                <th scope="col" class="text-right font-medium px-3 py-2">Real</th>
                <th scope="col" class="text-right font-medium px-3 py-2">Diferencia</th>
              </tr>
            </thead>
            <tbody v-for="sub in grupo.destinos" :key="sub.destino">
              <!-- Subencabezado: cuenta destino -->
              <tr class="bg-gray-50 dark:bg-gray-800/50">
                <td colspan="6" class="px-3 py-1.5 text-xs font-medium text-gray-500 dark:text-gray-400">
                  <UIcon name="i-heroicons-arrow-right" class="w-3 h-3 inline-block" aria-hidden="true" />
                  {{ sub.destino }}
                  <span class="text-gray-400">· {{ sub.hechos }}/{{ sub.filas.length }} efectuadas</span>
                </td>
              </tr>
              <tr
                v-for="fila in sub.filas"
                :key="fila.plan_id"
                class="border-b border-gray-100 dark:border-gray-800"
                :class="fila.efectuada ? 'bg-green-50/40 dark:bg-green-900/10' : ''"
              >
                <td class="px-3 py-2 text-center">
                  <UCheckbox
                    :model-value="fila.efectuada"
                    :aria-label="`Marcar ${fila.rubro_nombre} como efectuada`"
                    @update:model-value="toggleEfectuada(fila, $event)"
                  />
                </td>
                <td class="px-3 py-2 text-gray-800 dark:text-gray-200">
                  {{ fila.rubro_nombre }}
                  <UTooltip v-if="!fila.cuenta_como_gasto" text="Solo movimiento de dinero: no cuenta como gasto del presupuesto">
                    <UBadge color="blue" variant="subtle" size="xs" class="ml-1">movimiento</UBadge>
                  </UTooltip>
                </td>
                <td class="px-2 py-2 text-center text-gray-500 dark:text-gray-400">{{ fila.dia_pago ?? '—' }}</td>
                <td class="px-3 py-2 text-right text-gray-600 dark:text-gray-300">{{ fmt(fila.presupuestado) }}</td>
                <td class="px-3 py-2 text-right">
                  <UInput
                    :model-value="fila.monto_real ?? undefined"
                    type="number"
                    size="2xs"
                    placeholder="—"
                    class="w-28 ml-auto"
                    :aria-label="`Monto real de ${fila.rubro_nombre}`"
                    @change="guardarMontoReal(fila, $event)"
                  />
                </td>
                <td class="px-3 py-2 text-right" :class="diferenciaClass(fila.diferencia)">
                  {{ fila.diferencia == null ? '—' : fmt(fila.diferencia) }}
                </td>
              </tr>
              <!-- Subtotal por destino -->
              <tr class="text-xs text-gray-500 dark:text-gray-400 border-b border-gray-200 dark:border-gray-700">
                <td colspan="3" class="px-3 py-1.5 text-right italic">Subtotal {{ sub.destino }}</td>
                <td class="px-3 py-1.5 text-right font-medium">{{ fmt(sub.subPresupuestado) }}</td>
                <td class="px-3 py-1.5 text-right font-medium">{{ fmt(sub.subReal) }}</td>
                <td class="px-3 py-1.5"></td>
              </tr>
            </tbody>
            <tfoot>
              <tr class="text-xs font-semibold text-gray-700 dark:text-gray-200">
                <td colspan="3" class="px-3 py-2 text-right">Total {{ grupo.origen }}</td>
                <td class="px-3 py-2 text-right">{{ fmt(grupo.totalPresupuestado) }}</td>
                <td class="px-3 py-2 text-right">{{ fmt(grupo.totalReal) }}</td>
                <td class="px-3 py-2"></td>
              </tr>
            </tfoot>
          </table>
        </div>
      </UCard>
    </div>

    <!-- ── Modal: Cuentas ─────────────────────────────────────────────────── -->
    <UModal v-model="modalCuentas" :ui="{ width: 'sm:max-w-lg' }">
      <UCard>
        <template #header>
          <div class="flex items-center justify-between">
            <h3 class="font-semibold text-gray-900 dark:text-white">Cuentas</h3>
            <UButton icon="i-heroicons-x-mark" color="gray" variant="ghost" size="xs" aria-label="Cerrar" @click="modalCuentas = false" />
          </div>
        </template>

        <p class="text-xs text-gray-400 mb-2">El "ingreso mensual" (p.ej. salario en una cuenta planilla) se usa para el fondeo del mes.</p>
        <div class="space-y-3">
          <div v-for="c in cuentas" :key="c.id" class="flex items-center gap-2 text-sm">
            <span class="flex-1 truncate text-gray-800 dark:text-gray-200">{{ c.nombre }}</span>
            <UBadge color="gray" variant="subtle" size="xs">{{ tipoLabel(c.tipo) }}</UBadge>
            <UInput
              :model-value="c.ingreso_mensual ?? undefined"
              type="number" size="2xs" placeholder="Ingreso" class="w-24"
              :aria-label="`Ingreso mensual de ${c.nombre}`"
              @change="actualizarIngreso(c, $event)"
            />
            <UButton
              icon="i-heroicons-trash" color="red" variant="ghost" size="2xs"
              :aria-label="`Eliminar ${c.nombre}`" @click="eliminarCuenta(c)"
            />
          </div>
          <p v-if="!cuentas.length" class="text-xs text-gray-400 text-center py-2">Aún no tenés cuentas.</p>

          <UDivider />

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
            <UInput v-model="nuevaCuenta.nombre" placeholder="Nombre (ej. BCR Caro)" class="sm:col-span-2" />
            <USelect v-model="nuevaCuenta.tipo" :options="opcionesTipo" value-attribute="value" option-attribute="label" />
            <USelect v-model="nuevaCuenta.moneda" :options="opcionesMoneda" value-attribute="value" option-attribute="label" />
            <UInput v-model.number="nuevaCuenta.ingreso_mensual" type="number" placeholder="Ingreso mensual (opcional)" class="sm:col-span-2" />
          </div>
          <UButton
            size="sm" icon="i-heroicons-plus" block
            :loading="guardandoCuenta" :disabled="!nuevaCuenta.nombre.trim()"
            @click="crearCuenta"
          >
            Agregar cuenta
          </UButton>
        </div>
      </UCard>
    </UModal>

    <!-- ── Modal: Ruteo por rubro ─────────────────────────────────────────── -->
    <UModal v-model="modalRuteo" :ui="{ width: 'sm:max-w-3xl' }">
      <UCard>
        <template #header>
          <div class="flex items-center justify-between">
            <h3 class="font-semibold text-gray-900 dark:text-white">Ruteo por rubro · {{ anio }}</h3>
            <UButton icon="i-heroicons-x-mark" color="gray" variant="ghost" size="xs" aria-label="Cerrar" @click="modalRuteo = false" />
          </div>
        </template>

        <div v-if="cargandoRuteo" class="flex justify-center py-8">
          <UIcon name="i-heroicons-arrow-path" class="w-6 h-6 animate-spin text-gray-400" aria-hidden="true" />
        </div>
        <UAlert v-else-if="!rubrosRuteo.length" color="blue" icon="i-heroicons-information-circle"
          description="No hay presupuesto para este año. Creá el presupuesto primero." />
        <div v-else class="max-h-[55vh] overflow-y-auto">
          <table class="w-full text-xs">
            <thead class="sticky top-0 bg-white dark:bg-gray-900">
              <tr class="border-b border-gray-200 dark:border-gray-700 text-gray-500">
                <th scope="col" class="text-left py-2 pr-2 font-medium">Rubro</th>
                <th scope="col" class="text-left py-2 px-1 font-medium">Origen</th>
                <th scope="col" class="text-left py-2 px-1 font-medium">Destino</th>
                <th scope="col" class="text-center py-2 px-1 font-medium w-14">Día</th>
                <th scope="col" class="text-center py-2 pl-1 font-medium w-16">
                  <UTooltip text="Es un pago real (cuenta como gasto). Desmarcá si es solo mover dinero entre cuentas.">
                    <span class="cursor-help underline decoration-dotted">Gasto</span>
                  </UTooltip>
                </th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in rubrosRuteo" :key="r.rubro_id" class="border-b border-gray-100 dark:border-gray-800">
                <td class="py-1.5 pr-2 text-gray-700 dark:text-gray-300">
                  <span class="block">{{ r.rubro_nombre }}</span>
                  <span class="text-[10px] text-gray-400">{{ catLabel(r.categoria) }}</span>
                </td>
                <td class="py-1.5 px-1">
                  <USelect v-model="r.cuenta_origen_id" :options="opcionesCuentaSelect" value-attribute="value" option-attribute="label" size="2xs" />
                </td>
                <td class="py-1.5 px-1">
                  <USelect v-model="r.cuenta_destino_id" :options="opcionesCuentaSelect" value-attribute="value" option-attribute="label" size="2xs" />
                </td>
                <td class="py-1.5 px-1">
                  <UInput v-model.number="r.dia_pago" type="number" size="2xs" placeholder="—" class="w-14" />
                </td>
                <td class="py-1.5 pl-1 text-center">
                  <UCheckbox v-model="r.cuenta_como_gasto" :aria-label="`${r.rubro_nombre} cuenta como gasto`" />
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <template #footer>
          <div class="flex justify-end gap-2">
            <UButton color="gray" variant="outline" @click="modalRuteo = false">Cancelar</UButton>
            <UButton icon="i-heroicons-check" :loading="guardandoRuteo" @click="guardarRuteo">Guardar ruteo</UButton>
          </div>
        </template>
      </UCard>
    </UModal>
  </div>
</template>

<script setup lang="ts">
import type {
  CuentaFinanciera, FilaTransferencia, FondeoMes, Moneda, NombreCategoria, Presupuesto, TipoCuenta,
} from '~/types/api'
import { CATEGORIA_LABELS, MESES_COMPLETOS } from '~/composables/usePresupuestoConstants'

const { get, post, put, patch, del } = useApi()
const { formatMoneda } = useCurrency()
const { resolver: resolverClienteId } = useClienteId()
const toast = useToast()

const clienteId = ref(0)
const loading = ref(true)
const filas = ref<FilaTransferencia[]>([])
const cuentas = ref<CuentaFinanciera[]>([])
const fondeo = ref<FondeoMes | null>(null)
const monedaCliente = ref<Moneda>('CRC')

const hoy = new Date()
const anio = ref(hoy.getFullYear())
const mes = ref(hoy.getMonth() + 1)

const opcionesAnios = Array.from({ length: 5 }, (_, i) => hoy.getFullYear() - 2 + i)
const opcionesMeses = MESES_COMPLETOS.map((m, i) => ({ value: i + 1, label: m }))
const opcionesMoneda = [{ value: 'CRC', label: 'Colones (₡)' }, { value: 'USD', label: 'Dólares ($)' }]

const TIPO_LABELS: Record<TipoCuenta, string> = {
  PLANILLA: 'Planilla', CORRIENTE: 'Corriente', AHORRO: 'Ahorro',
  TARJETA: 'Tarjeta', EFECTIVO: 'Efectivo', PAGO_DIRECTO: 'Pago directo',
}
const opcionesTipo = (Object.keys(TIPO_LABELS) as TipoCuenta[]).map(t => ({ value: t, label: TIPO_LABELS[t] }))

function tipoLabel(t: TipoCuenta): string { return TIPO_LABELS[t] }
function catLabel(c: NombreCategoria): string { return CATEGORIA_LABELS[c] ?? c }
function fmt(v: number): string { return formatMoneda(v, monedaCliente.value) }

function diferenciaClass(d: number | null): string {
  if (d == null) return 'text-gray-400'
  if (d < 0) return 'text-red-600 dark:text-red-400'   // gastó de más
  if (d > 0) return 'text-green-600 dark:text-green-400' // quedó por debajo
  return 'text-gray-500'
}

// ── Agrupar por cuenta origen ──────────────────────────────────────────────────
const grupos = computed(() => {
  const mapa = new Map<string, FilaTransferencia[]>()
  for (const f of filas.value) {
    const k = f.cuenta_origen_nombre ?? 'Sin cuenta asignada'
    if (!mapa.has(k)) mapa.set(k, [])
    mapa.get(k)!.push(f)
  }
  return Array.from(mapa.entries()).map(([origen, fs]) => ({
    origen,
    filas: fs,
    hechos: fs.filter(f => f.efectuada).length,
    totalPresupuestado: fs.reduce((s, f) => s + f.presupuestado, 0),
    totalReal: fs.reduce((s, f) => s + (f.monto_real ?? 0), 0),
    ingreso: fondeoPorCuenta.value.get(origen)?.ingreso ?? 0,
    saldo: (fondeoPorCuenta.value.get(origen)?.ingreso ?? 0) - fs.reduce((s, f) => s + f.presupuestado, 0),
    destinos: subgruposPorDestino(fs),
  }))
})

function subgruposPorDestino(fs: FilaTransferencia[]) {
  const m = new Map<string, FilaTransferencia[]>()
  for (const f of fs) {
    const k = f.cuenta_destino_nombre ?? 'Sin destino asignado'
    if (!m.has(k)) m.set(k, [])
    m.get(k)!.push(f)
  }
  return Array.from(m.entries()).map(([destino, dfs]) => ({
    destino,
    filas: dfs,
    hechos: dfs.filter(f => f.efectuada).length,
    subPresupuestado: dfs.reduce((s, f) => s + f.presupuestado, 0),
    subReal: dfs.reduce((s, f) => s + (f.monto_real ?? 0), 0),
  }))
}

const fondeoPorCuenta = computed(() => {
  const m = new Map<string, { ingreso: number }>()
  for (const c of fondeo.value?.cuentas ?? []) m.set(c.cuenta_nombre, { ingreso: c.ingreso })
  return m
})

// ── Carga ───────────────────────────────────────────────────────────────────
async function cargar() {
  if (!clienteId.value) { loading.value = false; return }
  loading.value = true
  try {
    const [filasRes, cuentasRes, fondeoRes] = await Promise.all([
      get<FilaTransferencia[]>(`/transferencias/${clienteId.value}/${anio.value}/${mes.value}`),
      get<CuentaFinanciera[]>(`/transferencias/${clienteId.value}/cuentas`),
      get<FondeoMes>(`/transferencias/${clienteId.value}/${anio.value}/${mes.value}/fondeo`),
    ])
    filas.value = filasRes
    cuentas.value = cuentasRes
    fondeo.value = fondeoRes
  } finally {
    loading.value = false
  }
}

async function cargarFondeo() {
  if (!clienteId.value) return
  fondeo.value = await get<FondeoMes>(`/transferencias/${clienteId.value}/${anio.value}/${mes.value}/fondeo`)
}

// ── Checklist: acciones ────────────────────────────────────────────────────────
async function toggleEfectuada(fila: FilaTransferencia, valor: boolean) {
  fila.efectuada = valor
  try {
    await patch(`/transferencias/${clienteId.value}/ejecucion/${fila.plan_id}/${anio.value}/${mes.value}`, { efectuada: valor })
  } catch (e: unknown) {
    fila.efectuada = !valor
    toastError(e)
  }
}

async function guardarMontoReal(fila: FilaTransferencia, valorRaw: string | number) {
  const valor = valorRaw === '' || valorRaw == null ? null : Number(valorRaw)
  try {
    await patch(`/transferencias/${clienteId.value}/ejecucion/${fila.plan_id}/${anio.value}/${mes.value}`, { monto_real: valor })
    fila.monto_real = valor
    fila.diferencia = valor == null ? null : Math.round((fila.presupuestado - valor) * 100) / 100
    await cargarFondeo()
  } catch (e: unknown) {
    toastError(e)
  }
}

// ── Cuentas ─────────────────────────────────────────────────────────────────
const modalCuentas = ref(false)
const guardandoCuenta = ref(false)
const nuevaCuenta = reactive({ nombre: '', tipo: 'CORRIENTE' as TipoCuenta, moneda: 'CRC' as Moneda, ingreso_mensual: undefined as number | undefined })

async function crearCuenta() {
  if (!nuevaCuenta.nombre.trim()) return
  guardandoCuenta.value = true
  try {
    const c = await post<CuentaFinanciera>(`/transferencias/${clienteId.value}/cuentas`, {
      nombre: nuevaCuenta.nombre.trim(),
      tipo: nuevaCuenta.tipo,
      moneda: nuevaCuenta.moneda,
      ingreso_mensual: nuevaCuenta.ingreso_mensual ?? null,
    })
    cuentas.value.push(c)
    cuentas.value.sort((a, b) => a.nombre.localeCompare(b.nombre))
    nuevaCuenta.nombre = ''
    nuevaCuenta.ingreso_mensual = undefined
    await cargarFondeo()
  } catch (e: unknown) {
    toastError(e)
  } finally {
    guardandoCuenta.value = false
  }
}

async function actualizarIngreso(c: CuentaFinanciera, valorRaw: string | number) {
  const valor = valorRaw === '' || valorRaw == null ? null : Number(valorRaw)
  try {
    await put(`/transferencias/${clienteId.value}/cuentas/${c.id}`, { ingreso_mensual: valor })
    c.ingreso_mensual = valor
    await cargarFondeo()
  } catch (e: unknown) {
    toastError(e)
  }
}

async function eliminarCuenta(c: CuentaFinanciera) {
  try {
    await del(`/transferencias/${clienteId.value}/cuentas/${c.id}`)
    cuentas.value = cuentas.value.filter(x => x.id !== c.id)
  } catch (e: unknown) {
    toastError(e)
  }
}

// ── Ruteo por rubro ────────────────────────────────────────────────────────────
interface RubroRuteo {
  rubro_id: number
  rubro_nombre: string
  categoria: NombreCategoria
  // 0 = sin cuenta (centinela para USelect, que no acepta null)
  cuenta_origen_id: number
  cuenta_destino_id: number
  dia_pago: number | undefined
  cuenta_como_gasto: boolean
}

const modalRuteo = ref(false)
const cargandoRuteo = ref(false)
const guardandoRuteo = ref(false)
const rubrosRuteo = ref<RubroRuteo[]>([])

const opcionesCuentaSelect = computed(() => [
  { value: 0, label: '—' },
  ...cuentas.value.map(c => ({ value: c.id, label: c.nombre })),
])

async function abrirRuteo() {
  modalRuteo.value = true
  cargandoRuteo.value = true
  rubrosRuteo.value = []
  try {
    const [pres] = await Promise.all([
      get<Presupuesto>(`/presupuesto/${clienteId.value}/${anio.value}`).catch(() => null),
    ])
    // Ruteos existentes (de las filas del mes actual), por rubro.
    const existentes = new Map(filas.value.map(f => [f.rubro_id, f]))
    const rows: RubroRuteo[] = []
    if (pres) {
      for (const cat of pres.categorias) {
        for (const r of cat.rubros) {
          const ex = existentes.get(r.id)
          rows.push({
            rubro_id: r.id,
            rubro_nombre: r.nombre,
            categoria: cat.nombre,
            cuenta_origen_id: ex?.cuenta_origen_id ?? 0,
            cuenta_destino_id: ex?.cuenta_destino_id ?? 0,
            dia_pago: ex?.dia_pago ?? undefined,
            cuenta_como_gasto: ex?.cuenta_como_gasto ?? true,
          })
        }
      }
    }
    rubrosRuteo.value = rows
  } finally {
    cargandoRuteo.value = false
  }
}

async function guardarRuteo() {
  guardandoRuteo.value = true
  try {
    // Solo guardar rubros con algún dato de ruteo (0 = sin cuenta).
    const conRuteo = rubrosRuteo.value.filter(
      r => r.cuenta_origen_id !== 0 || r.cuenta_destino_id !== 0 || r.dia_pago != null
    )
    await Promise.all(conRuteo.map(r =>
      put(`/transferencias/${clienteId.value}/plan/${r.rubro_id}`, {
        cuenta_origen_id: r.cuenta_origen_id || null,
        cuenta_destino_id: r.cuenta_destino_id || null,
        dia_pago: r.dia_pago ?? null,
        cuenta_como_gasto: r.cuenta_como_gasto,
      })
    ))
    modalRuteo.value = false
    toast.add({ title: 'Ruteo guardado', color: 'green', icon: 'i-heroicons-check-circle' })
    await cargar()
  } catch (e: unknown) {
    toastError(e)
  } finally {
    guardandoRuteo.value = false
  }
}

function toastError(e: unknown) {
  toast.add({
    title: 'Error',
    description: e instanceof Error ? e.message : undefined,
    color: 'red',
    icon: 'i-heroicons-exclamation-triangle',
  })
}

watch([anio, mes], cargar)

onMounted(async () => {
  clienteId.value = await resolverClienteId()
  if (clienteId.value) {
    // Tomar la moneda del presupuesto del año si existe (para formatear).
    const pres = await get<Presupuesto>(`/presupuesto/${clienteId.value}/${anio.value}`).catch(() => null)
    if (pres) monedaCliente.value = pres.moneda
    await cargar()
  } else {
    loading.value = false
  }
})
</script>
