<template>
  <UModal v-model="abierto">
    <UCard>
      <template #header>
        <div class="flex items-center justify-between">
          <h3 class="text-base font-semibold text-gray-900 dark:text-white">
            {{ editando ? 'Editar transacción' : 'Agregar gasto / ingreso' }}
          </h3>
          <UButton icon="i-heroicons-x-mark" color="gray" variant="ghost" size="xs" aria-label="Cerrar modal" @click="abierto = false" />
        </div>
      </template>

      <div class="space-y-4">
        <!-- Tipo -->
        <fieldset>
          <legend class="block text-xs font-medium text-gray-600 dark:text-gray-400 mb-1">Tipo</legend>
          <div class="flex gap-2" role="group">
            <UButton
              size="sm"
              :color="form.tipo === 'GASTO' ? 'red' : 'gray'"
              :variant="form.tipo === 'GASTO' ? 'solid' : 'outline'"
              :aria-pressed="form.tipo === 'GASTO'"
              @click="form.tipo = 'GASTO'"
            >
              <UIcon name="i-heroicons-arrow-trending-down" class="w-4 h-4 mr-1" aria-hidden="true" />
              Gasto
            </UButton>
            <UButton
              size="sm"
              :color="form.tipo === 'INGRESO' ? 'green' : 'gray'"
              :variant="form.tipo === 'INGRESO' ? 'solid' : 'outline'"
              :aria-pressed="form.tipo === 'INGRESO'"
              @click="form.tipo = 'INGRESO'"
            >
              <UIcon name="i-heroicons-arrow-trending-up" class="w-4 h-4 mr-1" aria-hidden="true" />
              Ingreso
            </UButton>
          </div>
        </fieldset>

        <!-- Mes -->
        <UFormGroup label="Mes">
          <USelect v-model="form.mes" :options="opcionesMes" value-attribute="value" option-attribute="label" />
        </UFormGroup>

        <!-- Categoría -->
        <UFormGroup label="Categoría">
          <USelect
            v-model="form.categoria_id"
            :options="opcionesCategorias"
            value-attribute="value"
            option-attribute="label"
            placeholder="Selecciona categoría..."
          />
        </UFormGroup>

        <!-- Rubro -->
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
            <template #leading><span class="text-gray-400 text-sm">{{ moneda === 'CRC' ? '₡' : '$' }}</span></template>
          </UInput>
        </UFormGroup>

        <!-- Descripción -->
        <UFormGroup label="Descripción">
          <UInput v-model="form.descripcion" placeholder="Ej: Supermercado, gasolina..." />
        </UFormGroup>

        <!-- Fecha -->
        <UFormGroup label="Fecha">
          <UInput v-model="form.fecha" type="date" />
        </UFormGroup>

        <!-- Recurrencia -->
        <UFormGroup label="Recurrencia">
          <USelect
            v-model="form.frecuencia_recurrencia"
            :options="opcionesFrecuencia"
            value-attribute="value"
            option-attribute="label"
            placeholder="Sin recurrencia"
          />
        </UFormGroup>
      </div>

      <template #footer>
        <div class="flex justify-end gap-2">
          <UButton color="gray" variant="outline" @click="abierto = false">Cancelar</UButton>
          <UButton
            :color="form.tipo === 'GASTO' ? 'red' : 'green'"
            :disabled="!puedeGuardar"
            :loading="guardando"
            @click="guardar"
          >
            {{ editando ? 'Guardar cambios' : `Registrar ${form.tipo === 'GASTO' ? 'gasto' : 'ingreso'}` }}
          </UButton>
        </div>
      </template>
    </UCard>
  </UModal>
</template>

<script setup lang="ts">
import type { Categoria, Moneda, MovimientoPresupuesto, RecurrenciaCustom, TipoMovimientoPresupuesto } from '~/types/api'

const props = defineProps<{
  categorias: Categoria[]
  moneda: Moneda
  mesActual: number
  movimiento?: MovimientoPresupuesto  // presente = modo edición
  recurrenciasCustom?: RecurrenciaCustom[]
}>()

const emit = defineEmits<{
  creado: [mov: MovimientoPresupuesto & { categoria_id: number }]
  actualizado: [mov: MovimientoPresupuesto]
}>()

const { post, patch } = useApi()
const abierto = defineModel<boolean>({ default: false })

const editando = computed(() => !!props.movimiento)

