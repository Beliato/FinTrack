<template>
  <div class="p-6 space-y-6">
    <div class="flex items-center justify-between">
      <h1 class="text-2xl font-bold text-gray-900 dark:text-white">Mis Metas</h1>
      <UButton icon="i-heroicons-plus" size="sm" @click="abrirModalNuevo">Nueva meta</UButton>
    </div>

    <div v-if="loading" class="flex justify-center py-12" role="status" aria-label="Cargando metas">
      <UIcon name="i-heroicons-arrow-path" class="w-8 h-8 animate-spin text-primary-500" aria-hidden="true" />
    </div>

    <UAlert v-else-if="!metas.length" color="blue" icon="i-heroicons-information-circle" description="No hay metas definidas aún." />

    <template v-else>
      <div v-for="(grupo, plazo) in metasAgrupadas" :key="plazo" class="space-y-3">
        <h2 class="text-sm font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wide">
          {{ PLAZO_LABELS[plazo as Plazo] }}
        </h2>
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <UCard v-for="meta in grupo" :key="meta.id">
            <div class="space-y-3">
              <!-- Header -->
              <div class="flex items-start justify-between gap-2">
                <div class="flex-1 min-w-0">
                  <h3 class="text-sm font-semibold text-gray-900 dark:text-white leading-snug">{{ meta.nombre }}</h3>
                  <p v-if="meta.rubro_nombre" class="text-xs text-gray-400 dark:text-gray-500 mt-0.5 truncate">
                    <UIcon name="i-heroicons-link" class="w-3 h-3 inline mr-1" />{{ meta.rubro_nombre }}
                  </p>
                </div>
                <div class="flex items-center gap-1 shrink-0">
                  <UBadge v-if="meta.en_progreso" color="green" variant="subtle" size="xs">En progreso</UBadge>
                  <UBadge :color="meta.tipo_seguimiento === 'CREDITO' ? 'red' : 'blue'" variant="subtle" size="xs">
                    {{ meta.tipo_seguimiento === 'CREDITO' ? 'Crédito' : 'Ahorro' }}
                  </UBadge>
                  <UButton icon="i-heroicons-pencil" color="gray" variant="ghost" size="xs" :aria-label="`Editar meta: ${meta.nombre}`" @click="abrirModalEditar(meta)" />
                  <UButton icon="i-heroicons-trash" color="red" variant="ghost" size="xs" :aria-label="`Eliminar meta: ${meta.nombre}`" @click="confirmarEliminar(meta)" />
                </div>
              </div>

              <!-- Info -->
              <div class="grid grid-cols-2 gap-2 text-xs text-gray-500 dark:text-gray-400">
                <span v-if="meta.anio_objetivo"><span aria-hidden="true">📅 </span>Año {{ meta.anio_objetivo }}</span>
                <span v-if="meta.valor_objetivo"><span aria-hidden="true">🎯 </span>{{ formatMoneda(meta.valor_objetivo, meta.moneda) }}</span>
                <span v-if="meta.descripcion" class="col-span-2 text-gray-400 italic truncate">{{ meta.descripcion }}</span>
              </div>

              <!-- Progreso desde bolsillo -->
              <div v-if="meta.saldo_bolsillo != null && meta.valor_objetivo">
                <div class="flex justify-between text-xs text-gray-500 dark:text-gray-400 mb-1">
                  <span>Bolsillo: {{ formatMoneda(meta.saldo_bolsillo, meta.moneda) }}</span>
                  <span class="font-medium">{{ procentaje(meta.saldo_bolsillo, meta.valor_objetivo) }}%</span>
                </div>
                <UProgress :value="procentaje(meta.saldo_bolsillo, meta.valor_objetivo)" color="primary" :aria-label="`Progreso ${meta.nombre}: ${procentaje(meta.saldo_bolsillo, meta.valor_objetivo)}%`" />
              </div>

              <!-- Progreso desde rubro del presupuesto -->
              <div v-else-if="meta.acumulado_rubro != null && meta.valor_objetivo">
                <template v-if="meta.tipo_seguimiento === 'AHORRO'">
                  <div class="flex justify-between text-xs mb-1">
                    <span class="text-gray-500">Acumulado: <span class="font-medium text-green-600 dark:text-green-400">{{ formatMoneda(meta.acumulado_rubro, meta.moneda) }}</span></span>
                    <span class="text-gray-500">{{ procentaje(meta.acumulado_rubro, meta.valor_objetivo) }}%</span>
                  </div>
                  <UProgress :value="procentaje(meta.acumulado_rubro, meta.valor_objetivo)" color="green" :aria-label="`Progreso ahorro ${meta.nombre}: ${procentaje(meta.acumulado_rubro, meta.valor_objetivo)}%`" />
                  <p class="text-xs text-gray-400 mt-1">
                    Falta: {{ formatMoneda(Math.max(0, meta.valor_objetivo - meta.acumulado_rubro), meta.moneda) }}
                  </p>
                </template>
                <template v-else>
                  <!-- Crédito: mostrar saldo restante -->
                  <div class="flex justify-between text-xs mb-1">
                    <span class="text-gray-500">Pagado: <span class="font-medium text-blue-600 dark:text-blue-400">{{ formatMoneda(meta.acumulado_rubro, meta.moneda) }}</span></span>
                    <span class="text-gray-500">{{ procentaje(meta.acumulado_rubro, meta.valor_objetivo) }}%</span>
                  </div>
                  <UProgress :value="procentaje(meta.acumulado_rubro, meta.valor_objetivo)" color="blue" :aria-label="`Progreso pago ${meta.nombre}: ${procentaje(meta.acumulado_rubro, meta.valor_objetivo)}%`" />
                  <p class="text-xs text-gray-400 mt-1">
                    Saldo restante: {{ formatMoneda(Math.max(0, meta.valor_objetivo - meta.acumulado_rubro), meta.moneda) }}
                  </p>
                </template>
              </div>
            </div>
          </UCard>
        </div>
      </div>
    </template>

    <!-- Modal crear / editar -->
    <UModal v-model="modalAbierto">
      <UCard>
        <template #header>
          <h3 class="font-semibold">{{ editando ? 'Editar meta' : 'Nueva meta' }}</h3>
        </template>
        <div class="space-y-3">
          <UFormGroup label="Nombre">
            <UInput v-model="form.nombre" class="w-full" placeholder="Ej: Fondo de emergencia" />
          </UFormGroup>

          <UFormGroup label="Plazo">
            <USelect v-model="form.plazo" :options="plazoOpciones" class="w-full" />
          </UFormGroup>

          <div class="grid grid-cols-2 gap-3">
            <UFormGroup label="Año objetivo">
              <UInput v-model.number="form.anio_objetivo" type="number" class="w-full" placeholder="2027" />
            </UFormGroup>
            <UFormGroup :label="form.tipo_seguimiento === 'CREDITO' ? 'Deuda total' : 'Valor objetivo'">
              <UInput v-model.number="form.valor_objetivo" type="number" class="w-full" placeholder="0" />
            </UFormGroup>
          </div>

          <UFormGroup label="Moneda">
            <USelect v-model="form.moneda" :options="monedaOpciones" class="w-full" />
          </UFormGroup>

          <!-- Tipo de seguimiento -->
          <UFormGroup label="Tipo de seguimiento">
            <div class="flex gap-2">
              <UButton
                size="sm"
                :color="form.tipo_seguimiento === 'AHORRO' ? 'green' : 'gray'"
                :variant="form.tipo_seguimiento === 'AHORRO' ? 'solid' : 'outline'"
                @click="form.tipo_seguimiento = 'AHORRO'"
              >
                <UIcon name="i-heroicons-arrow-trending-up" class="w-4 h-4 mr-1" /> Ahorro
              </UButton>
              <UButton
                size="sm"
                :color="form.tipo_seguimiento === 'CREDITO' ? 'blue' : 'gray'"
                :variant="form.tipo_seguimiento === 'CREDITO' ? 'solid' : 'outline'"
                @click="form.tipo_seguimiento = 'CREDITO'"
              >
                <UIcon name="i-heroicons-credit-card" class="w-4 h-4 mr-1" /> Crédito
              </UButton>
            </div>
          </UFormGroup>

          <!-- Vincular a rubro -->
          <UFormGroup label="Vincular a rubro del presupuesto">
            <div class="space-y-2">
              <div class="flex gap-2">
                <USelect
                  v-model="rubroForm.anio"
                  :options="aniosPresupuesto"
                  value-attribute="value"
                  option-attribute="label"
                  placeholder="Año..."
                  class="w-28"
                  @change="cargarPresupuestoParaRubro"
                />
                <USelect
                  v-model="rubroForm.categoriaId"
                  :options="categoriasParaRubro"
                  value-attribute="value"
                  option-attribute="label"
                  placeholder="Categoría..."
                  class="flex-1"
                  :disabled="!categoriasParaRubro.length"
                />
              </div>
              <USelect
                v-model="form.rubro_id"
                :options="rubrosParaRubro"
                value-attribute="value"
                option-attribute="label"
                placeholder="Selecciona un rubro (opcional)..."
                class="w-full"
                :disabled="!rubrosParaRubro.length"
              />
              <p v-if="form.rubro_id" class="text-xs text-primary-500 flex items-center gap-1">
                <UIcon name="i-heroicons-link" class="w-3 h-3" />
                Los movimientos de ese rubro actualizarán el progreso automáticamente
              </p>
              <UButton v-if="form.rubro_id" size="xs" color="gray" variant="ghost" @click="form.rubro_id = undefined">
                Quitar vínculo
              </UButton>
            </div>
          </UFormGroup>

          <UFormGroup label="Descripción">
            <UInput v-model="form.descripcion" class="w-full" placeholder="Descripción opcional..." />
          </UFormGroup>

          <UCheckbox v-model="form.en_progreso" label="Ya estoy trabajando en esta meta" />
        </div>

        <template #footer>
          <div class="flex justify-end gap-2">
            <UButton color="gray" variant="outline" @click="modalAbierto = false">Cancelar</UButton>
            <UButton :loading="guardando" @click="guardar">
              {{ editando ? 'Guardar cambios' : 'Crear meta' }}
            </UButton>
          </div>
        </template>
      </UCard>
    </UModal>
  </div>
