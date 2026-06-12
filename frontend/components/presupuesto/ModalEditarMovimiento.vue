<template>
  <UModal v-model="abierto">
    <UCard>
      <template #header>
        <div class="flex items-center justify-between">
          <h3 class="text-base font-semibold text-gray-900 dark:text-white">Editar movimiento</h3>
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

        <UFormGroup label="Monto">
          <UInput v-model="form.monto" type="number" placeholder="0">
            <template #leading><span class="text-gray-400 text-sm">{{ monedaMov === 'CRC' ? '₡' : '$' }}</span></template>
          </UInput>
          <p v-if="movimiento?.moneda && movimiento.moneda !== moneda" class="text-xs text-gray-400 mt-1">
            Este movimiento está en {{ movimiento.moneda }}.
          </p>
        </UFormGroup>

        <UFormGroup label="Descripción">
          <UInput v-model="form.descripcion" placeholder="Ej: Supermercado, gasolina..." />
        </UFormGroup>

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
            color="primary"
            :disabled="Number(form.monto) <= 0"
            :loading="guardando"
            @click="guardar"
          >
            Guardar cambios
          </UButton>
        </div>
      </template>
    </UCard>
  </UModal>
</template>

<script setup lang="ts">
import type { Moneda, MovimientoPresupuesto, RecurrenciaCustom, TipoMovimientoPresupuesto } from '~/types/api'

const props = defineProps<{
  movimiento: MovimientoPresupuesto | null
  moneda: Moneda
  recurrenciasCustom?: RecurrenciaCustom[]
}>()

const emit = defineEmits<{
  actualizado: [mov: MovimientoPresupuesto]
}>()

const { patch } = useApi()
const abierto = defineModel<boolean>({ default: false })
const guardando = ref(false)

// La moneda del movimiento (null = moneda del presupuesto). La edición conserva
// la moneda con la que se registró; solo se edita el monto.
const monedaMov = computed<Moneda>(() => props.movimiento?.moneda ?? props.moneda)

const FRECUENCIAS_ESTANDAR = [
  { value: undefined,     label: 'Sin recurrencia' },
  { value: 'QUINCENAL',   label: 'Quincenal' },
  { value: 'BISEMANAL',   label: 'Bisemanal' },
  { value: 'MENSUAL',     label: 'Mensual' },
  { value: 'TRIMESTRAL',  label: 'Trimestral' },
  { value: 'SEMESTRAL',   label: 'Semestral' },
  { value: 'ANUAL',       label: 'Anual' },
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

const form = reactive({
  tipo: 'GASTO' as TipoMovimientoPresupuesto,
  monto: '',
  descripcion: '',
  fecha: '',
  // undefined (no null) porque USelect de Nuxt UI no acepta null como valor;
  // al guardar se convierte a null para la API.
  frecuencia_recurrencia: undefined as string | undefined,
})

// Rellenar el form cuando cambia el movimiento seleccionado
watch(() => props.movimiento, (mov) => {
  if (mov) {
    form.tipo = mov.tipo
    form.monto = String(mov.monto)
    form.descripcion = mov.descripcion ?? ''
    form.fecha = mov.fecha
    form.frecuencia_recurrencia = mov.frecuencia_recurrencia ?? undefined
  }
}, { immediate: true })

async function guardar() {
  if (!props.movimiento || Number(form.monto) <= 0) return
  guardando.value = true
  try {
    const actualizado = await patch<MovimientoPresupuesto>(
      `/presupuesto/movimiento/${props.movimiento.id}`,
      {
        tipo: form.tipo,
        monto: Number(form.monto),
        descripcion: form.descripcion || null,
        fecha: form.fecha,
        frecuencia_recurrencia: form.frecuencia_recurrencia || null,
      }
    )
    emit('actualizado', actualizado)
    abierto.value = false
  } finally {
    guardando.value = false
  }
}
</script>