const MESES = useMeses().MESES_COMPLETOS
const CATEGORIA_LABELS = useCategoriaLabels()

function categoriaDeRubro(rubroId: number): number | undefined {
  for (const cat of props.categorias) {
    if (cat.rubros.some(r => r.id === rubroId)) return cat.id
  }
  return undefined
}

const FRECUENCIAS_ESTANDAR = [
  { value: null,           label: 'Sin recurrencia' },
  { value: 'QUINCENAL',    label: 'Quincenal' },
  { value: 'BISEMANAL',    label: 'Bisemanal' },
  { value: 'MENSUAL',      label: 'Mensual' },
  { value: 'TRIMESTRAL',   label: 'Trimestral' },
  { value: 'SEMESTRAL',    label: 'Semestral' },
  { value: 'ANUAL',        label: 'Anual' },
]

function labelCustom(r: RecurrenciaCustom): string {
  return r.dias ? `✦ ${r.nombre} (cada ${r.dias}d)` : `✦ ${r.nombre}`
}

const opcionesFrecuencia = computed(() => {
  const custom = (props.recurrenciasCustom ?? []).map(r => ({ value: r.nombre, label: labelCustom(r) }))
  return custom.length > 0
    ? [...FRECUENCIAS_ESTANDAR, { value: '__sep__', label: '─ Mis recurrencias ─', disabled: true }, ...custom]
    : FRECUENCIAS_ESTANDAR
})

function formVacio() {
  return {
    tipo: 'GASTO' as TipoMovimientoPresupuesto,
    mes: props.mesActual,
    categoria_id: undefined as number | undefined,
    rubro_id: undefined as number | undefined,
    monto: '',
    descripcion: '',
    fecha: new Date().toISOString().slice(0, 10),
    frecuencia_recurrencia: null as string | null,
  }
}

function formDeMovimiento(m: MovimientoPresupuesto) {
  return {
    tipo: m.tipo,
    mes: m.mes,
    categoria_id: categoriaDeRubro(m.rubro_id),
    rubro_id: m.rubro_id,
    monto: String(m.monto),
    descripcion: m.descripcion ?? '',
    fecha: m.fecha,
    frecuencia_recurrencia: m.frecuencia_recurrencia ?? null,
  }
}

const form = reactive(props.movimiento ? formDeMovimiento(props.movimiento) : formVacio())

// Cuando el modal se abre en modo edición, rellenar con los datos actuales
watch(abierto, (v) => {
  if (v) {
    const base = props.movimiento ? formDeMovimiento(props.movimiento) : formVacio()
    Object.assign(form, base)
  }
})

const guardando = ref(false)

const opcionesMes = MESES.map((l, i) => ({ value: i + 1, label: l }))

const opcionesCategorias = computed(() =>
  props.categorias.map(c => ({ value: c.id, label: CATEGORIA_LABELS[c.nombre] ?? c.nombre }))
)

const opcionesRubros = computed(() => {
  if (!form.categoria_id) return []
  const cat = props.categorias.find(c => c.id === Number(form.categoria_id))
  return cat?.rubros.map(r => ({ value: r.id, label: r.nombre })) ?? []
})

watch(() => form.categoria_id, (nuevo, viejo) => {
  if (nuevo !== viejo) form.rubro_id = undefined
})

const puedeGuardar = computed(() =>
  form.rubro_id != null && Number(form.monto) > 0 && form.fecha !== ''
)

async function guardar() {
  if (!puedeGuardar.value) return
  guardando.value = true
  try {
    const payload = {
      rubro_id: Number(form.rubro_id),
      mes: Number(form.mes),
      tipo: form.tipo,
      monto: Number(form.monto),
      descripcion: form.descripcion || null,
      fecha: form.fecha,
      frecuencia_recurrencia: form.frecuencia_recurrencia || null,
    }

    if (editando.value && props.movimiento) {
      const mov = await patch<MovimientoPresupuesto>(`/presupuesto/movimiento/${props.movimiento.id}`, payload)
      emit('actualizado', mov)
    } else {
      const mov = await post<MovimientoPresupuesto>('/presupuesto/movimiento', payload)
      emit('creado', { ...mov, categoria_id: Number(form.categoria_id) })
      // Reset solo al crear
      Object.assign(form, formVacio())
    }
    abierto.value = false
  } finally {
    guardando.value = false
  }
}
</script>
