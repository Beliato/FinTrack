<template>
  <div class="p-6 space-y-6">
    <div class="flex items-center justify-between">
      <h1 class="text-2xl font-bold text-gray-900 dark:text-white">Mis Clientes</h1>
      <UButton icon="i-heroicons-plus" size="sm" @click="modalNuevo = true">Nuevo cliente</UButton>
    </div>

    <div v-if="loading" class="flex justify-center py-12" role="status" aria-label="Cargando clientes">
      <UIcon name="i-heroicons-arrow-path" class="w-8 h-8 animate-spin text-primary-500" aria-hidden="true" />
    </div>

    <div v-else class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
      <UCard
        v-for="c in clientes"
        :key="c.id"
        class="hover:shadow-md transition-shadow cursor-pointer focus-within:ring-2 focus-within:ring-primary-400"
        @click="seleccionar(c)"
      >
        <button
          class="flex items-center gap-3 w-full text-left focus:outline-none"
          :aria-label="`Seleccionar cliente: ${c.nombre}`"
          @click.stop="seleccionar(c)"
          @keydown.enter="seleccionar(c)"
          @keydown.space.prevent="seleccionar(c)"
        >
          <UAvatar :alt="c.nombre" size="md" />
          <div class="flex-1 min-w-0">
            <p class="text-sm font-semibold text-gray-900 dark:text-white truncate">{{ c.nombre }}</p>
            <p class="text-xs text-gray-500 dark:text-gray-400 truncate">{{ c.email }}</p>
            <p v-if="c.pais" class="text-xs text-gray-400 dark:text-gray-500">{{ c.pais }}</p>
          </div>
          <UIcon name="i-heroicons-chevron-right" class="w-4 h-4 text-gray-300" aria-hidden="true" />
        </button>
      </UCard>
    </div>

    <UAlert v-if="!loading && !clientes.length" color="blue" icon="i-heroicons-information-circle" description="No hay clientes asignados aún." />

    <!-- Modal nuevo cliente -->
    <UModal v-model="modalNuevo">
      <UCard>
        <template #header><h3 class="font-semibold">Nuevo cliente</h3></template>
        <div class="space-y-3">
          <UFormField label="Nombre completo"><UInput v-model="form.nombre" class="w-full" /></UFormField>
          <UFormField label="Email"><UInput v-model="form.email" type="email" class="w-full" /></UFormField>
          <UFormField label="Contraseña temporal"><UInput v-model="form.password" type="password" class="w-full" /></UFormField>
          <UFormField label="País"><UInput v-model="form.pais" class="w-full" /></UFormField>
          <UFormField label="Celular"><UInput v-model="form.celular" class="w-full" /></UFormField>
        </div>
        <template #footer>
          <div class="flex justify-end gap-2">
            <UButton variant="ghost" @click="modalNuevo = false">Cancelar</UButton>
            <UButton :loading="guardando" @click="crear">Crear</UButton>
          </div>
        </template>
      </UCard>
    </UModal>
  </div>
</template>

<script setup lang="ts">
import type { ClienteResumen } from '~/types/api'

const { get, post } = useApi()
const clienteStore = useClienteStore()
const router = useRouter()

const loading = ref(true)
const clientes = ref<ClienteResumen[]>([])
const modalNuevo = ref(false)
const guardando = ref(false)
const form = reactive({ nombre: '', email: '', password: '', pais: '', celular: '' })

async function cargar() {
  clientes.value = await get<ClienteResumen[]>('/clientes')
  loading.value = false
}

function seleccionar(c: ClienteResumen) {
  clienteStore.setCliente(c)
  router.push('/dashboard')
}

async function crear() {
  guardando.value = true
  try {
    await post('/clientes', form)
    modalNuevo.value = false
    await cargar()
  } finally {
    guardando.value = false
  }
}

onMounted(cargar)
</script>
