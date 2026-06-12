<template>
  <UModal v-model="abierto" :ui="{ width: 'sm:max-w-3xl' }">
    <UCard>
      <template #header>
        <div class="flex items-center justify-between">
          <h3 class="text-base font-semibold text-gray-900 dark:text-white">
            Cierre de {{ MESES[mes - 1] }} {{ anio }}
          </h3>
          <UButton icon="i-heroicons-x-mark" color="gray" variant="ghost" size="xs" aria-label="Cerrar modal" @click="abierto = false" />
        </div>
      </template>

      <div v-if="loading" class="flex justify-center py-10" role="status" aria-label="Calculando cierre">
        <UIcon name="i-heroicons-arrow-path" class="w-6 h-6 animate-spin text-gray-400" aria-hidden="true" />
      </div>

      <UAlert v-else-if="error" color="red" :description="error" />

      <!-- ── Paso 2: destinar superávit a un ahorro ─────────────────────────── -->
      <div v-else-if="paso === 'superavit' && data" class="space-y-5">
        <div class="rounded-lg p-4 bg-green-50 dark:bg-green-900/20 text-center">
          <UIcon name="i-heroicons-check-circle" class="w-8 h-8 text-green-500 mx-auto" aria-hidden="true" />
          <p class="text-sm text-gray-600 dark:text-gray-300 mt-1">Mes cerrado con</p>
          <p class="text-xl font-bold text-green-600 dark:text-green-400">Superávit de {{ fmt(data.resumen.monto) }}</p>
          <p class="text-xs text-gray-500 dark:text-gray-400 mt-2">
            ¿Quieres apartar el sobrante (o parte de él) a un ahorro antes de terminar?
          </p>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <UFormGroup label="Bolsillo de ahorro">
            <USelect v-model="deposito.bolsillo_id" :options="opcionesBolsillos" value-attribute="value" option-attribute="label" placeholder="Seleccionar..." />
          </UFormGroup>
          <UFormGroup label="Rubro (Ahorros / Provisiones)">
            <USelect v-model="deposito.rubro_id" :options="opcionesRubrosAhorro" value-attribute="value" option-attribute="label" placeholder="Seleccionar..." />
          </UFormGroup>
          <UFormGroup label="Monto a apartar">
            <UInput v-model="deposito.monto" type="number">
              <template #leading><span class="text-gray-400 text-sm">{{ moneda === 'CRC' ? '₡' : '$' }}</span></template>
            </UInput>
          </UFormGroup>
          <UFormGroup label="Fecha">
            <UInput v-model="deposito.fecha" type="date" />
          </UFormGroup>
        </div>
        <p v-if="monedaDistinta" class="text-xs text-gray-400">
          El bolsillo está en {{ bolsilloMoneda }}; se convertirá con el tipo de cambio actual ({{ tc ?? '—' }}).
        </p>
      </div>

      <!-- ── Paso 1: análisis del cierre ────────────────────────────────────── -->
      <div v-else-if="data" class="space-y-5">
        <UAlert
          v-if="data.cerrado_en"
          color="blue"
          icon="i-heroicons-information-circle"
          :description="`Este mes ya fue cerrado el ${fechaCerrado}. Volver a aplicarlo reemplaza el cierre anterior.`"
        />

        <!-- Resultado del mes -->
        <div
          class="rounded-lg p-4 flex items-center justify-between"
          :class="data.resumen.estado === 'SUPERAVIT'
            ? 'bg-green-50 dark:bg-green-900/20'
            : data.resumen.estado === 'DEFICIT' ? 'bg-red-50 dark:bg-red-900/20' : 'bg-gray-50 dark:bg-gray-800/40'"
        >
          <div>
            <p class="text-xs text-gray-500 dark:text-gray-400">El mes cerró con</p>
            <p
              class="text-xl font-bold"
              :class="data.resumen.estado === 'SUPERAVIT'
                ? 'text-green-600 dark:text-green-400'
                : data.resumen.estado === 'DEFICIT' ? 'text-red-600 dark:text-red-400' : 'text-gray-600 dark:text-gray-300'"
            >
              {{ estadoLabel }} {{ data.resumen.estado !== 'EQUILIBRIO' ? fmt(data.resumen.monto) : '' }}
            </p>
          </div>
          <div class="text-right text-xs text-gray-500 dark:text-gray-400 space-y-0.5">
            <p>Ingresos: <span class="font-medium text-gray-700 dark:text-gray-300">{{ fmt(data.resumen.total_ingresos) }}</span></p>
            <p>Ahorros: <span class="font-medium text-gray-700 dark:text-gray-300">{{ fmt(data.resumen.total_ahorros) }}</span></p>
            <p>Gastos: <span class="font-medium text-gray-700 dark:text-gray-300">{{ fmt(data.resumen.total_gastos) }}</span></p>
          </div>
        </div>

        <!-- Análisis IA del cierre -->
        <div>
          <div class="flex items-center justify-between">
            <h4 class="text-sm font-semibold text-gray-700 dark:text-gray-300 flex items-center gap-1">
              <UIcon name="i-heroicons-sparkles" class="w-4 h-4 text-violet-500" aria-hidden="true" />
              Análisis IA
            </h4>
            <UButton
              v-if="!analisisIa"
              size="2xs"
              variant="soft"
              color="violet"
              icon="i-heroicons-sparkles"
              :loading="generandoAnalisis"
              @click="generarAnalisis"
            >
              Generar análisis
            </UButton>
          </div>
          <p v-if="errorAnalisis" class="text-xs text-red-500 mt-2">{{ errorAnalisis }}</p>
          <p
            v-else-if="analisisIa"
            class="text-xs text-gray-600 dark:text-gray-300 mt-2 p-3 rounded-lg bg-violet-50 dark:bg-violet-900/20 whitespace-pre-line"
          >
            {{ analisisIa }}
          </p>
        </div>

        <!-- Rubros sobregirados -->
        <div v-if="sobregirados.length">
          <h4 class="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2 flex items-center gap-1">
            <UIcon name="i-heroicons-exclamation-triangle" class="w-4 h-4 text-amber-500" aria-hidden="true" />
            Rubros que se pasaron del presupuesto
          </h4>
          <ul class="space-y-1">
            <li
              v-for="aj in sobregirados"
              :key="`sg-${aj.rubro_id}`"
              class="flex items-center justify-between text-xs px-3 py-1.5 rounded bg-amber-50 dark:bg-amber-900/20"
            >
              <span class="text-gray-700 dark:text-gray-300">
                {{ aj.categoria_display }} · <span class="font-medium">{{ aj.rubro_nombre }}</span>
              </span>
              <span class="text-amber-700 dark:text-amber-400">
                {{ fmt(aj.ejecutado_actual) }} / {{ fmt(aj.presupuestado_actual) }}
                <span class="font-semibold">(+{{ fmt(aj.exceso) }})</span>
              </span>
            </li>
          </ul>
        </div>

        <!-- Ajustes propuestos -->
        <div>
          <div class="flex items-center justify-between mb-2">
            <h4 class="text-sm font-semibold text-gray-700 dark:text-gray-300">
              Ajustes para {{ MESES[data.mes_siguiente - 1] }} {{ data.anio_siguiente }}
            </h4>
            <div class="flex gap-2">
              <UButton size="2xs" variant="ghost" color="gray" @click="marcarTodos(true)">Aceptar todos</UButton>
              <UButton size="2xs" variant="ghost" color="gray" @click="marcarTodos(false)">Rechazar todos</UButton>
            </div>
          </div>
          <p class="text-xs text-gray-400 mb-2">
            Valor sugerido por la predicción. Puedes editar el monto o rechazar el ajuste (se mantiene el actual).
          </p>
          <p v-if="esDiciembreSinPresupuesto" class="text-xs text-violet-500 mb-2">
            Aún no existe el presupuesto {{ data.anio_siguiente }}: se creará automáticamente con la misma estructura al aplicar.
          </p>
          <div class="overflow-x-auto max-h-[40vh] overflow-y-auto">
            <table class="w-full text-xs">
              <thead class="sticky top-0 bg-white dark:bg-gray-900">
                <tr class="border-b border-gray-200 dark:border-gray-700 text-gray-500">
                  <th scope="col" class="text-left py-2 pr-2 font-medium w-8"><span class="sr-only">Aceptar</span></th>
                  <th scope="col" class="text-left py-2 pr-3 font-medium">Rubro</th>
                  <th scope="col" class="text-right py-2 px-2 font-medium">Actual</th>
                  <th scope="col" class="text-right py-2 px-2 font-medium">Sugerido</th>
                  <th scope="col" class="text-right py-2 pl-2 font-medium">Nuevo monto</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="fila in filas"
                  :key="fila.rubro_id"
                  class="border-b border-gray-100 dark:border-gray-800"
                  :class="fila.aceptado ? '' : 'opacity-50'"
                >
                  <td class="py-1.5 pr-2">
                    <UCheckbox v-model="fila.aceptado" :aria-label="`Aceptar ajuste de ${fila.rubro_nombre}`" />
                  </td>
                  <td class="py-1.5 pr-3 text-gray-700 dark:text-gray-300">
                    <span class="block">{{ fila.rubro_nombre }}</span>
                    <span class="text-[10px] text-gray-400">{{ fila.categoria_display }}</span>
                  </td>
                  <td class="py-1.5 px-2 text-right text-gray-500 dark:text-gray-400">{{ fmt(fila.presupuestado_actual) }}</td>
                  <td class="py-1.5 px-2 text-right">
                    <span :class="deltaClass(fila.delta)">{{ fmt(fila.valor_sugerido) }}</span>
                  </td>
                  <td class="py-1.5 pl-2 text-right">
                    <UInput
                      v-model.number="fila.valor"
                      type="number"
                      size="2xs"
                      :disabled="!fila.aceptado"
                      class="w-24 ml-auto"
                    />
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <template #footer>
        <!-- Footer paso 2 -->
        <div v-if="paso === 'superavit'" class="flex justify-end gap-2">
          <UButton color="gray" variant="outline" @click="terminar">Omitir</UButton>
          <UButton
            color="green"
            icon="i-heroicons-arrow-down-on-square-stack"
            :disabled="!puedeDepositar"
            :loading="depositando"
            @click="depositarSobrante"
          >
            Apartar a ahorro
          </UButton>
        </div>
        <!-- Footer paso 1 -->
        <div v-else class="flex items-center justify-between gap-2">
          <span class="text-xs text-gray-400">{{ nAceptados }} ajuste{{ nAceptados === 1 ? '' : 's' }} seleccionado{{ nAceptados === 1 ? '' : 's' }}</span>
          <div class="flex gap-2">
            <UButton color="gray" variant="outline" @click="abierto = false">Cancelar</UButton>
            <UButton
              color="primary"
              icon="i-heroicons-check"
              :disabled="!data"
              :loading="aplicando"
              @click="aplicar"
            >
              {{ nAceptados > 0 ? 'Cerrar y aplicar ajustes' : 'Cerrar sin ajustes' }}
            </UButton>
          </div>
        </div>
      </template>
    </UCard>
  </UModal>
