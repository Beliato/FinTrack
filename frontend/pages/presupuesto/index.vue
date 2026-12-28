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
        class="relative block group"
      >
        <UCard class="hover:shadow-md transition-shadow cursor-pointer w-40 text-center">
          <p class="text-2xl font-bold text-primary-600 dark:text-primary-400">{{ p.anio }}</p>
          <UBadge :color="p.moneda === 'CRC' ? 'blue' : 'green'" variant="subtle" size="xs" class="mt-1">
            {{ p.moneda }}
          </UBadge>
          <p class="text-xs text-gray-400 dark:text-gray-500 mt-1">Ver presupuesto</p>
        </UCard>
        <button
          class="absolute top-1.5 right-1.5 p-1.5 rounded-md text-gray-300 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 transition-colors sm:opacity-0 sm:group-hover:opacity-100"
          :aria-label="`Borrar presupuesto ${p.anio}`"
          @click.stop.prevent="borrarAnio(p)"
        >
          <UIcon name="i-heroicons-trash" class="w-4 h-4" aria-hidden="true" />
        </button>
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
          <UFormGroup v-if="formNuevo.fuente !== 'clonar'" label="Moneda">
            <USelect
              v-model="formNuevo.moneda"
              :options="[{ label: 'Colones (₡)', value: 'CRC' }, { label: 'Dólares ($)', value: 'USD' }]"
              class="w-full"
            />
          </UFormGroup>

          <!-- Fuente: clonar / plantilla / vacío -->
          <div class="grid gap-2 pt-1" :class="anioClonarOrigen ? 'grid-cols-3' : 'grid-cols-2'">
            <button
              v-if="anioClonarOrigen"
              class="flex flex-col items-center gap-1.5 p-3 rounded-lg border-2 transition-colors text-sm"
              :class="formNuevo.fuente === 'clonar'
                ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20 text-primary-700 dark:text-primary-300'
                : 'border-gray-200 dark:border-gray-700 text-gray-500 hover:border-gray-300'"
              @click="formNuevo.fuente = 'clonar'"
            >
              <UIcon name="i-heroicons-document-duplicate" class="w-5 h-5" />
              <span class="font-medium">Clonar año</span>
              <span class="text-xs opacity-70">Copia tu {{ anioClonarOrigen }}</span>
            </button>
            <button
              class="flex flex-col items-center gap-1.5 p-3 rounded-lg border-2 transition-colors text-sm"
              :class="formNuevo.fuente === 'plantilla'
                ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20 text-primary-700 dark:text-primary-300'
                : 'border-gray-200 dark:border-gray-700 text-gray-500 hover:border-gray-300'"
              @click="formNuevo.fuente = 'plantilla'"
            >
              <UIcon name="i-heroicons-sparkles" class="w-5 h-5" />
              <span class="font-medium">Plantilla</span>
              <span class="text-xs opacity-70">Rubros típicos</span>
            </button>
            <button
              class="flex flex-col items-center gap-1.5 p-3 rounded-lg border-2 transition-colors text-sm"
              :class="formNuevo.fuente === 'vacio'
                ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20 text-primary-700 dark:text-primary-300'
                : 'border-gray-200 dark:border-gray-700 text-gray-500 hover:border-gray-300'"
              @click="formNuevo.fuente = 'vacio'"
            >
              <UIcon name="i-heroicons-document" class="w-5 h-5" />
              <span class="font-medium">Vacío</span>
              <span class="text-xs opacity-70">Los agrego yo</span>
            </button>
          </div>

          <!-- Panel: clonar año -->
          <div v-if="formNuevo.fuente === 'clonar'" class="space-y-3">
            <p class="text-xs text-gray-500 dark:text-gray-400 bg-gray-50 dark:bg-gray-800 rounded-lg p-3">
              Se clona la estructura de <strong>{{ anioClonarOrigen }}</strong>: categorías, rubros
              (incluidos los ocultos) y el ruteo de transferencias de cada rubro. No se copia el ejecutado.
              Ideal para arrancar el año nuevo sin cerrar diciembre.
            </p>
            <UFormGroup label="Montos iniciales">
              <USelect
                v-model="formNuevo.montos"
                :options="[
                  { label: 'Proyectar con la predicción (IA)', value: 'prediccion' },
                  { label: `Copiar los montos de ${anioClonarOrigen}`, value: 'copiar' },
                  { label: 'Dejar en blanco', value: 'vacio' },
                ]"
                value-attribute="value"
                option-attribute="label"
                class="w-full"
              />
            </UFormGroup>
            <p v-if="formNuevo.montos === 'prediccion'" class="text-xs text-primary-600 dark:text-primary-400 flex items-start gap-1">
              <UIcon name="i-heroicons-sparkles" class="w-4 h-4 shrink-0 mt-0.5" />
              <span>La IA proyecta cada rubro según lo que realmente gastaste en años anteriores. Podés ajustar cualquier monto después.</span>
            </p>
          </div>

          <p v-else-if="formNuevo.fuente === 'plantilla'" class="text-xs text-gray-500 dark:text-gray-400 bg-gray-50 dark:bg-gray-800 rounded-lg p-3">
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

