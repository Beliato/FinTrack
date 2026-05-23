<template>
  <div class="p-4 sm:p-6 space-y-4 sm:space-y-6">
    <div>
      <h1 class="text-xl sm:text-2xl font-bold text-gray-900 dark:text-white">Situación Financiera</h1>
      <p class="text-sm text-gray-500 dark:text-gray-400 mt-1">Patrimonio neto = Ahorros − Deudas</p>
    </div>

    <div v-if="loading" class="flex justify-center py-16">
      <UIcon name="i-heroicons-arrow-path" class="w-8 h-8 animate-spin text-primary-500" />
    </div>

    <template v-else-if="clienteId">
      <!-- Resumen ejecutivo -->
      <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 sm:gap-4">
        <!-- Total ahorros -->
        <UCard>
          <div class="text-center space-y-1">
            <div class="p-2 bg-green-50 dark:bg-green-900/20 rounded-full w-10 h-10 flex items-center justify-center mx-auto">
              <UIcon name="i-heroicons-banknotes" class="w-5 h-5 text-green-600 dark:text-green-400" />
            </div>
            <p class="text-xs text-gray-500 dark:text-gray-400 font-medium uppercase tracking-wide">Total Ahorros</p>
            <div class="space-y-0.5">
              <p v-if="totalAhorrosCRC > 0" class="text-lg font-bold text-green-600 dark:text-green-400">
                {{ fmt(totalAhorrosCRC, 'CRC') }}
              </p>
              <p v-if="totalAhorrosUSD > 0" class="text-lg font-bold text-green-600 dark:text-green-400">
                {{ fmt(totalAhorrosUSD, 'USD') }}
              </p>
              <p v-if="totalAhorrosCRC === 0 && totalAhorrosUSD === 0" class="text-gray-400 text-sm">₡0</p>
            </div>
          </div>
        </UCard>

        <!-- Total deudas -->
        <UCard>
          <div class="text-center space-y-1">
            <div class="p-2 bg-red-50 dark:bg-red-900/20 rounded-full w-10 h-10 flex items-center justify-center mx-auto">
              <UIcon name="i-heroicons-building-library" class="w-5 h-5 text-red-600 dark:text-red-400" />
            </div>
            <p class="text-xs text-gray-500 dark:text-gray-400 font-medium uppercase tracking-wide">Total Deudas</p>
            <div class="space-y-0.5">
              <p v-if="totalDeudaCRC > 0" class="text-lg font-bold text-red-600 dark:text-red-400">
                {{ fmt(totalDeudaCRC, 'CRC') }}
              </p>
              <p v-if="totalDeudaUSD > 0" class="text-lg font-bold text-red-600 dark:text-red-400">
                {{ fmt(totalDeudaUSD, 'USD') }}
              </p>
              <p v-if="totalDeudaCRC === 0 && totalDeudaUSD === 0" class="text-gray-400 text-sm">₡0</p>
            </div>
          </div>
        </UCard>

        <!-- Patrimonio neto -->
        <UCard :class="patrimonioNeto >= 0 ? 'ring-2 ring-green-400 dark:ring-green-600' : 'ring-2 ring-red-400 dark:ring-red-600'">
          <div class="text-center space-y-1">
            <div
              class="p-2 rounded-full w-10 h-10 flex items-center justify-center mx-auto"
              :class="patrimonioNeto >= 0 ? 'bg-green-50 dark:bg-green-900/20' : 'bg-red-50 dark:bg-red-900/20'"
            >
              <UIcon
                :name="patrimonioNeto >= 0 ? 'i-heroicons-arrow-trending-up' : 'i-heroicons-arrow-trending-down'"
                class="w-5 h-5"
                :class="patrimonioNeto >= 0 ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'"
              />
            </div>
            <p class="text-xs text-gray-500 dark:text-gray-400 font-medium uppercase tracking-wide">Patrimonio Neto (CRC)</p>
            <p class="text-xl font-bold" :class="patrimonioNeto >= 0 ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'">
              {{ fmt(Math.abs(patrimonioNeto), 'CRC') }}
            </p>
            <p class="text-xs" :class="patrimonioNeto >= 0 ? 'text-green-500' : 'text-red-500'">
              {{ patrimonioNeto >= 0 ? 'Posición positiva' : 'Posición negativa' }}
            </p>
          </div>
        </UCard>
      </div>

      <!-- Detalle bolsillos -->
      <UCard v-if="bolsillos.length">
        <template #header>
          <div class="flex items-center justify-between">
            <h2 class="text-sm font-semibold text-gray-700 dark:text-gray-300">Bolsillos de Ahorro</h2>
            <NuxtLink to="/ahorros" class="text-xs text-primary-500 hover:text-primary-700">Ver todos</NuxtLink>
          </div>
        </template>
        <div class="divide-y divide-gray-100 dark:divide-gray-800">
          <div v-for="b in bolsillos" :key="b.id" class="flex items-center justify-between py-2.5">
            <div class="flex items-center gap-2">
              <div class="w-2 h-2 rounded-full bg-green-400" />
              <span class="text-sm text-gray-700 dark:text-gray-300">{{ b.nombre }}</span>
            </div>
            <span class="text-sm font-semibold text-green-600 dark:text-green-400">
              {{ fmt(b.saldo_actual, b.moneda) }}
            </span>
          </div>
        </div>
      </UCard>

      <!-- Detalle préstamos -->
      <UCard v-if="prestamos.length">
        <template #header>
          <div class="flex items-center justify-between">
            <h2 class="text-sm font-semibold text-gray-700 dark:text-gray-300">Préstamos Activos</h2>
            <NuxtLink to="/prestamos" class="text-xs text-primary-500 hover:text-primary-700">Ver todos</NuxtLink>
          </div>
        </template>
        <div class="divide-y divide-gray-100 dark:divide-gray-800">
          <div v-for="p in prestamos" :key="p.id" class="flex items-center justify-between py-2.5">
            <div class="flex items-center gap-2">
              <div class="w-2 h-2 rounded-full bg-red-400" />
              <span class="text-sm text-gray-700 dark:text-gray-300">{{ p.nombre }}</span>
            </div>
            <span class="text-sm font-semibold text-red-600 dark:text-red-400">
              {{ fmt(p.saldo_actual, p.moneda) }}
            </span>
          </div>
        </div>
      </UCard>

      <UAlert v-if="!bolsillos.length && !prestamos.length" color="blue" icon="i-heroicons-information-circle" description="No hay datos de ahorros ni préstamos registrados aún." />
    </template>

    <UAlert v-else color="amber" icon="i-heroicons-user-circle" title="Sin cliente seleccionado" description="Seleccioná un cliente para ver su situación financiera." />
  </div>