</template>

<script setup lang="ts">
import type { Bolsillo, Categoria, Moneda, MovimientoPresupuesto } from '~/types/api'

interface Ajuste {
  rubro_id: number
  categoria: string
  categoria_display: string
  rubro_nombre: string
  presupuestado_actual: number
  ejecutado_actual: number
  sobregiro: boolean
  exceso: number
  valor_sugerido: number
  delta: number
  confianza: string
  n_datos: number
}

interface CierreData {
  anio: number
  mes: number
  anio_siguiente: number
  mes_siguiente: number
  moneda: Moneda
  cerrado_en: string | null
  resumen: {
    estado: 'SUPERAVIT' | 'DEFICIT' | 'EQUILIBRIO'
    saldo: number
    monto: number
    total_ingresos: number
    total_ahorros: number
    total_gastos: number
  }
  ajustes: Ajuste[]
}

interface AplicarResponse {
  ok: boolean
  aplicados: number
  anio_destino: number
  mes_destino: number
  presupuesto_creado: boolean
  estado: string
  saldo: number
}

interface Fila extends Ajuste {
  aceptado: boolean
  valor: number
}

const props = defineProps<{
  clienteId: number
  anio: number
  mes: number
  moneda: Moneda
  // Opcionales: si están presentes, tras un cierre con superávit se ofrece
  // apartar el sobrante a un bolsillo (paso 2).
  categorias?: Categoria[]
  bolsillos?: Bolsillo[]
}>()

