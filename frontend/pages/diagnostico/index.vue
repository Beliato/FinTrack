<template>
  <div class="p-4 sm:p-6 space-y-4 sm:space-y-6 max-w-2xl">
    <h1 class="text-xl sm:text-2xl font-bold text-gray-900 dark:text-white">Diagnóstico Financiero</h1>

    <div v-if="loading" class="flex justify-center py-12">
      <UIcon name="i-heroicons-arrow-path" class="w-8 h-8 animate-spin text-primary-500" />
    </div>

    <UCard v-else>
      <div class="space-y-4">
        <div v-for="campo in campos" :key="campo.key">
          <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">{{ campo.label }}</label>
          <UTextarea v-model="(form as any)[campo.key]" :placeholder="campo.placeholder" class="w-full" :rows="2" />
        </div>
      </div>
      <template #footer>
        <div class="flex justify-end">
          <UButton :loading="guardando" @click="guardar">Guardar diagnóstico</UButton>
        </div>
      </template>
    </UCard>
  </div>
</template>

<script setup lang="ts">
import type { Diagnostico } from '~/types/api'

const { get, put } = useApi()
const { resolver: resolverClienteId } = useClienteId()

const loading = ref(true)
const guardando = ref(false)
let clienteId = 0

const form = reactive<Partial<Diagnostico>>({
  metodo_financiero: null, sentimiento: null, ingresos_fijos: null,
  conoce_finanzas: null, hace_presupuesto: null, revisa_finanzas: null,
  tiene_emprendimiento: null, cuentas_separadas: null, objetivo_asesoria: null,
  que_cambiar: null, referido_por: null, es_padre_madre: null,
  num_hijos: null, responsable_finanzas: null,
})

const campos = [
  { key: 'objetivo_asesoria', label: '¿Cuál es tu principal objetivo con esta asesoría?', placeholder: 'Tener más claridad sobre mis finanzas...' },
  { key: 'metodo_financiero', label: '¿Tienen algún método financiero para organizarse?', placeholder: '' },
  { key: 'sentimiento', label: '¿Cómo te sientes respecto al manejo de tu dinero?', placeholder: '' },
  { key: 'ingresos_fijos', label: '¿Tienes ingresos fijos?', placeholder: 'Sí / No' },
  { key: 'conoce_finanzas', label: '¿Conoces tus finanzas anuales?', placeholder: '' },
  { key: 'hace_presupuesto', label: '¿Realizas presupuesto? ¿Cómo?', placeholder: '' },
  { key: 'revisa_finanzas', label: '¿Revisas tus finanzas? ¿Cada cuánto?', placeholder: '' },
  { key: 'tiene_emprendimiento', label: '¿Tienes emprendimiento?', placeholder: 'Sí / No' },
  { key: 'que_cambiar', label: '¿Reconoces algo que debas cambiar?', placeholder: '' },
  { key: 'referido_por', label: '¿Por dónde nos conociste?', placeholder: '' },
]

async function cargar() {
  const d = await get<Diagnostico | null>(`/diagnostico/${clienteId}`).catch(() => null)
  if (d) Object.assign(form, d)
  loading.value = false
}

async function guardar() {
  guardando.value = true
  try {
    await put(`/diagnostico/${clienteId}`, form)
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
