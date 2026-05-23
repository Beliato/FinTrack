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
      <TarjetaBolsillo
        v-for="b in bolsillos"
        :key="b.id"
        :bolsillo="b"
        :meta-objetivo="metaPorBolsillo.get(b.id)?.valor_objetivo ?? undefined"
        :meta-nombre="metaPorBolsillo.get(b.id)?.nombre"
      />
    </div>

    <EmptyState
      v-else
      icon="i-heroicons-banknotes"
      title="Sin bolsillos de ahorro"
      description="Creá tu primer bolsillo para organizar y hacer seguimiento de tus ahorros."
      action="Nuevo bolsillo"
      action-icon="i-heroicons-plus"
      @action="modalNuevo = true"
    />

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
import type { Bolsillo, Moneda, Meta } from '~/types/api'

const { get, post } = useApi()
const { resolver: resolverClienteId } = useClienteId()

const loading = ref(true)
const bolsillos = ref<Bolsillo[]>([])
const metas = ref<Meta[]>([])
const modalNuevo = ref(false)
const nuevoNombre = ref('')
const nuevaMoneda = ref<Moneda>('CRC')
const guardando = ref(false)

let clienteId = 0

const metaPorBolsillo = computed(() => {
  const mapa = new Map<number, Meta>()
  for (const m of metas.value) {
    if (m.bolsillo_id != null && m.valor_objetivo) mapa.set(m.bolsillo_id, m)
  }
  return mapa
})

async function cargar() {
  const [bols, ms] = await Promise.all([
    get<Bolsillo[]>(`/ahorros/${clienteId}`),
    get<Meta[]>(`/metas/${clienteId}`).catch(() => [] as Meta[]),
  ])
  bolsillos.value = bols
  metas.value = ms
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