const emit = defineEmits<{
  aplicado: [aplicados: number]
  deposito: [mov: MovimientoPresupuesto]
}>()

const abierto = defineModel<boolean>({ default: false })
const { get, post } = useApi()
const { formatMoneda } = useCurrency()
const { fetchTc, tc } = useTipoCambio()
const toast = useToast()
const MESES = useMeses().MESES_COMPLETOS

const loading = ref(false)
const error = ref<string | null>(null)
const data = ref<CierreData | null>(null)
const filas = ref<Fila[]>([])
const aplicando = ref(false)
const paso = ref<'analisis' | 'superavit'>('analisis')

// ── Análisis IA del cierre ────────────────────────────────────────────────────

const analisisIa = ref<string | null>(null)
const generandoAnalisis = ref(false)
const errorAnalisis = ref<string | null>(null)

async function generarAnalisis() {
  generandoAnalisis.value = true
  errorAnalisis.value = null
  try {
    const res = await post<{ analisis: string }>(
      `/ia/${props.clienteId}/${props.anio}/${props.mes}/analisis-cierre`,
      {}
    )
    analisisIa.value = res.analisis
  } catch (e: unknown) {
    errorAnalisis.value = e instanceof Error ? e.message : 'Error al generar el análisis'
  } finally {
    generandoAnalisis.value = false
  }
}

