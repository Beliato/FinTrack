<template>
  <div class="p-4 sm:p-6 space-y-4 sm:space-y-6">
    <!-- Header -->
    <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <h1 class="text-xl sm:text-2xl font-bold text-gray-900 dark:text-white">Dashboard</h1>
        <p class="text-sm text-gray-500 dark:text-gray-400">Resumen financiero — {{ anioActual }}</p>
      </div>
      <div class="flex items-center gap-2 flex-wrap justify-end">
        <UBadge v-if="tc" color="green" variant="subtle" size="sm" class="hidden sm:flex items-center gap-1">
          <UIcon name="i-heroicons-currency-dollar" class="w-3 h-3" />
          TC ₡{{ tc.toLocaleString('es-CR', { maximumFractionDigits: 2 }) }}
        </UBadge>
        <USelect v-model="mesSeleccionado" :options="mesesOptions" size="sm" class="flex-1 sm:flex-none" />
        <USelect v-model="anioSeleccionado" :options="aniosOptions" size="sm" class="w-24 sm:w-auto" />
      </div>
    </div>

    <!-- Cards resumen -->
    <div v-if="resumenMes" class="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
      <!-- Ingresos -->
      <UCard>
        <div class="flex items-center gap-2 sm:gap-3">
          <div class="p-1.5 sm:p-2 bg-green-50 dark:bg-green-900/20 rounded-lg shrink-0" aria-hidden="true">
            <UIcon name="i-heroicons-arrow-trending-up" class="w-4 h-4 sm:w-5 sm:h-5 text-green-600 dark:text-green-400" />
          </div>
          <div class="min-w-0">
            <p class="text-xs text-gray-500 dark:text-gray-400">Ingresos</p>
            <p class="text-sm sm:text-lg font-bold text-gray-900 dark:text-white truncate">{{ fmt(resumenMes.total_ingresos) }}</p>
            <p v-if="deltaIngresos !== null" class="text-xs mt-0.5" :class="deltaIngresos >= 0 ? 'text-green-500' : 'text-red-500'">
              {{ deltaIngresos >= 0 ? '↑' : '↓' }} {{ Math.abs(deltaIngresos).toFixed(1) }}%
            </p>
          </div>
        </div>
      </UCard>
      <!-- Ahorros -->
      <UCard>
        <div class="flex items-center gap-2 sm:gap-3">
          <div class="p-1.5 sm:p-2 bg-blue-50 dark:bg-blue-900/20 rounded-lg shrink-0" aria-hidden="true">
            <UIcon name="i-heroicons-banknotes" class="w-4 h-4 sm:w-5 sm:h-5 text-blue-600 dark:text-blue-400" />
          </div>
          <div class="min-w-0">
            <p class="text-xs text-gray-500 dark:text-gray-400">Ahorros</p>
            <p class="text-sm sm:text-lg font-bold text-gray-900 dark:text-white truncate">{{ fmt(resumenMes.total_ahorros) }}</p>
            <p v-if="deltaAhorros !== null" class="text-xs mt-0.5" :class="deltaAhorros >= 0 ? 'text-green-500' : 'text-red-500'">
              {{ deltaAhorros >= 0 ? '↑' : '↓' }} {{ Math.abs(deltaAhorros).toFixed(1) }}%
            </p>
          </div>
        </div>
      </UCard>
      <!-- Gastos -->
      <UCard>
        <div class="flex items-center gap-2 sm:gap-3">
          <div class="p-1.5 sm:p-2 bg-orange-50 dark:bg-orange-900/20 rounded-lg shrink-0" aria-hidden="true">
            <UIcon name="i-heroicons-shopping-cart" class="w-4 h-4 sm:w-5 sm:h-5 text-orange-600 dark:text-orange-400" />
          </div>
          <div class="min-w-0">
            <p class="text-xs text-gray-500 dark:text-gray-400">Gastos</p>
            <p class="text-sm sm:text-lg font-bold text-gray-900 dark:text-white truncate">{{ fmt(resumenMes.total_gastos) }}</p>
            <!-- Para gastos, subida es malo (rojo), bajada es bueno (verde) -->
            <p v-if="deltaGastos !== null" class="text-xs mt-0.5" :class="deltaGastos <= 0 ? 'text-green-500' : 'text-red-500'">
              {{ deltaGastos >= 0 ? '↑' : '↓' }} {{ Math.abs(deltaGastos).toFixed(1) }}%
            </p>
          </div>
        </div>
      </UCard>
      <!-- Estado -->
      <UCard>
        <div class="flex items-center gap-2 sm:gap-3">
          <div class="p-1.5 sm:p-2 rounded-lg shrink-0" :class="resumenMes.estado === 'SUPERAVIT' ? 'bg-green-50 dark:bg-green-900/20' : 'bg-red-50 dark:bg-red-900/20'" aria-hidden="true">
            <UIcon
              :name="resumenMes.estado === 'SUPERAVIT' ? 'i-heroicons-check-circle' : 'i-heroicons-exclamation-circle'"
              class="w-4 h-4 sm:w-5 sm:h-5"
              :class="resumenMes.estado === 'SUPERAVIT' ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'"
            />
          </div>
          <div class="min-w-0">
            <p class="text-xs text-gray-500 dark:text-gray-400">Estado</p>
            <p class="text-sm sm:text-lg font-bold truncate" :class="resumenMes.estado === 'SUPERAVIT' ? 'text-green-600' : 'text-red-600'">
              {{ fmt(Math.abs(resumenMes.saldo)) }}
            </p>
            <p class="text-xs" :class="resumenMes.estado === 'SUPERAVIT' ? 'text-green-600' : 'text-red-600'">
              {{ resumenMes.estado === 'SUPERAVIT' ? 'Superávit' : resumenMes.estado === 'DEFICIT' ? 'Déficit' : 'Equilibrio' }}
            </p>
          </div>
        </div>
      </UCard>
    </div>

    <!-- Análisis narrativo IA -->
    <UCard v-if="resumenMes && (resumenMes.total_ingresos > 0 || resumenMes.total_gastos > 0)">
      <template #header>
        <div class="flex items-center justify-between gap-2">
          <h2 class="text-sm sm:text-base font-semibold text-gray-900 dark:text-white flex items-center gap-2">
            <UIcon name="i-heroicons-sparkles" class="w-4 h-4 text-violet-500 shrink-0" />
            Análisis del mes
          </h2>
          <div class="flex items-center gap-2">
            <UButton
              v-if="!analisisNarrativo"
              size="xs"
              variant="soft"
              color="violet"
              icon="i-heroicons-sparkles"
              :loading="generandoAnalisis"
              @click="generarAnalisis"
            >
              Analizar con IA
            </UButton>
            <UButton
              v-else
              size="xs"
              variant="ghost"
              color="gray"
              icon="i-heroicons-arrow-path"
              :loading="generandoAnalisis"
              @click="generarAnalisis"
            >
              Regenerar
            </UButton>
            <UButton
              size="xs"
              variant="ghost"
              color="gray"
              icon="i-heroicons-document-arrow-down"
              :loading="exportandoPdf"
              @click="exportarPdf"
            >
              PDF
            </UButton>
          </div>
        </div>
      </template>
      <div v-if="generandoAnalisis" class="space-y-2 animate-pulse" aria-busy="true" aria-label="Generando análisis">
        <div class="h-3.5 bg-gray-200 dark:bg-gray-700 rounded w-full" />
        <div class="h-3.5 bg-gray-200 dark:bg-gray-700 rounded w-5/6" />
        <div class="h-3.5 bg-gray-200 dark:bg-gray-700 rounded w-4/6" />
      </div>
      <p v-else-if="analisisNarrativo" class="text-sm text-gray-700 dark:text-gray-300 leading-relaxed">
        {{ analisisNarrativo }}
      </p>
      <p v-else class="text-sm text-gray-400 dark:text-gray-500 italic">
        Tocá "Analizar con IA" para obtener un resumen narrativo de este mes.
      </p>
    </UCard>

    <!-- Gráfica anual -->
    <UCard v-if="resumenAnual">
      <template #header>
        <div class="flex items-center justify-between gap-2">
          <h2 class="text-sm sm:text-base font-semibold text-gray-900 dark:text-white">Presupuesto vs Ejecución — {{ anioSeleccionado }}</h2>
          <UButton
            size="xs"
            variant="ghost"
            color="gray"
            icon="i-heroicons-document-arrow-down"
            :loading="exportandoPdfAnual"
            @click="exportarPdfAnual"
          >
            Reporte anual
          </UButton>
        </div>
      </template>
      <div class="overflow-x-auto -mx-2">
        <div class="min-w-[400px] px-2">
          <BarrasPresupuesto :resumen="resumenAnual" />
        </div>
      </div>
    </UCard>

    <!-- Alertas de presupuesto -->
    <div v-if="alertas.length" class="space-y-2">
      <h2 class="text-sm font-semibold text-gray-700 dark:text-gray-300 flex items-center gap-1.5">
        <UIcon name="i-heroicons-bell-alert" class="w-4 h-4 text-orange-500" />
        Alertas del mes
      </h2>
      <div
        v-for="a in alertas"
        :key="a.categoria"
        class="flex items-center justify-between gap-3 px-4 py-2.5 rounded-lg text-sm"
        :class="a.nivel === 'danger' ? 'bg-red-50 dark:bg-red-900/20' : 'bg-yellow-50 dark:bg-yellow-900/20'"
      >
        <div class="flex items-center gap-2">
          <UIcon
            :name="a.nivel === 'danger' ? 'i-heroicons-exclamation-circle' : 'i-heroicons-exclamation-triangle'"
            class="w-4 h-4 shrink-0"
            :class="a.nivel === 'danger' ? 'text-red-500' : 'text-yellow-500'"
          />
          <span :class="a.nivel === 'danger' ? 'text-red-800 dark:text-red-300' : 'text-yellow-800 dark:text-yellow-300'">
            {{ CATEGORIA_LABELS[a.categoria] ?? a.categoria }}
          </span>
        </div>
        <span
          class="font-bold tabular-nums shrink-0"
          :class="a.nivel === 'danger' ? 'text-red-600 dark:text-red-400' : 'text-yellow-600 dark:text-yellow-400'"
        >
          {{ a.porcentaje }}%
        </span>
      </div>
    </div>

    <!-- Bolsillos de ahorro -->
    <UCard v-if="bolsillos.length">
      <template #header>
        <div class="flex items-center justify-between">
          <h2 class="text-sm sm:text-base font-semibold text-gray-900 dark:text-white">Bolsillos de Ahorro</h2>
          <NuxtLink to="/ahorros" class="text-sm text-primary-500 hover:text-primary-700">Ver todos</NuxtLink>
        </div>
      </template>
      <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-2 sm:gap-3">
        <TarjetaBolsillo
          v-for="b in bolsillos.slice(0, 8)"
          :key="b.id"
          :bolsillo="b"
          :compact="!metaPorBolsillo.has(b.id)"
          :meta-objetivo="metaPorBolsillo.get(b.id)?.valor_objetivo ?? undefined"
          :meta-nombre="metaPorBolsillo.get(b.id)?.nombre"
        />
      </div>
    </UCard>

    <!-- Loading -->
    <div v-if="loading" class="flex justify-center py-12" role="status" aria-label="Cargando datos">
      <UIcon name="i-heroicons-arrow-path" class="w-8 h-8 animate-spin text-primary-500" aria-hidden="true" />
    </div>

    <!-- Errores -->
    <template v-else-if="errorEstado">
      <UAlert
        v-if="errorEstado === 'sin-presupuesto'"
        color="blue"
        icon="i-heroicons-document-plus"
        title="Sin presupuesto para este año"
      >
        <template #description>
          <p class="mb-3 text-sm">No hay presupuesto para <strong>{{ anioSeleccionado }}</strong>. Podés crear uno desde cero o usar una plantilla.</p>
          <div class="flex flex-wrap gap-2">
            <UButton size="xs" icon="i-heroicons-sparkles" :loading="creandoPlantilla" @click="crearDesidePlantilla">
              Crear desde plantilla
            </UButton>
            <NuxtLink to="/presupuesto">
              <UButton size="xs" color="gray" variant="outline" icon="i-heroicons-document">Presupuesto vacío</UButton>
            </NuxtLink>
          </div>
        </template>
      </UAlert>
      <UAlert v-else-if="errorEstado === 'sin-cliente'" color="amber" icon="i-heroicons-user-circle" title="Sin cliente seleccionado" description="Seleccioná un cliente para ver el dashboard." />
      <UAlert v-else-if="errorEstado === 'acceso-denegado'" color="red" icon="i-heroicons-lock-closed" title="Acceso denegado" description="No tenés permiso para ver los datos de este cliente." />
      <UAlert v-else color="red" icon="i-heroicons-exclamation-triangle" title="Error de conexión">
        <template #description>
          <p class="mb-2">No se pudo conectar con el servidor.</p>
          <UButton size="xs" variant="outline" color="red" @click="reintentar">Reintentar</UButton>
        </template>
      </UAlert>
    </template>
  </div>
