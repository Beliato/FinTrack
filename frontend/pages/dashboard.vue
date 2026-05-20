<template>
  <div class="p-6 space-y-6">
    <div class="flex items-center justify-between">
      <div>
        <h1 class="text-2xl font-bold text-gray-900 dark:text-white">Dashboard</h1>
        <p class="text-sm text-gray-500 dark:text-gray-400">Resumen financiero — {{ anioActual }}</p>
      </div>
      <div class="flex items-center gap-3">
        <USelect v-model="mesSeleccionado" :options="mesesOptions" size="sm" />
        <USelect v-model="anioSeleccionado" :options="aniosOptions" size="sm" />
      </div>
    </div>

    <!-- Estado del mes -->
    <div v-if="resumenMes" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <UCard>
        <div class="flex items-center gap-3">
          <div class="p-2 bg-green-50 dark:bg-green-900/20 rounded-lg" aria-hidden="true">
            <UIcon name="i-heroicons-arrow-trending-up" class="w-5 h-5 text-green-600 dark:text-green-400" aria-hidden="true" />
          </div>
          <div>
            <p class="text-xs text-gray-500 dark:text-gray-400">Ingresos</p>
            <p class="text-lg font-bold text-gray-900 dark:text-white">{{ fmt(resumenMes.total_ingresos) }}</p>
          </div>
        </div>
      </UCard>
      <UCard>
        <div class="flex items-center gap-3">
          <div class="p-2 bg-blue-50 dark:bg-blue-900/20 rounded-lg" aria-hidden="true">
            <UIcon name="i-heroicons-banknotes" class="w-5 h-5 text-blue-600 dark:text-blue-400" aria-hidden="true" />
          </div>
          <div>
            <p class="text-xs text-gray-500 dark:text-gray-400">Ahorros</p>
            <p class="text-lg font-bold text-gray-900 dark:text-white">{{ fmt(resumenMes.total_ahorros) }}</p>
          </div>
        </div>
      </UCard>
      <UCard>
        <div class="flex items-center gap-3">
          <div class="p-2 bg-orange-50 dark:bg-orange-900/20 rounded-lg" aria-hidden="true">
            <UIcon name="i-heroicons-shopping-cart" class="w-5 h-5 text-orange-600 dark:text-orange-400" aria-hidden="true" />
          </div>
          <div>
            <p class="text-xs text-gray-500 dark:text-gray-400">Gastos</p>
            <p class="text-lg font-bold text-gray-900 dark:text-white">{{ fmt(resumenMes.total_gastos) }}</p>
          </div>
        </div>
      </UCard>
      <UCard>
        <div class="flex items-center gap-3">
          <div class="p-2 rounded-lg" :class="resumenMes.estado === 'SUPERAVIT' ? 'bg-green-50 dark:bg-green-900/20' : 'bg-red-50 dark:bg-red-900/20'" aria-hidden="true">
            <UIcon
              :name="resumenMes.estado === 'SUPERAVIT' ? 'i-heroicons-check-circle' : 'i-heroicons-exclamation-circle'"
              class="w-5 h-5"
              :class="resumenMes.estado === 'SUPERAVIT' ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'"
              aria-hidden="true"
            />
          </div>
          <div>
            <p class="text-xs text-gray-500 dark:text-gray-400">Estado</p>
            <p class="text-lg font-bold" :class="resumenMes.estado === 'SUPERAVIT' ? 'text-green-600' : 'text-red-600'">
              {{ fmt(Math.abs(resumenMes.saldo)) }}
              <span class="text-xs ml-1">{{ resumenMes.estado === 'SUPERAVIT' ? 'Superávit' : resumenMes.estado === 'DEFICIT' ? 'Déficit' : 'Equilibrio' }}</span>
            </p>
          </div>
        </div>
      </UCard>
    </div>

    <!-- Gráfica anual -->
    <UCard v-if="resumenAnual">
      <template #header>
        <h2 class="text-base font-semibold text-gray-900 dark:text-white">Presupuesto vs Ejecución — {{ anioSeleccionado }}</h2>
      </template>
      <BarrasPresupuesto :resumen="resumenAnual" />
    </UCard>

    <!-- Bolsillos de ahorro -->
    <UCard v-if="bolsillos.length">
      <template #header>
        <div class="flex items-center justify-between">
          <h2 class="text-base font-semibold text-gray-900 dark:text-white">Bolsillos de Ahorro</h2>
          <NuxtLink to="/ahorros" class="text-sm text-primary-500 hover:text-primary-700">Ver todos</NuxtLink>
        </div>
      </template>
      <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
        <TarjetaBolsillo v-for="b in bolsillos.slice(0, 8)" :key="b.id" :bolsillo="b" compact />
      </div>
    </UCard>

    <div v-if="loading" class="flex justify-center py-12" role="status" aria-label="Cargando datos">
      <UIcon name="i-heroicons-arrow-path" class="w-8 h-8 animate-spin text-primary-500" aria-hidden="true" />
    </div>
  </div>
</template>

<script setup lang="ts">
import type { ResumenAnual, ResumenMensual, Bolsillo } from '~/types/api'

const { get } = useApi()
const { formatMoneda } = useCurrency()

const anioActual = new Date().getFullYear()
const mesActual = new Date().getMonth() + 1

const anioSeleccionado = ref(anioActual)
const mesSeleccionado = ref(mesActual)

const aniosOptions = [2024, 2025, 2026].map(a => ({ label: String(a), value: a }))
const mesesOptions = [
  'Enero','Febrero','Marzo','Abril','Mayo','Junio',
  'Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre',
].map((m, i) => ({ label: m, value: i + 1 }))

const { resolver: resolverClienteId } = useClienteId()

const loading = ref(true)
const resumenAnual = ref<ResumenAnual | null>(null)
const bolsillos = ref<Bolsillo[]>([])

const resumenMes = computed<ResumenMensual | null>(() =>
  resumenAnual.value?.meses.find(m => m.mes === mesSeleccionado.value) ?? null
)

function fmt(v: number) {
  return formatMoneda(v, resumenAnual.value?.moneda ?? 'CRC')
}

async function cargarDatos(cid: number) {
  loading.value = true
  try {
    const [anual, bols] = await Promise.all([
      get<ResumenAnual>(`/presupuesto/${cid}/${anioSeleccionado.value}/resumen`),
      get<Bolsillo[]>(`/ahorros/${cid}`),
    ])
    resumenAnual.value = anual
    bolsillos.value = bols
  } catch {
    // cliente aún sin presupuesto
  } finally {
    loading.value = false
  }
}

watch(anioSeleccionado, async () => {
  const cid = await resolverClienteId()
  if (cid) cargarDatos(cid)
})

onMounted(async () => {
  const cid = await resolverClienteId()
  if (cid) await cargarDatos(cid)
  else loading.value = false
})
</script>
