<template>
  <div class="p-4 sm:p-6 space-y-4 sm:space-y-6">
    <div class="flex items-center justify-between">
      <h1 class="text-xl sm:text-2xl font-bold text-gray-900 dark:text-white">Préstamos</h1>
      <UButton icon="i-heroicons-plus" size="sm" @click="modalNuevo = true">Agregar</UButton>
    </div>

    <div v-if="loading" class="flex justify-center py-12" role="status" aria-label="Cargando préstamos">
      <UIcon name="i-heroicons-arrow-path" class="w-8 h-8 animate-spin text-primary-500" aria-hidden="true" />
    </div>

    <div v-else class="grid grid-cols-1 sm:grid-cols-2 gap-3 sm:gap-4">
      <UCard v-for="p in prestamos" :key="p.id">
        <div class="space-y-3">
          <div class="flex items-start justify-between gap-2">
            <h3 class="text-sm font-semibold text-gray-900 dark:text-white leading-snug">{{ p.nombre }}</h3>
            <UBadge :color="p.moneda === 'CRC' ? 'blue' : 'green'" variant="subtle" size="xs" class="shrink-0">{{ p.moneda }}</UBadge>
          </div>
          <div class="grid grid-cols-2 gap-2 text-sm">
            <div>
              <p class="text-xs text-gray-400">Saldo actual</p>
              <p class="font-bold text-gray-900 dark:text-white">{{ formatMoneda(p.saldo_actual, p.moneda) }}</p>
            </div>
            <div v-if="p.cuota_mensual">
              <p class="text-xs text-gray-400">Cuota mensual</p>
              <p class="font-semibold text-gray-700 dark:text-gray-300">{{ formatMoneda(p.cuota_mensual, p.moneda) }}</p>
            </div>
            <div v-if="p.tasa_interes">
              <p class="text-xs text-gray-400">Tasa de interés</p>
              <p class="font-semibold text-gray-700 dark:text-gray-300">{{ (p.tasa_interes * 100).toFixed(2) }}%</p>
            </div>
            <div v-if="p.cuotas_pagadas != null && p.cuotas_totales">
              <p class="text-xs text-gray-400">Cuotas pagadas</p>
              <p class="font-semibold text-gray-700 dark:text-gray-300">{{ p.cuotas_pagadas }} / {{ p.cuotas_totales }}</p>
            </div>
          </div>
          <UProgress v-if="p.cuotas_pagadas != null && p.cuotas_totales" :value="(p.cuotas_pagadas / p.cuotas_totales) * 100" :aria-label="`${p.nombre}: ${p.cuotas_pagadas} de ${p.cuotas_totales} cuotas`" />
          <div class="flex justify-end">
            <UButton
              v-if="p.tasa_interes && p.cuota_mensual && p.saldo_actual"
              size="xs"
              variant="soft"
              color="indigo"
              icon="i-heroicons-table-cells"
              @click="abrirAmortizacion(p)"
            >
              Amortización
            </UButton>
          </div>
        </div>
      </UCard>
    </div>

    <UAlert v-if="!loading && !prestamos.length" color="blue" icon="i-heroicons-information-circle" description="No hay préstamos registrados." />

    <!-- Modal nuevo préstamo -->
    <UModal v-model="modalNuevo">
      <UCard>
        <template #header><h3 class="font-semibold">Agregar préstamo</h3></template>
        <div class="space-y-3">
          <div>
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Nombre</label>
            <UInput v-model="form.nombre" class="w-full" />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Saldo actual</label>
            <UInput v-model.number="form.saldo_actual" type="number" class="w-full" />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Cuota mensual</label>
            <UInput v-model.number="form.cuota_mensual" type="number" class="w-full" />
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Cuotas pagadas</label>
              <UInput v-model.number="form.cuotas_pagadas" type="number" class="w-full" />
            </div>
            <div>
              <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Cuotas totales</label>
              <UInput v-model.number="form.cuotas_totales" type="number" class="w-full" />
            </div>
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Tasa de interés anual (ej: 0.0711)</label>
            <UInput v-model.number="form.tasa_interes" type="number" step="0.0001" class="w-full" />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Moneda</label>
            <USelect v-model="form.moneda" :options="[{ label: 'Colones (₡)', value: 'CRC' }, { label: 'Dólares ($)', value: 'USD' }]" class="w-full" />
          </div>
        </div>
        <template #footer>
          <div class="flex justify-end gap-2">
            <UButton variant="ghost" @click="modalNuevo = false">Cancelar</UButton>
            <UButton :loading="guardando" @click="crear">Guardar</UButton>
          </div>
        </template>
      </UCard>
    </UModal>

    <!-- Modal amortización -->
    <UModal v-model="modalAmort" :ui="{ width: 'sm:max-w-3xl' }">
      <UCard v-if="prestamoAmort">
        <template #header>
          <div class="flex items-center justify-between gap-2">
            <div>
              <h3 class="font-semibold text-gray-900 dark:text-white">{{ prestamoAmort.nombre }}</h3>
              <p class="text-xs text-gray-500 mt-0.5">
                Tasa {{ (prestamoAmort.tasa_interes! * 100).toFixed(2) }}% anual ·
                Cuota {{ formatMoneda(prestamoAmort.cuota_mensual!, prestamoAmort.moneda) }} ·
                {{ tablaAmort.length }} cuotas restantes
              </p>
            </div>
            <div class="text-right shrink-0">
              <p class="text-xs text-gray-400">Total intereses</p>
              <p class="text-sm font-bold text-red-500">{{ formatMoneda(totalIntereses, prestamoAmort.moneda) }}</p>
            </div>
          </div>
        </template>

        <!-- Gráfica de balance -->
        <div class="h-40 mb-4">
          <Line :data="chartAmort" :options="chartAmortOptions" />
        </div>

        <!-- Tabla de amortización -->
        <div class="overflow-x-auto max-h-72 border rounded-lg">
          <table class="min-w-full text-xs">
            <thead class="sticky top-0 bg-white dark:bg-gray-900">
              <tr class="border-b border-gray-200 dark:border-gray-700">
                <th class="text-left py-2 px-3 text-gray-500 font-medium">#</th>
                <th class="text-right py-2 px-3 text-gray-500 font-medium">Cuota</th>
                <th class="text-right py-2 px-3 text-gray-500 font-medium">Capital</th>
                <th class="text-right py-2 px-3 text-gray-500 font-medium">Intereses</th>
                <th class="text-right py-2 px-3 text-gray-500 font-medium">Saldo</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="(fila, i) in tablaAmort"
                :key="i"
                class="border-b border-gray-100 dark:border-gray-800"
                :class="i % 2 === 0 ? '' : 'bg-gray-50 dark:bg-gray-800/30'"
              >
                <td class="py-1.5 px-3 text-gray-500">{{ fila.cuota }}</td>
                <td class="text-right py-1.5 px-3 tabular-nums">{{ formatMoneda(fila.pago, prestamoAmort.moneda) }}</td>
                <td class="text-right py-1.5 px-3 tabular-nums text-green-600 dark:text-green-400">{{ formatMoneda(fila.capital, prestamoAmort.moneda) }}</td>
                <td class="text-right py-1.5 px-3 tabular-nums text-red-500">{{ formatMoneda(fila.interes, prestamoAmort.moneda) }}</td>
                <td class="text-right py-1.5 px-3 tabular-nums font-medium">{{ formatMoneda(fila.saldo, prestamoAmort.moneda) }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <template #footer>
          <div class="flex justify-end">
            <UButton variant="ghost" @click="modalAmort = false">Cerrar</UButton>
          </div>
        </template>
      </UCard>
    </UModal>
  </div>
</template>

<script setup lang="ts">
import { Line } from 'vue-chartjs'
import { Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Filler } from 'chart.js'
import type { Moneda, Prestamo } from '~/types/api'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Filler)