</template>

<script setup lang="ts">
import type { NombreCategoria, ResumenAnual, ResumenMensual, Bolsillo, Meta } from '~/types/api'

const { get, post } = useApi()
const { formatMoneda } = useCurrency()
const { fetchTc, tc, fuente } = useTipoCambio()
const CATEGORIA_LABELS = useCategoriaLabels()
const toast = useToast()

const anioActual = new Date().getFullYear()
const mesActual = new Date().getMonth() + 1

const anioSeleccionado = ref(anioActual)
const mesSeleccionado = ref(mesActual)

const aniosOptions = [2024, 2025, 2026].map(a => ({ label: String(a), value: a }))
const mesesOptions = useMeses().MESES_COMPLETOS.map((m, i) => ({ label: m, value: i + 1 }))

const { resolver: resolverClienteId } = useClienteId()

const loading = ref(true)
const creandoPlantilla = ref(false)
const resumenAnual = ref<ResumenAnual | null>(null)
const bolsillos = ref<Bolsillo[]>([])
const metas = ref<Meta[]>([])

// Mapa bolsillo_id → meta para mostrar progreso en TarjetaBolsillo
const metaPorBolsillo = computed(() => {
  const mapa = new Map<number, Meta>()
  for (const m of metas.value) {
    if (m.bolsillo_id != null && m.valor_objetivo) mapa.set(m.bolsillo_id, m)
  }
  return mapa
})
const errorEstado = ref<'sin-presupuesto' | 'sin-cliente' | 'acceso-denegado' | 'conexion' | null>(null)

