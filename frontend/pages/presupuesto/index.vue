<template>
  <div class="p-4 sm:p-6 space-y-4 sm:space-y-6">
    <div class="flex items-center justify-between">
      <h1 class="text-xl sm:text-2xl font-bold text-gray-900 dark:text-white">Presupuesto</h1>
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

    <EmptyState
      v-else-if="!presupuestos.length"
      icon="i-heroicons-rocket-launch"
      title="Crea tu primer presupuesto"
      description="Te guiamos en 3 pasos: tus ingresos, tus gastos fijos y listo. También puedes crearlo manualmente con el botón Nuevo año."
      action="Comenzar (3 pasos)"
      action-icon="i-heroicons-sparkles"
      @action="navigateTo('/onboarding')"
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
        <div class="space-y-4">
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

          <!-- Toggle vacío / plantilla -->
          <div class="grid grid-cols-2 gap-2 pt-1">
            <button
              class="flex flex-col items-center gap-1.5 p-3 rounded-lg border-2 transition-colors text-sm"
              :class="!formNuevo.usarPlantilla
                ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20 text-primary-700 dark:text-primary-300'
                : 'border-gray-200 dark:border-gray-700 text-gray-500 hover:border-gray-300'"
              @click="formNuevo.usarPlantilla = false"
            >
              <UIcon name="i-heroicons-document" class="w-5 h-5" />
              <span class="font-medium">Vacío</span>
              <span class="text-xs opacity-70">Agrego los rubros yo</span>
            </button>
            <button
              class="flex flex-col items-center gap-1.5 p-3 rounded-lg border-2 transition-colors text-sm"
              :class="formNuevo.usarPlantilla
                ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20 text-primary-700 dark:text-primary-300'
                : 'border-gray-200 dark:border-gray-700 text-gray-500 hover:border-gray-300'"
              @click="formNuevo.usarPlantilla = true"
            >
              <UIcon name="i-heroicons-sparkles" class="w-5 h-5" />
              <span class="font-medium">Desde plantilla</span>
              <span class="text-xs opacity-70">Rubros típicos ya incluidos</span>
            </button>
          </div>

          <p v-if="formNuevo.usarPlantilla" class="text-xs text-gray-500 dark:text-gray-400 bg-gray-50 dark:bg-gray-800 rounded-lg p-3">
            Se crearán las 13 categorías con rubros predefinidos (ingresos, vivienda, servicios, alimentación, etc.).
            Podés editar, agregar o eliminar cualquier rubro después.
          </p>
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

const { get, put, post } = useApi()
const { resolver: resolverClienteId } = useClienteId()

const loading = ref(true)
const presupuestos = ref<Presupuesto[]>([])
const clienteId = ref(0)
const modalNuevo = ref(false)
const creando = ref(false)

const formNuevo = reactive({
  anio: new Date().getFullYear(),
  moneda: 'CRC' as Moneda,
  usarPlantilla: true,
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
    let nuevo: Presupuesto
    if (formNuevo.usarPlantilla) {
      nuevo = await post<Presupuesto>(
        `/presupuesto/${clienteId.value}/${formNuevo.anio}/desde-plantilla?moneda=${formNuevo.moneda}`,
        {}
      )
    } else {
      nuevo = await put<Presupuesto>(`/presupuesto/${clienteId.value}/${formNuevo.anio}`, {
        anio: formNuevo.anio,
        moneda: formNuevo.moneda,
        categorias: [],
      })
    }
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
