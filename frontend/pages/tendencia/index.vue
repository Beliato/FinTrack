<template>
  <div class="p-4 sm:p-6 space-y-4 sm:space-y-6">
    <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <h1 class="text-xl sm:text-2xl font-bold text-gray-900 dark:text-white">Tendencia histórica</h1>
        <p class="text-sm text-gray-500 dark:text-gray-400">Gasto por categoría mes a mes — {{ anioSeleccionado }}</p>
      </div>
      <USelect v-model="anioSeleccionado" :options="aniosOptions" size="sm" class="w-28" />
    </div>

    <div v-if="loading" class="flex justify-center py-12">
      <UIcon name="i-heroicons-arrow-path" class="w-8 h-8 animate-spin text-primary-500" />
    </div>

    <template v-else-if="tendencia">
      <!-- Selector de categorías -->
      <UCard>
        <div class="flex flex-wrap gap-2">
          <UButton
            v-for="cat in tendencia.categorias"
            :key="cat.nombre"
            size="xs"
            :variant="categoriasActivas.has(cat.nombre) ? 'solid' : 'outline'"
            :color="categoriasActivas.has(cat.nombre) ? 'primary' : 'gray'"
            @click="toggleCategoria(cat.nombre)"
          >
            {{ CATEGORIA_LABELS[cat.nombre as NombreCategoria] ?? cat.nombre }}
          </UButton>
        </div>
      </UCard>

      <!-- Gráfica de barras agrupadas -->
      <UCard v-if="chartData">
        <template #header>
          <h2 class="text-sm font-semibold text-gray-900 dark:text-white">Ejecutado por categoría</h2>
        </template>
        <div class="h-72 sm:h-96">
          <Bar :data="chartData" :options="chartOptions" />
        </div>
      </UCard>

      <!-- Tabla resumen -->
      <UCard>
        <template #header>
          <h2 class="text-sm font-semibold text-gray-900 dark:text-white">Desglose mensual</h2>
        </template>
        <div class="overflow-x-auto -mx-4 sm:mx-0">
          <table class="min-w-full text-xs">
            <thead>
              <tr class="border-b border-gray-200 dark:border-gray-700">
                <th class="text-left py-2 px-3 text-gray-500 font-medium w-32">Categoría</th>
                <th v-for="m in MESES_CORTOS" :key="m" class="text-right py-2 px-2 text-gray-500 font-medium">{{ m }}</th>
                <th class="text-right py-2 px-3 text-gray-500 font-medium">Total</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="cat in categoriasVisibles"
                :key="cat.nombre"
                class="border-b border-gray-100 dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800/50"
              >
                <td class="py-2 px-3 font-medium text-gray-800 dark:text-gray-200 truncate max-w-[8rem]">
                  {{ CATEGORIA_LABELS[cat.nombre as NombreCategoria] ?? cat.nombre }}
                </td>
                <td
                  v-for="(mes, i) in cat.meses"
                  :key="i"
                  class="text-right py-2 px-2 tabular-nums"
                  :class="desvioClass(mes.ejecutado, mes.presupuestado)"
                >
                  {{ mes.ejecutado > 0 ? fmtCorto(mes.ejecutado) : '—' }}
                </td>
                <td class="text-right py-2 px-3 font-semibold tabular-nums text-gray-900 dark:text-white">
                  {{ fmtCorto(cat.meses.reduce((s, m) => s + m.ejecutado, 0)) }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </UCard>
    </template>

    <UAlert v-else-if="!loading" color="blue" icon="i-heroicons-information-circle" description="No hay presupuesto para este año." />
  </div>
</template>

<script setup lang="ts">
import { Bar } from 'vue-chartjs'
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, Tooltip, Legend } from 'chart.js'
import type { NombreCategoria } from '~/types/api'

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend)

const { get } = useApi()
const { formatMoneda } = useCurrency()
const { resolver: resolverClienteId } = useClienteId()
const { MESES_CORTOS } = useMeses()
const CATEGORIA_LABELS = useCategoriaLabels()

const anioActual = new Date().getFullYear()
const anioSeleccionado = ref(anioActual)
const aniosOptions = [2024, 2025, 2026].map(a => ({ label: String(a), value: a }))

