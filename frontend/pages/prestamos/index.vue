<template>
  <div class="p-4 sm:p-6 space-y-4 sm:space-y-6">
    <div class="flex items-center justify-between">
      <h1 class="text-xl sm:text-2xl font-bold text-gray-900 dark:text-white">Préstamos</h1>
      <UButton icon="i-heroicons-plus" size="sm" @click="modalNuevo = true">Agregar préstamo</UButton>
    </div>

    <div v-if="loading" class="flex justify-center py-12">
      <UIcon name="i-heroicons-arrow-path" class="w-8 h-8 animate-spin text-primary-500" />
    </div>

    <div v-else-if="prestamos.length" class="grid grid-cols-1 lg:grid-cols-2 gap-4">
      <UCard v-for="p in prestamos" :key="p.id">
        <div class="flex gap-4">
          <!-- SVG Ring -->
          <div v-if="pctPagado(p) !== null" class="relative shrink-0 flex items-center justify-center" style="width:72px;height:72px">
            <svg width="72" height="72" viewBox="0 0 72 72" class="-rotate-90" aria-hidden="true">
              <circle cx="36" cy="36" r="28" fill="none" stroke="currentColor" stroke-width="6"
                class="text-gray-100 dark:text-gray-800" />
              <circle
                cx="36" cy="36" r="28" fill="none" stroke="currentColor" stroke-width="6"
                stroke-linecap="round"
                :stroke-dasharray="circumference"
                :stroke-dashoffset="dashOffset(pctPagado(p)!)"
                class="transition-all duration-700"
                :class="pctPagado(p)! >= 100 ? 'text-green-500' : pctPagado(p)! >= 60 ? 'text-primary-500' : 'text-orange-400'"
              />
            </svg>
            <div class="absolute inset-0 flex flex-col items-center justify-center">
              <span class="text-sm font-bold text-gray-900 dark:text-white leading-none">{{ pctPagado(p) }}%</span>
              <span class="text-[9px] text-gray-400 leading-none mt-0.5">pagado</span>
            </div>
          </div>
          <!-- Ícono simple cuando no hay cuotas -->
          <div v-else class="shrink-0 flex items-center justify-center w-12 h-12 rounded-full bg-gray-100 dark:bg-gray-800">
            <UIcon name="i-heroicons-building-library" class="w-6 h-6 text-gray-500 dark:text-gray-400" />
          </div>

          <!-- Info -->
          <div class="flex-1 min-w-0 space-y-2">
            <div class="flex items-start justify-between gap-2">
              <h3 class="text-sm font-semibold text-gray-900 dark:text-white leading-snug">{{ p.nombre }}</h3>
              <UBadge :color="p.moneda === 'CRC' ? 'blue' : 'green'" variant="subtle" size="xs" class="shrink-0">
                {{ p.moneda }}
              </UBadge>
            </div>

            <p class="text-xl font-bold text-gray-900 dark:text-white">
              {{ formatMoneda(p.saldo_actual, p.moneda) }}
              <span class="text-xs font-normal text-gray-400 ml-1">saldo actual</span>
            </p>

            <div class="grid grid-cols-2 gap-x-4 gap-y-1 text-xs">
              <div v-if="p.cuota_mensual">
                <p class="text-gray-400">Cuota mensual</p>
                <p class="font-semibold text-gray-700 dark:text-gray-300">{{ formatMoneda(p.cuota_mensual, p.moneda) }}</p>
              </div>
              <div v-if="p.tasa_interes">
                <p class="text-gray-400">Tasa</p>
                <p class="font-semibold text-gray-700 dark:text-gray-300">{{ (p.tasa_interes * 100).toFixed(2) }}%</p>
              </div>
              <div v-if="p.cuotas_pagadas != null && p.cuotas_totales">
                <p class="text-gray-400">Cuotas</p>
                <p class="font-semibold text-gray-700 dark:text-gray-300">{{ p.cuotas_pagadas }} / {{ p.cuotas_totales }}</p>
              </div>
              <div v-if="mesesRestantes(p) !== null">
                <p class="text-gray-400">Faltan</p>
                <p class="font-semibold" :class="mesesRestantes(p)! <= 6 ? 'text-green-600 dark:text-green-400' : 'text-gray-700 dark:text-gray-300'">
                  {{ mesesRestantes(p) }} {{ mesesRestantes(p) === 1 ? 'mes' : 'meses' }}
                </p>
              </div>
            </div>

            <UButton
              v-if="p.tasa_interes && p.cuota_mensual && p.saldo_actual > 0"
              size="xs"
              color="gray"
              variant="outline"
              icon="i-heroicons-table-cells"
              @click="verAmortizacion(p)"
            >
              Ver amortización
            </UButton>
          </div>
        </div>
      </UCard>
    </div>

    <EmptyState
      v-else-if="!loading"
      icon="i-heroicons-building-library"
      title="Sin préstamos registrados"
      description="Agregá tus préstamos para hacer seguimiento del saldo, cuotas e intereses."
      action="Agregar préstamo"
      action-icon="i-heroicons-plus"
      @action="modalNuevo = true"
    />

    <!-- Modal nuevo préstamo -->
    <UModal v-model="modalNuevo">
      <UCard>
        <template #header><h3 class="font-semibold">Agregar préstamo</h3></template>
        <div class="space-y-3">
          <div>
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Nombre</label>
            <UInput v-model="form.nombre" class="w-full" placeholder="Ej: Hipoteca, Auto" />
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
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Tasa de interés (ej: 0.0711)</label>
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
      <UCard v-if="prestamAmort">
        <template #header>
          <div class="flex items-center justify-between">
            <h3 class="font-semibold">Amortización — {{ prestamAmort.nombre }}</h3>
            <UButton icon="i-heroicons-x-mark" variant="ghost" color="gray" size="xs" @click="modalAmort = false" />
          </div>
        </template>

        <div class="grid grid-cols-3 gap-3 mb-4">
          <div class="bg-gray-50 dark:bg-gray-800 rounded-lg p-3 text-center">
            <p class="text-xs text-gray-500 mb-1">Capital</p>
            <p class="text-sm font-bold text-gray-900 dark:text-white">{{ formatMoneda(totalCapital, prestamAmort.moneda) }}</p>
          </div>
          <div class="bg-red-50 dark:bg-red-900/20 rounded-lg p-3 text-center">
            <p class="text-xs text-gray-500 mb-1">Interés total</p>
            <p class="text-sm font-bold text-red-600 dark:text-red-400">{{ formatMoneda(totalInteres, prestamAmort.moneda) }}</p>
          </div>
          <div class="bg-blue-50 dark:bg-blue-900/20 rounded-lg p-3 text-center">
            <p class="text-xs text-gray-500 mb-1">Costo total</p>
            <p class="text-sm font-bold text-blue-600 dark:text-blue-400">{{ formatMoneda(totalCapital + totalInteres, prestamAmort.moneda) }}</p>
          </div>
        </div>

        <div class="h-48 mb-4">
          <LineaAhorro :datos="graficaAmort" label="Saldo restante" :moneda="prestamAmort.moneda" />
        </div>

        <div class="overflow-auto max-h-64 text-xs">
          <table class="w-full">
            <thead class="sticky top-0 bg-white dark:bg-gray-900">
              <tr class="border-b border-gray-200 dark:border-gray-700">
                <th class="text-left py-2 pr-3 font-medium text-gray-500">#</th>
                <th class="text-right py-2 pr-3 font-medium text-gray-500">Capital</th>
                <th class="text-right py-2 pr-3 font-medium text-gray-500">Interés</th>
                <th class="text-right py-2 font-medium text-gray-500">Saldo</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="fila in tablaAmort"
                :key="fila.n"
                class="border-b border-gray-100 dark:border-gray-800"
                :class="fila.n <= (prestamAmort!.cuotas_pagadas ?? 0) ? 'opacity-40' : ''"
              >
                <td class="py-1.5 pr-3 text-gray-500 font-medium">{{ fila.n }}</td>
                <td class="py-1.5 pr-3 text-right text-green-600 dark:text-green-400">{{ formatMoneda(fila.capital, prestamAmort!.moneda) }}</td>
                <td class="py-1.5 pr-3 text-right text-red-500 dark:text-red-400">{{ formatMoneda(fila.interes, prestamAmort!.moneda) }}</td>
                <td class="py-1.5 text-right font-semibold text-gray-900 dark:text-white">{{ formatMoneda(fila.saldo, prestamAmort!.moneda) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </UCard>
    </UModal>
  </div>
</template>

<script setup lang="ts">
import type { Moneda, Prestamo } from '~/types/api'

const { get, post } = useApi()
const { formatMoneda } = useCurrency()
const { resolver: resolverClienteId } = useClienteId()

const loading = ref(true)
const prestamos = ref<Prestamo[]>([])
const modalNuevo = ref(false)
const guardando = ref(false)
const modalAmort = ref(false)
const prestamAmort = ref<Prestamo | null>(null)
let clienteId = 0

// SVG ring: r=28 → circumference ≈ 175.93
const circumference = 2 * Math.PI * 28

function dashOffset(pct: number): number {
  return circumference * (1 - Math.min(100, pct) / 100)
}

function pctPagado(p: Prestamo): number | null {
  if (p.cuotas_pagadas == null || !p.cuotas_totales) return null
  return Math.round((p.cuotas_pagadas / p.cuotas_totales) * 100)
}

function mesesRestantes(p: Prestamo): number | null {
  if (p.cuotas_pagadas == null || !p.cuotas_totales) return null
  return p.cuotas_totales - p.cuotas_pagadas
}

const form = reactive({
  // undefined (no null) porque UInput de Nuxt UI no acepta null; al enviar,
  // JSON.stringify omite las claves undefined y el backend las toma como opcionales.
  nombre: '', saldo_actual: 0, cuota_mensual: undefined as number | undefined,
  cuotas_pagadas: undefined as number | undefined, cuotas_totales: undefined as number | undefined,
  tasa_interes: undefined as number | undefined, moneda: 'CRC' as Moneda,
})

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

// ── Amortización ────────────────────────────────────────────────────────────

interface FilaAmort { n: number; capital: number; interes: number; saldo: number }

const tablaAmort = computed<FilaAmort[]>(() => {
  const p = prestamAmort.value
  if (!p || !p.tasa_interes || !p.cuota_mensual) return []
  const tasaMensual = p.tasa_interes / 12
  let saldo = p.saldo_actual
  const filas: FilaAmort[] = []
  let n = (p.cuotas_pagadas ?? 0) + 1
  const maxCuotas = p.cuotas_totales ?? 360
  while (saldo > 0.01 && filas.length < maxCuotas) {
    const interes = saldo * tasaMensual
    const capital = Math.min(p.cuota_mensual - interes, saldo)
    saldo = Math.max(0, saldo - capital)
    filas.push({ n, capital: Math.max(0, capital), interes, saldo })
    n++
  }
  return filas
})

const totalInteres = computed(() => tablaAmort.value.reduce((s, f) => s + f.interes, 0))
const totalCapital = computed(() => prestamAmort.value?.saldo_actual ?? 0)

const graficaAmort = computed(() =>
  tablaAmort.value.map(f => ({ fecha: `C${f.n}`, monto: f.saldo }))
)

function verAmortizacion(p: Prestamo) {
  prestamAmort.value = p
  modalAmort.value = true
}

onMounted(async () => {
  clienteId = await resolverClienteId()
  if (clienteId) await cargar()
  else loading.value = false
})
</script>
