<template>
  <div class="p-6 space-y-6">
    <div class="flex items-center justify-between">
      <div>
        <h1 class="text-2xl font-bold text-gray-900 dark:text-white">Dashboard</h1>
        <p class="text-sm text-gray-500 dark:text-gray-400">Resumen financiero — {{ anioActual }}</p>
      </div>
      <div class="flex items-center gap-3">
        <USelect v-model="mesSeleccionado" :options="mesesOptions" size="sm" />
        <USelect v-model="anioSeleccionado" :options="aniosOptions" size="sm" />
      </div>
    </div>

    <!-- Estado del mes -->
    <div v-if="resumenMes" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <UCard>
        <div class="flex items-center gap-3">
          <div class="p-2 bg-green-50 dark:bg-green-900/20 rounded-lg" aria-hidden="true">
            <UIcon name="i-heroicons-arrow-trending-up" class="w-5 h-5 text-green-600 dark:text-green-400" aria-hidden="true" />
          </div>
          <div>
            <p class="text-xs text-gray-500 dark:text-gray-400">Ingresos</p>
            <p class="text-lg font-bold text-gray-900 dark:text-white">{{ fmt(resumenMes.total_ingresos) }}</p>
          </div>
        </div>
      </UCard>
      <UCard>
        <div class="flex items-center gap-3">
          <div class="p-2 bg-blue-50 dark:bg-blue-900/20 rounded-lg" aria-hidden="true">
            <UIcon name="i-heroicons-banknotes" class="w-5 h-5 text-blue-600 dark:text-blue-400" aria-hidden="true" />
          </div>
          <div>
            <p class="text-xs text-gray-500 dark:text-gray-400">Ahorros</p>
            <p class="text-lg font-bold text-gray-900 dark:text-white">{{ fmt(resumenMes.total_ahorros) }}</p>
          </div>
        </div>
      </UCard>
      <UCard>
        <div class="flex items-center gap-3">
          <div class="p-2 bg-orange-50 dark:bg-orange-900/20 rounded-lg" aria-hidden="true">
            <UIcon name="i-heroicons-shopping-cart" class="w-5 h-5 text-orange-600 dark:text-orange-400" aria-hidden="true" />
          </div>
          <div>
            <p class="text-xs text-gray-500 dark:text-gray-400">Gastos</p>
            <p class="text-lg font-bold text-gray-900 dark:text-white">{{ fmt(resumenMes.total_gastos) }}</p>
          </div>
        </div>
      </UCard>
      <UCard>
        <div class="flex items-center gap-3">
          <div class="p-2 rounded-lg" :class="resumenMes.estado === 'SUPERAVIT' ? 'bg-green-50 dark:bg-green-900/20' : 'bg-red-50 dark:bg-red-900/20'" aria-hidden="true">
            <UIcon
              :name="resumenMes.estado === 'SUPERAVIT' ? 'i-heroicons-check-circle' : 'i-heroicons-exclamation-circle'"
              class="w-5 h-5"
              :class="resumenMes.estado === 'SUPERAVIT' ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'"
              aria-hidden="true"
            />
          </div>
          <div>
            <p class="text-xs text-gray-500 dark:text-gray-400">Estado</p>
            <p class="text-lg font-bold" :class="resumenMes.estado === 'SUPERAVIT' ? 'text-green-600' : 'text-red-600'">
              {{ fmt(Math.abs(resumenMes.saldo)) }}
              <span class="text-xs ml-1">{{ resumenMes.estado === 'SUPERAVIT' ? 'Superávit' : resumenMes.estado === 'DEFICIT' ? 'Déficit' : 'Equilibrio' }}</span>
            </p>
          </div>
        </div>
      </UCard>
    </div>

    <!-- Gráfica anual -->
    <UCard v-if="resumenAnual">
      <template #header>
        <h2 class="text-base font-semibold text-gray-900 dark:text-white">Presupuesto vs Ejecución — {{ anioSeleccionado }}</h2>
      </template>
      <BarrasPresupuesto :resumen="resumenAnual" />
    </UCard>

    <!-- Bolsillos de ahorro -->
    <UCard v-if="bolsillos.length">
      <template #header>
        <div class="flex items-center justify-between">
          <h2 class="text-base font-semibold text-gray-900 dark:text-white">Bolsillos de Ahorro</h2>
          <NuxtLink to="/ahorros" class="text-sm text-primary-500 hover:text-primary-700">Ver todos</NuxtLink>
        </div>
      </template>
      <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
        <TarjetaBolsillo v-for="b in bolsillos.slice(0, 8)" :key="b.id" :bolsillo="b" compact />
      </div>
    </UCard>

    <div v-if="loading" class="flex justify-center py-12" role="status" aria-label="Cargando datos">
      <UIcon name="i-heroicons-arrow-path" class="w-8 h-8 animate-spin text-primary-500" aria-hidden="true" />
    </div>

    <!-- Estados de error diferenciados -->
    <template v-else-if="errorEstado">
      <UAlert
        v-if="errorEstado === 'sin-presupuesto'"
        color="blue"
        icon="i-heroicons-document-plus"
        title="Sin presupuesto para este año"
      >
        <template #description>
          <p class="mb-3 text-sm">No hay presupuesto para <strong>{{ anioSeleccionado }}</strong>. Podés crear uno desde cero o usar una plantilla con las categorías típicas ya incluidas.</p>
          <div class="flex flex-wrap gap-2">
            <UButton
              size="xs"
              icon="i-heroicons-sparkles"
              :loading="creandoPlantilla"
              @click="crearDesidePlantilla"
            >
              Crear desde plantilla
            </UButton>
            <NuxtLink to="/presupuesto">
              <UButton size="xs" color="gray" variant="outline" icon="i-heroicons-document">
                Presupuesto vacío
              </UButton>
            </NuxtLink>
          </div>
        </template>
      </UAlert>
      <UAlert
        v-else-if="errorEstado === 'sin-cliente'"
        color="amber"
        icon="i-heroicons-user-circle"
        title="Sin cliente seleccionado"
        description="Selecciona un cliente para ver el dashboard."
      />
      <UAlert
        v-else-if="errorEstado === 'acceso-denegado'"
        color="red"
        icon="i-heroicons-lock-closed"
        title="Acceso denegado"
        description="No tienes permiso para ver los datos de este cliente."
      />
      <UAlert
        v-else
        color="red"
        icon="i-heroicons-exclamation-triangle"
        title="Error de conexión"
        description="No se pudo conectar con el servidor. Verifica tu conexión e intenta de nuevo."
      >
        <template #description>
          <p class="mb-2">No se pudo conectar con el servidor.</p>
          <UButton size="xs" variant="outline" color="red" @click="reintentar">Reintentar</UButton>
        </template>
      </UAlert>
    </template>
  </div>
