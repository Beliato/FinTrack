<template>
  <div class="p-4 sm:p-6 space-y-4 sm:space-y-6 max-w-2xl">
    <h1 class="text-xl sm:text-2xl font-bold text-gray-900 dark:text-white">Recomendaciones</h1>

    <UCard v-if="auth.isAsesor">
      <template #header>
        <div class="flex items-center justify-between">
          <h2 class="text-sm font-semibold">Nueva recomendación</h2>
          <UButton
            size="xs"
            variant="soft"
            icon="i-heroicons-sparkles"
            :loading="generando"
            :disabled="!clienteId"
            @click="generarBorrador"
          >
            Generar con IA
          </UButton>
        </div>
      </template>

      <!-- Banner cuando el borrador fue generado -->
      <UAlert
        v-if="borradorGenerado"
        color="violet"
        icon="i-heroicons-sparkles"
        title="Borrador generado por IA"
        description="Revisá y editá el texto antes de publicarlo. El asesor es responsable del contenido final."
        class="mb-3"
        :close-button="{ icon: 'i-heroicons-x-mark', color: 'violet', variant: 'link' }"
        @close="borradorGenerado = false"
      />

      <UTextarea
        v-model="nuevaRecomendacion"
        :rows="6"
        placeholder="Escribe la recomendación para el cliente, o usa 'Generar con IA' para crear un borrador..."
        class="w-full"
      />
      <template #footer>
        <div class="flex justify-end">
          <UButton :loading="guardando" :disabled="!nuevaRecomendacion.trim()" @click="crear">Publicar</UButton>
        </div>
      </template>
    </UCard>

    <div v-if="loading" class="flex justify-center py-8">
      <UIcon name="i-heroicons-arrow-path" class="w-6 h-6 animate-spin text-primary-500" />
    </div>

    <div v-else class="space-y-4">
      <UCard v-for="rec in recomendaciones" :key="rec.id">
        <p class="text-sm text-gray-700 dark:text-gray-300 whitespace-pre-wrap">{{ rec.contenido }}</p>
        <p class="text-xs text-gray-400 dark:text-gray-500 mt-2">{{ new Date(rec.created_at).toLocaleDateString('es-CR') }}</p>
      </UCard>
    </div>

    <EmptyState
      v-if="!loading && !recomendaciones.length"
      icon="i-heroicons-light-bulb"
      title="Sin recomendaciones aún"
      description="El asesor publicará recomendaciones personalizadas para ayudarte a alcanzar tus metas."
    />
  </div>
</template>

<script setup lang="ts">
import type { Recomendacion } from '~/types/api'

const { get, post } = useApi()
const auth = useAuthStore()
const toast = useToast()
const { resolver: resolverClienteId } = useClienteId()

const loading = ref(true)
const recomendaciones = ref<Recomendacion[]>([])
const nuevaRecomendacion = ref('')
const guardando = ref(false)
const generando = ref(false)
const borradorGenerado = ref(false)
let clienteId = 0

async function cargar() {
  recomendaciones.value = await get<Recomendacion[]>(`/recomendaciones/${clienteId}`)
  loading.value = false
}

async function crear() {
  if (!nuevaRecomendacion.value.trim()) return
  guardando.value = true
  try {
    const r = await post<Recomendacion>(`/recomendaciones/${clienteId}`, { contenido: nuevaRecomendacion.value })
    recomendaciones.value.unshift(r)
    nuevaRecomendacion.value = ''
    borradorGenerado.value = false
  } finally {
    guardando.value = false
  }
}

async function generarBorrador() {
  if (!clienteId) return
  generando.value = true
  try {
    const res = await post<{ borrador: string }>(`/ia/${clienteId}/borrador-recomendacion`, {})
    nuevaRecomendacion.value = res.borrador
    borradorGenerado.value = true
  } catch {
    toast.add({
      title: 'Error al generar borrador',
      description: 'No se pudo conectar con el servicio de IA. Verificá la configuración.',
      color: 'red',
      icon: 'i-heroicons-exclamation-triangle',
    })
  } finally {
    generando.value = false
  }
}

onMounted(async () => {
  clienteId = await resolverClienteId()
  if (clienteId) await cargar()
  else loading.value = false
})
</script>