</template>

<script setup lang="ts">
import type { Meta, Moneda, Plazo, Presupuesto, TipoSeguimiento } from '~/types/api'

const { get, post, put, del } = useApi()
const { formatMoneda } = useCurrency()
const { resolver: resolverClienteId } = useClienteId()

const PLAZO_LABELS: Record<Plazo, string> = {
  CORTO: 'Corto plazo (hasta 1 año)',
  MEDIANO: 'Mediano plazo (2-5 años)',
  LARGO: 'Largo plazo (+5 años)',
}

const plazoOpciones = [
  { label: 'Corto plazo (1 año)', value: 'CORTO' },
  { label: 'Mediano plazo (2-5 años)', value: 'MEDIANO' },
  { label: 'Largo plazo (+5 años)', value: 'LARGO' },
]

const monedaOpciones = [
  { label: 'Colones (₡)', value: 'CRC' },
  { label: 'Dólares ($)', value: 'USD' },
]

const CATEGORIA_LABELS: Record<string, string> = {
  INGRESOS: 'Ingresos', AHORROS_PROVISIONES: 'Ahorros / Provisiones',
  VIVIENDA: 'Vivienda', SERVICIOS: 'Servicios', MEDICINA: 'Medicina',
  MOVILIDAD: 'Movilidad', ALIMENTACION: 'Alimentación y Hogar',
  CREDITOS: 'Créditos', RECREACION: 'Recreación', MASCOTAS: 'Mascotas',
  REGALOS: 'Regalos', OTROS: 'Otros', IMPREVISTOS: 'Imprevistos',
}