</template>

<script setup lang="ts">
import type { ResumenAnual, ResumenMensual, Bolsillo } from '~/types/api'

const { get, post } = useApi()
const { formatMoneda } = useCurrency()

const anioActual = new Date().getFullYear()
const mesActual = new Date().getMonth() + 1

const anioSeleccionado = ref(anioActual)
const mesSeleccionado = ref(mesActual)

const aniosOptions = [2024, 2025, 2026].map(a => ({ label: String(a), value: a }))
const mesesOptions = useMeses().MESES_COMPLETOS.map((m, i) => ({ label: m, value: i + 1 }))

const { resolver: resolverClienteId } = useClienteId()

const loading = ref(true)
const creandoPlantilla = ref(false)
const resumenAnual = ref<ResumenAnual | null>(null)
const bolsillos = ref<Bolsillo[]>([])
const errorEstado = ref<'sin-presupuesto' | 'sin-cliente' | 'acceso-denegado' | 'conexion' | null>(null)
let clienteIdActual = 0

const resumenMes = computed<ResumenMensual | null>(() =>
  resumenAnual.value?.meses.find(m => m.mes === mesSeleccionado.value) ?? null
)

function fmt(v: number) {
  return formatMoneda(v, resumenAnual.value?.moneda ?? 'CRC')
}

function clasificarError(e: unknown): typeof errorEstado.value {
  if (e instanceof Error) {
    const msg = e.message
    if (msg.includes('404') || msg.includes('no encontrado')) return 'sin-presupuesto'
    if (msg.includes('403') || msg.includes('denegado')) return 'acceso-denegado'
  }
  return 'conexion'
}

async function cargarDatos(cid: number) {
  loading.value = true
  errorEstado.value = null
  resumenAnual.value = null
  try {
    const [anual, bols] = await Promise.all([
      get<ResumenAnual>(`/presupuesto/${cid}/${anioSeleccionado.value}/resumen`),
      get<Bolsillo[]>(`/ahorros/${cid}`),
    ])
    resumenAnual.value = anual
    bolsillos.value = bols
  } catch (e: unknown) {
    errorEstado.value = clasificarError(e)
  } finally {
    loading.value = false
  }
}

async function reintentar() {
  if (clienteIdActual) await cargarDatos(clienteIdActual)
}

async function crearDesidePlantilla() {
  if (!clienteIdActual) return
  creandoPlantilla.value = true
  try {
    await post(`/presupuesto/${clienteIdActual}/${anioSeleccionado.value}/desde-plantilla?moneda=CRC`, {})
    await navigateTo(`/presupuesto/${anioSeleccionado.value}`)
  } catch {
    // Si ya existe, navegar igual
    await navigateTo(`/presupuesto/${anioSeleccionado.value}`)
  } finally {
    creandoPlantilla.value = false
  }
}

watch(anioSeleccionado, async () => {
  if (clienteIdActual) cargarDatos(clienteIdActual)
})

onMounted(async () => {
  clienteIdActual = await resolverClienteId()
  if (clienteIdActual) await cargarDatos(clienteIdActual)
  else {
    errorEstado.value = 'sin-cliente'
    loading.value = false
  }
})
</script>
