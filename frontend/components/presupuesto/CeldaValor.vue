<template>
  <div class="relative">
    <template v-if="!editando">
      <div
        class="text-right cursor-pointer rounded px-1 hover:bg-primary-50 dark:hover:bg-primary-900/20 min-w-[56px]"
        @click="iniciarEdicion"
      >
        <template v-if="modo === 'presupuesto'">
          <span v-if="valor?.presupuestado != null" class="text-blue-700 dark:text-blue-400 font-medium">
            {{ fmtCorto(valor.presupuestado) }}
          </span>
          <span v-else class="text-gray-200 dark:text-gray-700">—</span>
        </template>
        <template v-else>
          <span
            v-if="valor?.ejecutado != null"
            class="font-medium"
            :style="colorEjecucion"
          >
            {{ fmtCorto(valor.ejecutado) }}
          </span>
          <span v-else-if="valor?.presupuestado != null" class="text-gray-400 dark:text-gray-600 italic">
            {{ fmtCorto(valor.presupuestado) }}
          </span>
          <span v-else class="text-gray-200 dark:text-gray-700">—</span>
        </template>
      </div>
      <!-- Mini barra de progreso de ejecución -->
      <div
        v-if="mostrarBarra && modo === 'ejecucion' && pctEjecucion !== null"
        class="mt-0.5 h-0.5 bg-gray-100 dark:bg-gray-800 rounded-full overflow-hidden"
        :title="`${pctEjecucion.toFixed(0)}% ejecutado`"
      >
        <div
          class="h-full rounded-full transition-all duration-500"
          :class="barraColor"
          :style="{ width: `${Math.min(100, pctEjecucion)}%` }"
        />
      </div>
    </template>
    <template v-else>
      <label :for="`celda-${rubroId}-${mes}`" class="sr-only">
        {{ modo === 'presupuesto' ? 'Monto presupuestado' : 'Monto ejecutado' }}, mes {{ mes }}
      </label>
      <div class="flex items-center gap-1 justify-end">
        <input
          :id="`celda-${rubroId}-${mes}`"
          ref="inputRef"
          v-model="inputVal"
          type="number"
          class="w-16 text-right text-xs border border-primary-400 rounded px-1 py-0.5 bg-white dark:bg-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-primary-400"
          @keydown.enter="guardar"
          @keydown.escape="cancelar"
          @blur="guardar"
        />
        <button
          v-if="permitirPropagar"
          type="button"
          class="shrink-0 text-xs leading-none px-1.5 py-1 rounded bg-primary-100 text-primary-700 dark:bg-primary-900/40 dark:text-primary-300 hover:bg-primary-200 dark:hover:bg-primary-900/70"
          title="Aplicar este monto de este mes en adelante"
          aria-label="Propagar este monto hasta diciembre"
          @mousedown.prevent
          @click="propagar"
        >→</button>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import type { Moneda, ValorMensual } from '~/types/api'

const props = defineProps<{
  rubroId: number
  mes: number
  valor: ValorMensual | null
  moneda: Moneda
  modo?: 'ejecucion' | 'presupuesto'
  compacto?: boolean
  mostrarBarra?: boolean
  permitirPropagar?: boolean
}>()

const emit = defineEmits<{
  actualizar: [valor: number | null]
  propagar: [valor: number | null]
}>()

const editando = ref(false)
const inputVal = ref('')
const inputRef = ref<HTMLInputElement | null>(null)

// Porcentaje de ejecución vs presupuestado (para la mini barra)
const pctEjecucion = computed<number | null>(() => {
  const ejec = props.valor?.ejecutado
  const pres = props.valor?.presupuestado
  if (ejec == null || pres == null || pres <= 0) return null
  return (ejec / pres) * 100
})

const barraColor = computed<string>(() => {
  const pct = pctEjecucion.value
  if (pct == null) return ''
  if (pct > 110) return 'bg-red-500'
  if (pct > 100) return 'bg-yellow-400'
  return 'bg-green-500'
})

// Color según desvío respecto al presupuestado. Mismo patrón que la mini barra:
// verde ≤100% | amarillo 101–110% | rojo >110%
const colorEjecucion = computed<{ color: string } | undefined>(() => {
  const ejec = props.valor?.ejecutado
  const pres = props.valor?.presupuestado

  // Solo aplica si hay ambos valores y el presupuestado es positivo (gasto)
  if (ejec == null || pres == null || pres <= 0) return undefined

  const desvio = (ejec - pres) / pres

  if (desvio > 0.10) return { color: '#c20606' }   // >110% → rojo
  if (desvio > 0) return { color: '#ffcc00' }       // 101–110% → amarillo
  return { color: '#06c22b' }                       // ≤100% → verde
})

function fmtCorto(v: number): string {
  if (props.compacto === false) {
    return props.moneda === 'CRC'
      ? v.toLocaleString('es-CR', { minimumFractionDigits: 0, maximumFractionDigits: 0 })
      : v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
  }
  if (v >= 1_000_000) return (v / 1_000_000).toFixed(1) + 'M'
  if (v >= 1_000) return (v / 1_000).toFixed(0) + 'k'
  return v.toFixed(0)
}

function iniciarEdicion() {
  const base = props.modo === 'presupuesto'
    ? props.valor?.presupuestado
    : (props.valor?.ejecutado ?? props.valor?.presupuestado)
  inputVal.value = base != null ? String(base) : ''
  editando.value = true
  nextTick(() => inputRef.value?.select())
}

function guardar() {
  editando.value = false
  const v = inputVal.value === '' ? null : Number(inputVal.value)
  emit('actualizar', v)
}

function cancelar() {
  editando.value = false
}

function propagar() {
  editando.value = false
  const v = inputVal.value === '' ? null : Number(inputVal.value)
  emit('propagar', v)
}
</script>