const { get, post } = useApi()
const { formatMoneda } = useCurrency()
const { resolver: resolverClienteId } = useClienteId()

const loading = ref(true)
const prestamos = ref<Prestamo[]>([])
const modalNuevo = ref(false)
const guardando = ref(false)
let clienteId = 0

const form = reactive({
  nombre: '', saldo_actual: 0, cuota_mensual: undefined as number | undefined,
  cuotas_pagadas: undefined as number | undefined, cuotas_totales: undefined as number | undefined,
  tasa_interes: undefined as number | undefined, moneda: 'CRC' as Moneda,
})

// Amortización
const modalAmort = ref(false)
const prestamoAmort = ref<Prestamo | null>(null)

interface FilaAmort { cuota: number; pago: number; capital: number; interes: number; saldo: number }

const tablaAmort = computed<FilaAmort[]>(() => {
  const p = prestamoAmort.value
  if (!p?.tasa_interes || !p.cuota_mensual || !p.saldo_actual) return []
  const tasaMensual = p.tasa_interes / 12
  let saldo = p.saldo_actual
  const filas: FilaAmort[] = []
  let cuotaNum = (p.cuotas_pagadas ?? 0) + 1
  const MAX = 600 // máximo 50 años para no colgarse
  while (saldo > 0.01 && filas.length < MAX) {
    const interes = saldo * tasaMensual
    const capital = Math.min(p.cuota_mensual - interes, saldo)
    saldo = Math.max(saldo - capital, 0)
    filas.push({
      cuota: cuotaNum++,
      pago: capital + interes,
      capital: Math.max(capital, 0),
      interes,
      saldo,
    })
  }
  return filas
})

const totalIntereses = computed(() => tablaAmort.value.reduce((s, f) => s + f.interes, 0))

const chartAmort = computed(() => ({
  labels: tablaAmort.value.map(f => `#${f.cuota}`),
  datasets: [
    {
      label: 'Saldo',
      data: tablaAmort.value.map(f => f.saldo),
      borderColor: '#6366f1',
      backgroundColor: 'rgba(99,102,241,0.1)',
      fill: true,
      tension: 0.3,
      pointRadius: 0,
    },
  ],
}))

const chartAmortOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: { legend: { display: false }, tooltip: { mode: 'index' as const } },
  scales: {
    x: { display: false },
    y: {
      ticks: {
        callback: (v: any) => {
          const m = prestamoAmort.value?.moneda ?? 'CRC'
          if (m === 'CRC') return '₡' + (v / 1_000_000).toFixed(1) + 'M'
          return '$' + (v / 1_000).toFixed(0) + 'k'
        },
      },
    },
  },
}

function abrirAmortizacion(p: Prestamo) {
  prestamoAmort.value = p
  modalAmort.value = true
}

async function cargar() {
  prestamos.value = await get<Prestamo[]>(`/prestamos/${clienteId}`)
  loading.value = false
}

async function crear() {
  guardando.value = true
  try {
    const p = await post<Prestamo>(`/prestamos/${clienteId}`, form)
    prestamos.value.unshift(p)
    modalNuevo.value = false
  } finally {
    guardando.value = false
  }
}

onMounted(async () => {
  clienteId = await resolverClienteId()
  if (clienteId) await cargar()
  else loading.value = false
})
</script>