</template>

<script setup lang="ts">
import type { Bolsillo, Prestamo } from '~/types/api'

const { get } = useApi()
const { formatMoneda } = useCurrency()
const { resolver: resolverClienteId } = useClienteId()

const loading = ref(true)
const bolsillos = ref<Bolsillo[]>([])
const prestamos = ref<Prestamo[]>([])
let clienteId = 0

function fmt(v: number, moneda: string) {
  return formatMoneda(v, moneda as 'CRC' | 'USD')
}

const totalAhorrosCRC = computed(() =>
  bolsillos.value.filter(b => b.moneda === 'CRC').reduce((s, b) => s + b.saldo_actual, 0)
)
const totalAhorrosUSD = computed(() =>
  bolsillos.value.filter(b => b.moneda === 'USD').reduce((s, b) => s + b.saldo_actual, 0)
)
const totalDeudaCRC = computed(() =>
  prestamos.value.filter(p => p.moneda === 'CRC').reduce((s, p) => s + p.saldo_actual, 0)
)
const totalDeudaUSD = computed(() =>
  prestamos.value.filter(p => p.moneda === 'USD').reduce((s, p) => s + p.saldo_actual, 0)
)

// Patrimonio en CRC (USD se convierte a CRC a tipo de cambio referencial 520)
const TC = 520
const patrimonioNeto = computed(() =>
  (totalAhorrosCRC.value + totalAhorrosUSD.value * TC) -
  (totalDeudaCRC.value + totalDeudaUSD.value * TC)
)

onMounted(async () => {
  clienteId = await resolverClienteId()
  if (clienteId) {
    const [bols, pres] = await Promise.all([
      get<Bolsillo[]>(`/ahorros/${clienteId}`).catch(() => [] as Bolsillo[]),
      get<Prestamo[]>(`/prestamos/${clienteId}`).catch(() => [] as Prestamo[]),
    ])
    bolsillos.value = bols
    prestamos.value = pres
  }
  loading.value = false
})
</script>
