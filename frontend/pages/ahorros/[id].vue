<template>
  <div class="p-4 sm:p-6 space-y-4 sm:space-y-5">
    <!-- Header -->
    <div class="flex items-start gap-3">
      <NuxtLink to="/ahorros" class="text-gray-400 hover:text-gray-600 mt-0.5 shrink-0" aria-label="Volver a bolsillos de ahorro">
        <UIcon name="i-heroicons-arrow-left" class="w-5 h-5" aria-hidden="true" />
      </NuxtLink>
      <div v-if="ledger" class="min-w-0">
        <h1 class="text-lg sm:text-xl font-bold text-gray-900 dark:text-white leading-tight">{{ ledger.bolsillo.nombre }}</h1>
        <p class="text-sm text-gray-500 dark:text-gray-400">
          Saldo: <span class="font-semibold text-gray-700 dark:text-gray-200">{{ formatMoneda(ledger.bolsillo.saldo_actual, ledger.bolsillo.moneda) }}</span>
        </p>
      </div>
    </div>

    <UButton icon="i-heroicons-plus" size="sm" @click="modalMovimiento = true">Registrar movimiento</UButton>

    <UCard>
      <template #header>
        <h2 class="text-sm font-semibold text-gray-700 dark:text-gray-300">Historial de movimientos</h2>
      </template>

      <div v-if="loading" class="flex justify-center py-8" role="status" aria-label="Cargando movimientos">
        <UIcon name="i-heroicons-arrow-path" class="w-6 h-6 animate-spin text-primary-500" aria-hidden="true" />
      </div>

      <div v-else-if="ledger?.movimientos.length" class="divide-y divide-gray-100 dark:divide-gray-800">
        <div v-for="mov in ledger.movimientos" :key="mov.id" class="flex items-center justify-between py-3 gap-2">
          <div class="min-w-0 flex-1">
            <p class="text-sm text-gray-700 dark:text-gray-300 truncate">{{ mov.descripcion || 'Sin descripción' }}</p>
            <p class="text-xs text-gray-400 dark:text-gray-500">{{ mov.fecha }}</p>
          </div>
          <div class="flex items-center gap-2 shrink-0">
            <span
              class="text-sm font-semibold"
              :class="mov.monto >= 0 ? 'text-green-600' : 'text-red-600'"
              :aria-label="`${mov.monto >= 0 ? 'Depósito' : 'Retiro'}: ${formatMoneda(Math.abs(mov.monto), ledger!.bolsillo.moneda)}`"
            >
              <span aria-hidden="true">{{ mov.monto >= 0 ? '+' : '' }}{{ formatMoneda(mov.monto, ledger!.bolsillo.moneda) }}</span>
            </span>
            <UButton icon="i-heroicons-trash" color="red" variant="ghost" size="xs" :aria-label="`Eliminar movimiento del ${mov.fecha}`" @click="eliminar(mov.id)" />
          </div>
        </div>
      </div>

      <p v-else class="text-sm text-gray-400 dark:text-gray-500 py-4 text-center">Sin movimientos</p>

      <div v-if="ledger && ledger.total_paginas > 1" class="flex justify-center pt-4">
        <UPagination v-model="pagina" :total="ledger.total_paginas" :ui="{ wrapper: 'flex gap-1' }" />
      </div>
    </UCard>

    <!-- Modal movimiento -->
    <UModal v-model="modalMovimiento">
      <UCard>
        <template #header><h3 class="font-semibold">Nuevo movimiento</h3></template>
        <div class="space-y-4">
          <UFormField label="Fecha">
            <UInput v-model="movForm.fecha" type="date" class="w-full" />
          </UFormField>
          <UFormField label="Monto (negativo = retiro)">
            <UInput v-model.number="movForm.monto" type="number" placeholder="50000" class="w-full" />
          </UFormField>
          <UFormField label="Descripción">
            <UInput v-model="movForm.descripcion" placeholder="Ej: Depósito mensual" class="w-full" />
          </UFormField>
        </div>
        <template #footer>
          <div class="flex justify-end gap-2">
            <UButton variant="ghost" @click="modalMovimiento = false">Cancelar</UButton>
            <UButton :loading="guardando" @click="crearMovimiento">Guardar</UButton>
          </div>
        </template>
      </UCard>
    </UModal>
  </div>
</template>

<script setup lang="ts">
import type { LedgerResponse } from '~/types/api'

const route = useRoute()
const bolsilloId = Number(route.params.id)
const { get, post, del } = useApi()
const { formatMoneda } = useCurrency()
const { confirmEliminar } = useConfirm()

const loading = ref(true)
const ledger = ref<LedgerResponse | null>(null)
const modalMovimiento = ref(false)

const pagina = computed({
  get: () => Number(route.query.pagina ?? 1),
  set: (v: number) => navigateTo({ query: { ...route.query, pagina: v > 1 ? v : undefined } }),
})
const guardando = ref(false)
const movForm = reactive({ fecha: new Date().toISOString().slice(0, 10), monto: 0, descripcion: '' })

async function cargar() {
  loading.value = true
  ledger.value = await get<LedgerResponse>(`/ahorros/bolsillo/${bolsilloId}/movimientos?pagina=${pagina.value}`)
  loading.value = false
}

async function crearMovimiento() {
  guardando.value = true
  try {
    await post(`/ahorros/bolsillo/${bolsilloId}/movimientos`, movForm)
    modalMovimiento.value = false
    pagina.value = 1
    await cargar()
  } finally {
    guardando.value = false
  }
}

async function eliminar(movId: number) {
  const mov = ledger.value?.movimientos.find(m => m.id === movId)
  const desc = mov?.descripcion ? `"${mov.descripcion}"` : `del ${mov?.fecha ?? ''}`
  if (!await confirmEliminar(`el movimiento ${desc}`)) return
  await del(`/ahorros/movimiento/${movId}`)
  await cargar()
}

watch(pagina, cargar)
onMounted(cargar)
</script>