const analisisNarrativo = ref<string | null>(null)
const generandoAnalisis = ref(false)
const exportandoPdf = ref(false)
const alertas = ref<Array<{ categoria: NombreCategoria; presupuestado: number; ejecutado: number; porcentaje: number; nivel: string }>>([])
const exportandoPdfAnual = ref(false)
const { exportarResumenMes, exportarResumenAnual } = usePdfExport()

let clienteIdActual = 0

const resumenMes = computed<ResumenMensual | null>(() =>
  resumenAnual.value?.meses.find(m => m.mes === mesSeleccionado.value) ?? null
)

const mesPrevio = computed<ResumenMensual | null>(() =>
  resumenAnual.value?.meses.find(m => m.mes === mesSeleccionado.value - 1) ?? null
)

function deltaPct(actual: number, previo: number | undefined | null): number | null {
  if (previo == null || previo === 0) return null
  return ((actual - previo) / previo) * 100
}

const deltaIngresos = computed(() => deltaPct(resumenMes.value?.total_ingresos ?? 0, mesPrevio.value?.total_ingresos))
const deltaAhorros = computed(() => deltaPct(resumenMes.value?.total_ahorros ?? 0, mesPrevio.value?.total_ahorros))
const deltaGastos = computed(() => deltaPct(resumenMes.value?.total_gastos ?? 0, mesPrevio.value?.total_gastos))