const { get, put, post, del } = useApi()
const { resolver: resolverClienteId } = useClienteId()
const { confirmEliminar } = useConfirm()

const loading = ref(true)
const presupuestos = ref<Presupuesto[]>([])
const clienteId = ref(0)
const modalNuevo = ref(false)
const creando = ref(false)

const toast = useToast()

const formNuevo = reactive({
  anio: new Date().getFullYear(),
  moneda: 'CRC' as Moneda,
  fuente: 'plantilla' as 'clonar' | 'plantilla' | 'vacio',
  montos: 'prediccion' as 'prediccion' | 'copiar' | 'vacio',
})

// Año más reciente ya existente: fuente para "Clonar año".
const anioClonarOrigen = computed(() =>
  presupuestos.value.length ? Math.max(...presupuestos.value.map(p => p.anio)) : null
)

async function borrarAnio(p: Presupuesto) {
  const ok = await confirmEliminar(
    `el presupuesto ${p.anio} completo: se borran sus rubros, montos, movimientos y cierres de ese año. No se puede deshacer`
  )
  if (!ok) return
  try {
    await del(`/presupuesto/${clienteId.value}/${p.anio}`)
    presupuestos.value = presupuestos.value.filter(x => x.anio !== p.anio)
    toast.add({ title: `Presupuesto ${p.anio} eliminado`, color: 'green', icon: 'i-heroicons-check-circle' })
  } catch (e: unknown) {
    toast.add({
      title: 'No se pudo eliminar',
      description: e instanceof Error ? e.message : undefined,
      color: 'red',
      icon: 'i-heroicons-exclamation-triangle',
    })
  }
}

async function cargar() {
  try {
    presupuestos.value = await get<Presupuesto[]>(`/presupuesto/${clienteId.value}/lista`)
    // Si ya hay años, por defecto proponemos crear el siguiente clonándolo.
    if (anioClonarOrigen.value) {
      formNuevo.anio = anioClonarOrigen.value + 1
      formNuevo.fuente = 'clonar'
    }
  } finally {
    loading.value = false
  }
}

async function crearPresupuesto() {
  if (!formNuevo.anio) return
  creando.value = true
  try {
    let nuevo: Presupuesto
    if (formNuevo.fuente === 'clonar' && anioClonarOrigen.value) {
      nuevo = await post<Presupuesto>(
        `/presupuesto/${clienteId.value}/${anioClonarOrigen.value}/clonar-a/${formNuevo.anio}`,
        {
          copiar_montos: formNuevo.montos === 'copiar',
          usar_prediccion: formNuevo.montos === 'prediccion',
        }
      )
    } else if (formNuevo.fuente === 'plantilla') {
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
  } catch (e: unknown) {
    toast.add({
      title: 'No se pudo crear el presupuesto',
      description: e instanceof Error ? e.message : undefined,
      color: 'red',
      icon: 'i-heroicons-exclamation-triangle',
    })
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
