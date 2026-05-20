<template>
  <div class="p-6 space-y-6">
    <div class="flex items-center justify-between">
      <h1 class="text-2xl font-bold text-gray-900 dark:text-white">Préstamos</h1>
      <UButton icon="i-heroicons-plus" size="sm" @click="modalNuevo = true">Agregar préstamo</UButton>
    </div>

    <div v-if="loading" class="flex justify-center py-12" role="status" aria-label="Cargando préstamos">
      <UIcon name="i-heroicons-arrow-path" class="w-8 h-8 animate-spin text-primary-500" aria-hidden="true" />
    </div>

    <div v-else class="grid grid-cols-1 lg:grid-cols-2 gap-4">
      <UCard v-for="p in prestamos" :key="p.id">
        <div class="space-y-3">
          <div class="flex items-start justify-between">
            <h3 class="text-sm font-semibold text-gray-900 dark:text-white">{{ p.nombre }}</h3>
            <UBadge :color="p.moneda === 'CRC' ? 'blue' : 'green'" variant="subtle" size="xs">{{ p.moneda }}</UBadge>
          </div>
          <div class="grid grid-cols-2 gap-3 text-sm">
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
          <UProgress v-if="p.cuotas_pagadas != null && p.cuotas_totales" :value="(p.cuotas_pagadas / p.cuotas_totales) * 100" :aria-label="`${p.nombre}: ${p.cuotas_pagadas} de ${p.cuotas_totales} cuotas pagadas`" />
        </div>
      </UCard>
    </div>

    <UAlert v-if="!loading && !prestamos.length" color="blue" icon="i-heroicons-information-circle" description="No hay préstamos registrados." />

    <!-- Modal nuevo préstamo -->
    <UModal v-model="modalNuevo">
      <UCard>
        <template #header><h3 class="font-semibold">Agregar préstamo</h3></template>
        <div class="space-y-3">
          <UFormField label="Nombre"><UInput v-model="form.nombre" class="w-full" /></UFormField>
          <UFormField label="Saldo actual"><UInput v-model.number="form.saldo_actual" type="number" class="w-full" /></UFormField>
          <UFormField label="Cuota mensual"><UInput v-model.number="form.cuota_mensual" type="number" class="w-full" /></UFormField>
          <div class="grid grid-cols-2 gap-3">
            <UFormField label="Cuotas pagadas"><UInput v-model.number="form.cuotas_pagadas" type="number" class="w-full" /></UFormField>
            <UFormField label="Cuotas totales"><UInput v-model.number="form.cuotas_totales" type="number" class="w-full" /></UFormField>
          </div>
          <UFormField label="Tasa de interés (ej: 0.0711)"><UInput v-model.number="form.tasa_interes" type="number" step="0.0001" class="w-full" /></UFormField>
          <UFormField label="Moneda">
            <USelect v-model="form.moneda" :options="[{ label: 'Colones (₡)', value: 'CRC' }, { label: 'Dólares ($)', value: 'USD' }]" class="w-full" />
          </UFormField>
        </div>
        <template #footer>
          <div class="flex justify-end gap-2">
            <UButton variant="ghost" @click="modalNuevo = false">Cancelar</UButton>
            <UButton :loading="guardando" @click="crear">Guardar</UButton>
          </div>
        </template>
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
let clienteId = 0

const form = reactive({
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

onMounted(async () => {
  clienteId = await resolverClienteId()
  if (clienteId) await cargar()
  else loading.value = false
})
</script>