function fmt(v: number) {
  return formatMoneda(v, resumenAnual.value?.moneda ?? 'CRC')
}

function clasificarError(e: unknown): typeof errorEstado.value {
  if (e instanceof Error) {
    const msg = e.message
    if (msg.includes('404') || msg.includes('no encontrado')) return 'sin-presupuesto'
    if (msg.includes('403') || msg.includes('denegado')) return 'acceso-denegado'
  }
  return 'conexion'
}

async function cargarDatos(cid: number) {
  loading.value = true
  errorEstado.value = null
  resumenAnual.value = null
  analisisNarrativo.value = null
  alertas.value = []
  try {
    const [anual, bols, ms] = await Promise.all([
      get<ResumenAnual>(`/presupuesto/${cid}/${anioSeleccionado.value}/resumen`),
      get<Bolsillo[]>(`/ahorros/${cid}`),
      get<Meta[]>(`/metas/${cid}`).catch(() => [] as Meta[]),
    ])
    resumenAnual.value = anual
    bolsillos.value = bols
    metas.value = ms
    // Cargar alertas del mes seleccionado
    await cargarAlertas(cid)
  } catch (e: unknown) {
    errorEstado.value = clasificarError(e)
  } finally {
    loading.value = false
  }
}

async function cargarAlertas(cid: number) {
  try {
    alertas.value = await get(`/presupuesto/${cid}/${anioSeleccionado.value}/${mesSeleccionado.value}/alertas`)
  } catch {
    alertas.value = []
  }
}