const loading = ref(true)
interface TendenciaResponse {
  anio: number
  moneda: string
  categorias: Array<{ nombre: string; meses: Array<{ mes: number; presupuestado: number; ejecutado: number }> }>
}

const tendencia = ref<TendenciaResponse | null>(null)
const categoriasActivas = ref(new Set<string>())

let clienteId = 0

const COLORES = [
  '#6366f1', '#f59e0b', '#10b981', '#ef4444', '#3b82f6',
  '#8b5cf6', '#ec4899', '#14b8a6', '#f97316', '#84cc16',
  '#06b6d4', '#a855f7',
]

async function cargar() {
  loading.value = true
  tendencia.value = null
  try {
    const data = await get<TendenciaResponse>(`/presupuesto/${clienteId}/${anioSeleccionado.value}/tendencia`)
    tendencia.value = data
    // Activar las 5 categorías con más gasto por defecto
    const top5 = [...(data?.categorias ?? [])]
      .map(c => ({ nombre: c.nombre, total: c.meses.reduce((s, m) => s + m.ejecutado, 0) }))
      .sort((a, b) => b.total - a.total)
      .slice(0, 5)
      .map(c => c.nombre)
    categoriasActivas.value = new Set(top5)
  } catch {
    tendencia.value = null
  } finally {
    loading.value = false
  }
}

function toggleCategoria(nombre: string) {
  const set = new Set(categoriasActivas.value)
  if (set.has(nombre)) set.delete(nombre)
  else set.add(nombre)
  categoriasActivas.value = set
}

const categoriasVisibles = computed(() =>
  tendencia.value?.categorias.filter(c => categoriasActivas.value.has(c.nombre)) ?? []
)

const chartData = computed(() => {
  const cats = categoriasVisibles.value
  if (!cats.length) return null
  return {
    labels: [...MESES_CORTOS],
    datasets: cats.map((cat, i) => ({
      label: CATEGORIA_LABELS[cat.nombre as NombreCategoria] ?? cat.nombre,
      data: cat.meses.map(m => m.ejecutado),
      backgroundColor: COLORES[i % COLORES.length] + 'cc',
      borderColor: COLORES[i % COLORES.length],
      borderWidth: 1,
      borderRadius: 3,
    })),
  }
})

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: { position: 'bottom' as const, labels: { boxWidth: 10, font: { size: 10 } } },
    tooltip: {
      callbacks: {
        label: (ctx: any) => {
          const sym = tendencia.value?.moneda === 'CRC' ? '₡' : '$'
          const val = ctx.raw as number
          if (!val) return `${ctx.dataset.label}: —`
          const fmt = tendencia.value?.moneda === 'CRC'
            ? val.toLocaleString('es-CR', { maximumFractionDigits: 0 })
            : val.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
          return ` ${ctx.dataset.label}: ${sym}${fmt}`
        },
      },
    },
  },
  scales: {
    x: { grid: { display: false } },
    y: {
      ticks: {
        callback: (v: any) => {
          const moneda = tendencia.value?.moneda ?? 'CRC'
          if (moneda === 'CRC') return '₡' + (v >= 1_000_000 ? (v / 1_000_000).toFixed(1) + 'M' : (v / 1_000).toFixed(0) + 'k')
          return '$' + (v / 1_000).toFixed(0) + 'k'
        },
      },
    },
  },
}

function fmtCorto(v: number) {
  const moneda = (tendencia.value?.moneda ?? 'CRC') as 'CRC' | 'USD'
  if (moneda === 'CRC') {
    if (v >= 1_000_000) return '₡' + (v / 1_000_000).toFixed(1) + 'M'
    if (v >= 1_000) return '₡' + (v / 1_000).toFixed(0) + 'k'
    return '₡' + v.toFixed(0)
  }
  return '$' + v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function desvioClass(ejecutado: number, presupuestado: number) {
  if (!presupuestado || !ejecutado) return 'text-gray-400 dark:text-gray-600'
  const pct = ejecutado / presupuestado
  if (pct > 1.25) return 'text-red-600 font-semibold'
  if (pct > 1.15) return 'text-yellow-600'
  return 'text-gray-700 dark:text-gray-300'
}

watch(anioSeleccionado, () => cargar())

onMounted(async () => {
  clienteId = await resolverClienteId()
  if (clienteId) await cargar()
  else loading.value = false
})
</script>