const loading = ref(true)
const metas = ref<Meta[]>([])
const modalAbierto = ref(false)
const guardando = ref(false)
const editando = ref<Meta | null>(null)
let clienteId = 0

// Selector de rubro
const presupuestosDisponibles = ref<Presupuesto[]>([])
const presupuestoRubro = ref<Presupuesto | null>(null)
const rubroForm = reactive({ anio: undefined as number | undefined, categoriaId: undefined as number | undefined })

const aniosPresupuesto = computed(() =>
  presupuestosDisponibles.value.map(p => ({ value: p.anio, label: String(p.anio) }))
)

const categoriasParaRubro = computed(() => {
  if (!presupuestoRubro.value) return []
  return presupuestoRubro.value.categorias.map(c => ({
    value: c.id,
    label: CATEGORIA_LABELS[c.nombre] ?? c.nombre,
  }))
})

const rubrosParaRubro = computed(() => {
  if (!presupuestoRubro.value || !rubroForm.categoriaId) return []
  const cat = presupuestoRubro.value.categorias.find(c => c.id === Number(rubroForm.categoriaId))
  return cat?.rubros.map(r => ({ value: r.id, label: r.nombre })) ?? []
})

async function cargarPresupuestoParaRubro() {
  if (!rubroForm.anio) return
  presupuestoRubro.value = await get<Presupuesto>(`/presupuesto/${clienteId}/${Number(rubroForm.anio)}`)
  rubroForm.categoriaId = undefined
  form.rubro_id = undefined
}

