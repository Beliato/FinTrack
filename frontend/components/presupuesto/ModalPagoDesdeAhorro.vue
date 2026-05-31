<template>
  <UModal v-model="abierto">
    <UCard>
      <template #header>
        <div class="flex items-center justify-between">
          <h3 class="text-base font-semibold text-gray-900 dark:text-white">Pagar desde un ahorro</h3>
          <UButton icon="i-heroicons-x-mark" color="gray" variant="ghost" size="xs" aria-label="Cerrar modal" @click="abierto = false" />
        </div>
      </template>

      <div class="space-y-4">
        <p class="text-xs text-gray-500 dark:text-gray-400">
          Cubre un gasto usando dinero de un bolsillo. El gasto se registra para tu historial pero no resta al balance del mes (esa plata ya se contó como ahorro).
        </p>

        <!-- Mes -->
        <UFormGroup label="Mes">
          <USelect v-model="form.mes" :options="opcionesMes" value-attribute="value" option-attribute="label" />
        </UFormGroup>

        <!-- Bolsillo origen -->
        <UFormGroup label="Bolsillo origen">
          <USelect
            v-model="form.bolsillo_id"
            :options="opcionesBolsillos"
            value-attribute="value"
            option-attribute="label"
            placeholder="Selecciona bolsillo..."
          />
          <p v-if="bolsilloSeleccionado" class="text-xs text-gray-500 dark:text-gray-400 mt-1">
            Saldo actual: {{ simbolo(bolsilloMoneda) }}{{ bolsilloSeleccionado.saldo_actual.toLocaleString('es-CR', { maximumFractionDigits: 2 }) }}
          </p>
        </UFormGroup>

        <!-- Categoría / Rubro de gasto -->
        <UFormGroup label="Categoría">
          <USelect
            v-model="form.categoria_id"
            :options="opcionesCategorias"
            value-attribute="value"
            option-attribute="label"
            placeholder="Selecciona categoría..."
          />
        </UFormGroup>
        <UFormGroup label="Rubro">
          <USelect
            v-model="form.rubro_id"
            :options="opcionesRubros"
            value-attribute="value"
            option-attribute="label"
            placeholder="Selecciona rubro..."
            :disabled="!form.categoria_id"
          />
        </UFormGroup>

        <!-- Monto -->
        <UFormGroup label="Monto">
          <UInput v-model="form.monto" type="number" placeholder="0">
            <template #leading><span class="text-gray-400 text-sm">{{ simbolo(moneda) }}</span></template>
          </UInput>
          <p v-if="monedaDistinta && montoConvertido !== null" class="text-xs text-gray-500 dark:text-gray-400 mt-1">
            Sale del bolsillo como {{ simbolo(bolsilloMoneda) }}{{ montoConvertido.toLocaleString('es-CR', { maximumFractionDigits: 2 }) }}
            <span class="text-gray-400">· TC {{ tc }}</span>
          </p>
          <p v-else-if="monedaDistinta && !tc" class="text-xs text-red-500 mt-1">
            No se pudo obtener el tipo de cambio. Intentá de nuevo.
          </p>
        </UFormGroup>

        <!-- Descripción -->
        <UFormGroup label="Descripción">
          <UInput v-model="form.descripcion" placeholder="Ej: Reparación del carro" />
        </UFormGroup>

        <!-- Fecha -->
        <UFormGroup label="Fecha">
          <UInput v-model="form.fecha" type="date" />
        </UFormGroup>
      </div>

      <template #footer>
        <div class="flex justify-end gap-2">
          <UButton color="gray" variant="outline" @click="abierto = false">Cancelar</UButton>
          <UButton color="primary" :disabled="!puedeGuardar" :loading="guardando" @click="guardar">
            Pagar desde ahorro
          </UButton>
        </div>
      </template>
    </UCard>
  </UModal>
</template>

<script setup lang="ts">
import type { Bolsillo, Categoria, Moneda, MovimientoPresupuesto } from '~/types/api'

const props = defineProps<{
  categorias: Categoria[]
  bolsillos: Bolsillo[]
  moneda: Moneda
  mesActual: number
}>()

const emit = defineEmits<{ creado: [mov: MovimientoPresupuesto] }>()

const { post } = useApi()
const abierto = defineModel<boolean>({ default: false })
const MESES = useMeses().MESES_COMPLETOS
const CATEGORIA_LABELS = useCategoriaLabels()
const { tc, fetchTc } = useTipoCambio()
onMounted(fetchTc)
watch(abierto, (v) => { if (v) { fetchTc(); Object.assign(form, formVacio()) } })

function simbolo(m: Moneda): string { return m === 'CRC' ? '₡' : '$' }

function formVacio() {
  return {
    mes: props.mesActual,
    categoria_id: undefined as number | undefined,
    rubro_id: undefined as number | undefined,
    bolsillo_id: undefined as number | undefined,
    monto: '',
    descripcion: '',
    fecha: new Date().toISOString().slice(0, 10),
  }
}
const form = reactive(formVacio())
const guardando = ref(false)

const opcionesMes = MESES.map((l, i) => ({ value: i + 1, label: l }))

// Categorías de gasto: excluye ingresos y ahorros
const opcionesCategorias = computed(() =>
  props.categorias
    .filter(c => c.nombre !== 'INGRESOS' && c.nombre !== 'AHORROS_PROVISIONES')
    .map(c => ({ value: c.id, label: CATEGORIA_LABELS[c.nombre] ?? c.nombre }))
)
const opcionesRubros = computed(() => {
  if (!form.categoria_id) return []
  const cat = props.categorias.find(c => c.id === Number(form.categoria_id))
  return cat?.rubros.map(r => ({ value: r.id, label: r.nombre })) ?? []
})
watch(() => form.categoria_id, (nuevo, viejo) => { if (nuevo !== viejo) form.rubro_id = undefined })

const opcionesBolsillos = computed(() =>
  props.bolsillos.map(b => ({ value: b.id, label: `${b.nombre} (${b.moneda})` }))
)
const bolsilloSeleccionado = computed(() => props.bolsillos.find(b => b.id === Number(form.bolsillo_id)))
const bolsilloMoneda = computed<Moneda>(() => bolsilloSeleccionado.value?.moneda ?? props.moneda)
const monedaDistinta = computed(() => bolsilloMoneda.value !== props.moneda)

const montoConvertido = computed<number | null>(() => {
  if (!monedaDistinta.value) return Number(form.monto) || 0
  const n = Number(form.monto)
  if (!n || !tc.value) return null
  if (props.moneda === 'CRC' && bolsilloMoneda.value === 'USD') return n / tc.value
  if (props.moneda === 'USD' && bolsilloMoneda.value === 'CRC') return n * tc.value
  return n
})

const puedeGuardar = computed(() =>
  form.rubro_id != null && form.bolsillo_id != null && Number(form.monto) > 0 &&
  form.fecha !== '' && (!monedaDistinta.value || (tc.value ?? 0) > 0)
)

async function guardar() {
  if (!puedeGuardar.value) return
  guardando.value = true
  try {
    const mov = await post<MovimientoPresupuesto>('/presupuesto/pago-desde-ahorro', {
      rubro_id: Number(form.rubro_id),
      mes: Number(form.mes),
      monto: Number(form.monto),
      fecha: form.fecha,
      bolsillo_id: Number(form.bolsillo_id),
      descripcion: form.descripcion || null,
      tipo_cambio: monedaDistinta.value ? tc.value : null,
    })
    emit('creado', mov)
    abierto.value = false
  } finally {
    guardando.value = false
  }
}
</script>