async function generarAnalisis() {
  if (!clienteIdActual || !resumenAnual.value) return
  generandoAnalisis.value = true
  try {
    const res = await post<{ analisis: string; mes: number; anio: number }>(
      `/ia/${clienteIdActual}/${anioSeleccionado.value}/${mesSeleccionado.value}/analisis-narrativo`,
      {}
    )
    analisisNarrativo.value = res.analisis
  } catch {
    toast.add({ title: 'Error al generar análisis', description: 'No se pudo conectar con el servicio de IA.', color: 'red', icon: 'i-heroicons-exclamation-triangle' })
  } finally {
    generandoAnalisis.value = false
  }
}

async function exportarPdf() {
  if (!resumenMes.value || !resumenAnual.value) return
  exportandoPdf.value = true
  try {
    await exportarResumenMes(
      resumenMes.value,
      anioSeleccionado.value,
      resumenAnual.value.moneda,
      analisisNarrativo.value,
    )
  } finally {
    exportandoPdf.value = false
  }
}

async function exportarPdfAnual() {
  if (!resumenAnual.value) return
  exportandoPdfAnual.value = true
  try {
    await exportarResumenAnual(resumenAnual.value)
  } finally {
    exportandoPdfAnual.value = false
  }
}

async function reintentar() {
  if (clienteIdActual) await cargarDatos(clienteIdActual)
}

async function crearDesidePlantilla() {
  if (!clienteIdActual) return
  creandoPlantilla.value = true
  try {
    await post(`/presupuesto/${clienteIdActual}/${anioSeleccionado.value}/desde-plantilla?moneda=CRC`, {})
    await navigateTo(`/presupuesto/${anioSeleccionado.value}`)
  } catch {
    await navigateTo(`/presupuesto/${anioSeleccionado.value}`)
  } finally {
    creandoPlantilla.value = false
  }
}

watch([mesSeleccionado, anioSeleccionado], () => { analisisNarrativo.value = null })
watch(anioSeleccionado, () => { if (clienteIdActual) cargarDatos(clienteIdActual) })
watch(mesSeleccionado, () => { if (clienteIdActual) cargarAlertas(clienteIdActual) })

onMounted(async () => {
  fetchTc()
  clienteIdActual = await resolverClienteId()
  if (clienteIdActual) await cargarDatos(clienteIdActual)
  else { errorEstado.value = 'sin-cliente'; loading.value = false }
})
</script>