watch(() => rubroForm.categoriaId, () => { form.rubro_id = undefined })

// Form
const form = reactive({
  nombre: '',
  plazo: 'CORTO' as Plazo,
  anio_objetivo: undefined as number | undefined,
  valor_objetivo: undefined as number | undefined,
  moneda: 'CRC' as Moneda,
  tipo_seguimiento: 'AHORRO' as TipoSeguimiento,
  rubro_id: undefined as number | undefined,
  descripcion: '',
  en_progreso: false,
})

function resetForm() {
  form.nombre = ''
  form.plazo = 'CORTO'
  form.anio_objetivo = undefined
  form.valor_objetivo = undefined
  form.moneda = 'CRC'
  form.tipo_seguimiento = 'AHORRO'
  form.rubro_id = undefined
  form.descripcion = ''
  form.en_progreso = false
  rubroForm.anio = undefined
  rubroForm.categoriaId = undefined
  presupuestoRubro.value = null
}

function abrirModalNuevo() {
  editando.value = null
  resetForm()
  modalAbierto.value = true
}

function abrirModalEditar(meta: Meta) {
  editando.value = meta
  form.nombre = meta.nombre
  form.plazo = meta.plazo
  form.anio_objetivo = meta.anio_objetivo ?? undefined
  form.valor_objetivo = meta.valor_objetivo ?? undefined
  form.moneda = meta.moneda
  form.tipo_seguimiento = meta.tipo_seguimiento
  form.rubro_id = meta.rubro_id ?? undefined
  form.descripcion = meta.descripcion ?? ''
  form.en_progreso = meta.en_progreso
  rubroForm.anio = undefined
  rubroForm.categoriaId = undefined
  presupuestoRubro.value = null
  modalAbierto.value = true
}

async function guardar() {
  if (!form.nombre.trim()) return
  guardando.value = true
  try {
    const payload = { ...form, rubro_id: form.rubro_id ? Number(form.rubro_id) : undefined }
    if (editando.value) {
      const actualizada = await put<Meta>(`/metas/${editando.value.id}`, payload)
      const idx = metas.value.findIndex(m => m.id === editando.value!.id)
      if (idx !== -1) metas.value[idx] = actualizada
    } else {
      const nueva = await post<Meta>(`/metas/${clienteId}`, payload)
      metas.value.unshift(nueva)
    }
    modalAbierto.value = false
  } finally {
    guardando.value = false
  }
}

async function confirmarEliminar(meta: Meta) {
  if (!confirm(`¿Eliminar la meta "${meta.nombre}"?`)) return
  await del(`/metas/${meta.id}`)
  metas.value = metas.value.filter(m => m.id !== meta.id)
}

function procentaje(actual: number, total: number): number {
  return Math.min(100, Math.round((actual / total) * 100))
}

const metasAgrupadas = computed(() => {
  const orden: Plazo[] = ['CORTO', 'MEDIANO', 'LARGO']
  const grupos: Partial<Record<Plazo, Meta[]>> = {}
  for (const p of orden) {
    const grupo = metas.value.filter(m => m.plazo === p)
    if (grupo.length) grupos[p] = grupo
  }
  return grupos
})

async function cargar() {
  try {
    const [ms, ps] = await Promise.all([
      get<Meta[]>(`/metas/${clienteId}`),
      get<Presupuesto[]>(`/presupuesto/${clienteId}/lista`).catch(() => [] as Presupuesto[]),
    ])
    metas.value = ms
    presupuestosDisponibles.value = ps
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  clienteId = await resolverClienteId()
  if (clienteId) await cargar()
  else loading.value = false
})
</script>