// ── Paso 2: depósito del sobrante ─────────────────────────────────────────────

const depositando = ref(false)
const deposito = reactive({
  bolsillo_id: undefined as number | undefined,
  rubro_id: undefined as number | undefined,
  monto: '',
  fecha: '',
})

const opcionesBolsillos = computed(() =>
  (props.bolsillos ?? []).map(b => ({ value: b.id, label: `${b.nombre} (${b.moneda})` }))
)

const opcionesRubrosAhorro = computed(() =>
  (props.categorias ?? [])
    .filter(c => c.nombre === 'AHORROS_PROVISIONES')
    .flatMap(c => c.rubros.map(r => ({ value: r.id, label: r.nombre })))
)

const bolsilloMoneda = computed<Moneda>(() =>
  (props.bolsillos ?? []).find(b => b.id === Number(deposito.bolsillo_id))?.moneda ?? props.moneda
)
const monedaDistinta = computed(() => bolsilloMoneda.value !== props.moneda)

const puedeDepositar = computed(() =>
  deposito.bolsillo_id != null && deposito.rubro_id != null &&
  Number(deposito.monto) > 0 && deposito.fecha !== '' &&
  (!monedaDistinta.value || (tc.value ?? 0) > 0)
)

const ofreceDeposito = computed(() =>
  opcionesBolsillos.value.length > 0 && opcionesRubrosAhorro.value.length > 0
)

// ── Helpers ───────────────────────────────────────────────────────────────────

function fmt(v: number): string {
  return formatMoneda(v, data.value?.moneda ?? props.moneda)
}

const estadoLabel = computed(() => {
  const e = data.value?.resumen.estado
  return e === 'SUPERAVIT' ? 'Superávit de' : e === 'DEFICIT' ? 'Déficit de' : 'Equilibrio'
})

const fechaCerrado = computed(() =>
  data.value?.cerrado_en ? new Date(data.value.cerrado_en).toLocaleDateString('es-CR') : ''
)

const esDiciembreSinPresupuesto = computed(() =>
  data.value != null && data.value.anio_siguiente > data.value.anio
)

const sobregirados = computed(() => (data.value?.ajustes ?? []).filter(a => a.sobregiro))
const nAceptados = computed(() => filas.value.filter(f => f.aceptado).length)

