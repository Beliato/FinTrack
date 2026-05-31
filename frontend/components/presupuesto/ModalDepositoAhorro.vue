<template>
  <UModal v-model="abierto">
    <UCard>
      <template #header>
        <div class="flex items-center justify-between">
          <h3 class="text-base font-semibold text-gray-900 dark:text-white">Depositar a un ahorro</h3>
          <UButton icon="i-heroicons-x-mark" color="gray" variant="ghost" size="xs" aria-label="Cerrar modal" @click="abierto = false" />
        </div>
      </template>

      <div class="space-y-4">
        <p class="text-xs text-gray-500 dark:text-gray-400">
          Aparta dinero del presupuesto hacia un bolsillo de ahorro. Se registra en la categoría Ahorros / Provisiones.
        </p>

        <!-- Mes -->
        <UFormGroup label="Mes">
          <USelect v-model="form.mes" :options="opcionesMes" value-attribute="value" option-attribute="label" />
        </UFormGroup>

        <!-- Rubro de ahorro -->
        <UFormGroup label="Rubro de ahorro">
          <USelect
            v-model="form.rubro_id"
            :options="opcionesRubrosAhorro"
            value-attribute="value"
            option-attribute="label"
            placeholder="Selecciona rubro..."
          />
          <p v-if="opcionesRubrosAhorro.length === 0" class="text-xs text-amber-600 mt-1">
            No hay rubros en la categoría Ahorros / Provisiones de este presupuesto.
          </p>
        </UFormGroup>

        <!-- Bolsillo destino -->
        <UFormGroup label="Bolsillo destino">
          <USelect
            v-model="form.bolsillo_id"
            :options="opcionesBolsillos"
            value-attribute="value"
            option-attribute="label"
            placeholder="Selecciona bolsillo..."
          />
        </UFormGroup>

        <!-- Monto -->
        <UFormGroup label="Monto">
          <UInput v-model="form.monto" type="number" placeholder="0">
            <template #leading><span class="text-gray-400 text-sm">{{ simbolo(moneda) }}</span></template>
          </UInput>
          <p v-if="monedaDistinta && montoConvertido !== null" class="text-xs text-gray-500 dark:text-gray-400 mt-1">
            Entra al bolsillo como {{ simbolo(bolsilloMoneda) }}{{ montoConvertido.toLocaleString('es-CR', { maximumFractionDigits: 2 }) }}
            <span class="text-gray-400">· TC {{ tc }}</span>
          </p>
          <p v-else-if="monedaDistinta && !tc" class="text-xs text-red-500 mt-1">
            No se pudo obtener el tipo de cambio. Intentá de nuevo.
          </p>
        </UFormGroup>

        <!-- Descripción -->
        <UFormGroup label="Descripción">
          <UInput v-model="form.descripcion" placeholder="Ej: Ahorro mensual" />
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
            Depositar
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
const { tc, fetchTc } = useTipoCambio()
onMounted(fetchTc)
watch(abierto, (v) => { if (v) { fetchTc(); Object.assign(form, formVacio()) } })

function simbolo(m: Moneda): string { return m === 'CRC' ? '₡' : '$' }

function formVacio() {
  return {
    mes: props.mesActual,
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

const opcionesRubrosAhorro = computed(() =>
  props.categorias
    .filter(c => c.nombre === 'AHORROS_PROVISIONES')
    .flatMap(c => c.rubros.map(r => ({ value: r.id, label: r.nombre })))
)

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
  // tc = CRC por USD. Convertir de la moneda del presupuesto a la del bolsillo.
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
    const mov = await post<MovimientoPresupuesto>('/presupuesto/deposito-ahorro', {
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
