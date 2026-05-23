<template>
  <div class="p-4 sm:p-6 space-y-4 sm:space-y-6">
    <div class="flex items-center justify-between">
      <h1 class="text-xl sm:text-2xl font-bold text-gray-900 dark:text-white">Bolsillos de Ahorro</h1>
      <UButton icon="i-heroicons-plus" size="sm" @click="modalNuevo = true">Nuevo bolsillo</UButton>
    </div>

    <div v-if="loading" class="flex justify-center py-12">
      <UIcon name="i-heroicons-arrow-path" class="w-8 h-8 animate-spin text-primary-500" />
    </div>

    <div v-else-if="bolsillos.length" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3 sm:gap-4">
      <TarjetaBolsillo v-for="b in bolsillos" :key="b.id" :bolsillo="b" />
    </div>

    <UAlert v-else color="blue" icon="i-heroicons-information-circle" description="No hay bolsillos de ahorro aún. Creá el primero." />

    <!-- Modal nuevo bolsillo -->
    <UModal v-model="modalNuevo">
      <UCard>
        <template #header><h3 class="font-semibold">Nuevo bolsillo</h3></template>
        <div class="space-y-4">
          <UFormField label="Nombre">
            <UInput v-model="nuevoNombre" placeholder="Ej: Fondo de Paz" class="w-full" />
          </UFormField>
          <UFormField label="Moneda">
            <USelect v-model="nuevaMoneda" :options="[{ label: 'Colones (₡)', value: 'CRC' }, { label: 'Dólares ($)', value: 'USD' }]" class="w-full" />
          </UFormField>
        </div>
        <template #footer>
          <div class="flex justify-end gap-2">
            <UButton variant="ghost" @click="modalNuevo = false">Cancelar</UButton>
            <UButton :loading="guardando" @click="crearBolsillo">Crear</UButton>
          </div>
        </template>
      </UCard>
    </UModal>
  </div>
</template>

<script setup lang="ts">
import type { Bolsillo, Moneda } from '~/types/api'

const { get, post } = useApi()
const { resolver: resolverClienteId } = useClienteId()

const loading = ref(true)
const bolsillos = ref<Bolsillo[]>([])
const modalNuevo = ref(false)
const nuevoNombre = ref('')
const nuevaMoneda = ref<Moneda>('CRC')
const guardando = ref(false)

let clienteId = 0

async function cargar() {
  bolsillos.value = await get<Bolsillo[]>(`/ahorros/${clienteId}`)
  loading.value = false
}

async function crearBolsillo() {
  if (!nuevoNombre.value) return
  guardando.value = true
  try {
    const b = await post<Bolsillo>(`/ahorros/${clienteId}`, { nombre: nuevoNombre.value, moneda: nuevaMoneda.value })
    bolsillos.value.unshift(b)
    modalNuevo.value = false
    nuevoNombre.value = ''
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