function deltaClass(delta: number): string {
  if (delta > 0) return 'text-red-600 dark:text-red-400'
  if (delta < 0) return 'text-green-600 dark:text-green-400'
  return 'text-gray-500'
}

function marcarTodos(v: boolean) {
  filas.value.forEach(f => { f.aceptado = v })
}

// ── Acciones ──────────────────────────────────────────────────────────────────

async function cargar() {
  loading.value = true
  error.value = null
  data.value = null
  paso.value = 'analisis'
  try {
    const res = await get<CierreData>(`/cierre/${props.clienteId}?anio=${props.anio}&mes=${props.mes}`)
    data.value = res
    filas.value = res.ajustes.map(a => ({ ...a, aceptado: true, valor: a.valor_sugerido }))
  } catch (e: unknown) {
    error.value = e instanceof Error ? e.message : 'Error al calcular el cierre'
  } finally {
    loading.value = false
  }
}

async function aplicar() {
  if (!data.value) return
  const ajustes = filas.value
    .filter(f => f.aceptado)
    .map(f => ({ rubro_id: f.rubro_id, nuevo_valor: Number(f.valor) }))
  aplicando.value = true
  try {
    const res = await post<AplicarResponse>(`/cierre/${props.clienteId}/aplicar`, {
      anio: props.anio,
      mes: props.mes,
      ajustes,
    })
    toast.add({
      title: `Mes cerrado · ${res.aplicados} ajuste${res.aplicados === 1 ? '' : 's'} aplicado${res.aplicados === 1 ? '' : 's'}`,
      description: res.presupuesto_creado
        ? `Se creó el presupuesto ${res.anio_destino} con la estructura actual.`
        : `Presupuesto de ${MESES[res.mes_destino - 1]} ${res.anio_destino} actualizado.`,
      color: 'green',
      icon: 'i-heroicons-check-circle',
    })
    emit('aplicado', res.aplicados)

    // Superávit + datos para depositar → ofrecer apartar el sobrante.
    if (data.value.resumen.estado === 'SUPERAVIT' && data.value.resumen.monto > 0 && ofreceDeposito.value) {
      deposito.monto = String(data.value.resumen.monto)
      // Último día del mes cerrado.
      deposito.fecha = new Date(props.anio, props.mes, 0).toISOString().slice(0, 10)
      fetchTc()
      paso.value = 'superavit'
    } else {
      abierto.value = false
    }
  } catch (e: unknown) {
    toast.add({
      title: 'Error al aplicar el cierre',
      description: e instanceof Error ? e.message : undefined,
      color: 'red',
      icon: 'i-heroicons-exclamation-triangle',
    })
  } finally {
    aplicando.value = false
  }
}

async function depositarSobrante() {
  if (!puedeDepositar.value) return
  depositando.value = true
  try {
    const mov = await post<MovimientoPresupuesto>('/presupuesto/deposito-ahorro', {
      rubro_id: Number(deposito.rubro_id),
      mes: props.mes,
      monto: Number(deposito.monto),
      fecha: deposito.fecha,
      bolsillo_id: Number(deposito.bolsillo_id),
      descripcion: `Superávit del cierre de ${MESES[props.mes - 1]} ${props.anio}`,
      tipo_cambio: monedaDistinta.value ? tc.value : null,
    })
    toast.add({
      title: 'Sobrante apartado al ahorro',
      color: 'green',
      icon: 'i-heroicons-banknotes',
    })
    emit('deposito', mov)
    abierto.value = false
  } catch (e: unknown) {
    toast.add({
      title: 'Error al apartar el sobrante',
      description: e instanceof Error ? e.message : undefined,
      color: 'red',
      icon: 'i-heroicons-exclamation-triangle',
    })
  } finally {
    depositando.value = false
  }
}

function terminar() {
  abierto.value = false
}

// Cargar al abrir; limpiar el paso 2 al cerrar.
watch(abierto, (v) => {
  if (v) cargar()
  else {
    paso.value = 'analisis'
    deposito.bolsillo_id = undefined
    deposito.rubro_id = undefined
    deposito.monto = ''
    analisisIa.value = null
    errorAnalisis.value = null
  }
})
</script>
