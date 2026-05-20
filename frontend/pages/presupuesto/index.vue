<template>
  <div class="p-6 space-y-6">
    <div class="flex items-center justify-between">
      <h1 class="text-2xl font-bold text-gray-900 dark:text-white">Presupuesto</h1>
      <UButton icon="i-heroicons-plus" size="sm" @click="modalNuevo = true">
        Nuevo año
      </UButton>
    </div>

    <div v-if="loading" class="flex justify-center py-12" role="status" aria-label="Cargando presupuestos">
      <UIcon name="i-heroicons-arrow-path" class="w-8 h-8 animate-spin text-primary-500" aria-hidden="true" />
    </div>

    <UAlert
      v-else-if="!clienteId"
      color="amber"
      icon="i-heroicons-exclamation-triangle"
      description="Selecciona un cliente primero."
    />

    <UAlert
      v-else-if="!presupuestos.length"
      color="blue"
      icon="i-heroicons-information-circle"
      title="Sin presupuesto"
      description="Este cliente no tiene ningún presupuesto creado aún. Usa el botón Nuevo año para crear el primero."
    />

    <div v-else class="flex flex-wrap gap-4">
      <NuxtLink
        v-for="p in presupuestos"
        :key="p.anio"
        :to="`/presupuesto/${p.anio}`"
      >
        <UCard class="hover:shadow-md transition-shadow cursor-pointer w-40 text-center">
          <p class="text-2xl font-bold text-primary-600 dark:text-primary-400">{{ p.anio }}</p>
          <UBadge :color="p.moneda === 'CRC' ? 'blue' : 'green'" variant="subtle" size="xs" class="mt-1">
            {{ p.moneda }}
          </UBadge>
          <p class="text-xs text-gray-400 dark:text-gray-500 mt-1">Ver presupuesto</p>
        </UCard>
      </NuxtLink>
    </div>

    <!-- Modal nuevo año -->
    <UModal v-model="modalNuevo">
      <UCard>
        <template #header>
          <h3 class="font-semibold">Crear presupuesto</h3>
        </template>
        <div class="space-y-3">
          <UFormGroup label="Año">
            <UInput v-model.number="formNuevo.anio" type="number" :placeholder="String(new Date().getFullYear())" class="w-full" />
          </UFormGroup>
          <UFormGroup label="Moneda">
            <USelect
              v-model="formNuevo.moneda"
              :options="[{ label: 'Colones (₡)', value: 'CRC' }, { label: 'Dólares ($)', value: 'USD' }]"
              class="w-full"
            />
          </UFormGroup>
        </div>
        <template #footer>
          <div class="flex justify-end gap-2">
            <UButton color="gray" variant="outline" @click="modalNuevo = false">Cancelar</UButton>
            <UButton :loading="creando" :disabled="!formNuevo.anio" @click="crearPresupuesto">
              Crear
            </UButton>
          </div>
        </template>
      </UCard>
    </UModal>
  </div>
</template>

<script setup lang="ts">
import type { Moneda, Presupuesto } from '~/types/api'

const { get, put } = useApi()
const { resolver: resolverClienteId } = useClienteId()

const loading = ref(true)
const presupuestos = ref<Presupuesto[]>([])
const clienteId = ref(0)
const modalNuevo = ref(false)
const creando = ref(false)

const formNuevo = reactive({
  anio: new Date().getFullYear(),
  moneda: 'CRC' as Moneda,
})

async function cargar() {
  try {
    presupuestos.value = await get<Presupuesto[]>(`/presupuesto/${clienteId.value}/lista`)
  } finally {
    loading.value = false
  }
}

async function crearPresupuesto() {
  if (!formNuevo.anio) return
  creando.value = true
  try {
    const nuevo = await put<Presupuesto>(`/presupuesto/${clienteId.value}/${formNuevo.anio}`, {
      anio: formNuevo.anio,
      moneda: formNuevo.moneda,
      categorias: [],
    })
    presupuestos.value.unshift(nuevo)
    presupuestos.value.sort((a, b) => b.anio - a.anio)
    modalNuevo.value = false
    navigateTo(`/presupuesto/${formNuevo.anio}`)
  } finally {
    creando.value = false
  }
}

onMounted(async () => {
  clienteId.value = await resolverClienteId()
  if (clienteId.value) await cargar()
  else loading.value = false
})
</script>
