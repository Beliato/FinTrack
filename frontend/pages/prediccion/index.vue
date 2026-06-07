<template>
  <div class="p-4 sm:p-6 space-y-4 sm:space-y-6">
    <!-- Header -->
    <div class="flex flex-col gap-1 sm:flex-row sm:items-start sm:justify-between">
      <div>
        <h1 class="text-xl sm:text-2xl font-bold text-gray-900 dark:text-white">Predicción de presupuesto</h1>
        <p class="text-sm text-gray-500 dark:text-gray-400 mt-1">
          Proyección basada en el historial de ejecución usando Exponential Smoothing
        </p>
      </div>
      <UBadge v-if="resultado" color="gray" variant="outline" class="self-start sm:mt-1">
        Generado {{ horaGenerado }}
      </UBadge>
    </div>

    <!-- Selector de mes/año -->
    <UCard>
      <div class="grid grid-cols-2 gap-3 sm:flex sm:flex-wrap sm:items-end sm:gap-4">
        <UFormGroup label="Año objetivo">
          <USelect v-model="form.anio" :options="aniosOpciones" value-attribute="value" option-attribute="label" class="w-full sm:w-32" />
        </UFormGroup>
        <UFormGroup label="Mes objetivo">
          <USelect v-model="form.mes" :options="mesesOpciones" value-attribute="value" option-attribute="label" class="w-full sm:w-40" />
        </UFormGroup>
        <UButton
          icon="i-heroicons-sparkles"
          :loading="cargando"
          :disabled="!clienteId"
          class="col-span-2 sm:col-span-1"
          @click="predecir"
        >
          Generar predicción
        </UButton>
        <UButton
          v-if="resultado"
          icon="i-heroicons-arrow-path-rounded-square"
          color="violet"
          variant="soft"
          :disabled="!clienteId"
          class="col-span-2 sm:col-span-1"
          @click="modalCierreAbierto = true"
        >
          Generar nuevo mes
        </UButton>
      </div>
      <p v-if="resultado" class="text-xs text-gray-400 mt-2">
        "Generar nuevo mes" cierra {{ MESES[mesCierre.mes - 1] }} {{ mesCierre.anio }} y propone
        el presupuesto de {{ MESES[Number(form.mes) - 1] }} {{ form.anio }} con estos valores.
      </p>
    </UCard>

    <!-- Modal cierre / generar nuevo mes -->
    <ModalCierreMes
      v-if="resultado"
      v-model="modalCierreAbierto"
      :cliente-id="clienteId"
      :anio="mesCierre.anio"
      :mes="mesCierre.mes"
      :moneda="resultado.moneda as Moneda"
    />

    <!-- Sin cliente -->
    <UAlert v-if="!clienteId && !cargando" color="amber" icon="i-heroicons-exclamation-triangle" description="Selecciona un cliente primero." />

    <!-- Error -->
    <UAlert v-else-if="errorMsg" color="red" :description="errorMsg" />

    <!-- Loading -->
    <div v-else-if="cargando" class="flex flex-col items-center justify-center py-16 gap-3" role="status" aria-label="Calculando predicción">
      <UIcon name="i-heroicons-arrow-path" class="w-8 h-8 animate-spin text-primary-500" aria-hidden="true" />
      <p class="text-sm text-gray-500">Calculando predicción con Exponential Smoothing…</p>
    </div>

    <!-- Resultados -->
    <template v-else-if="resultado">
      <!-- Resumen global -->
      <div class="grid grid-cols-2 md:grid-cols-4 gap-3">
        <UCard v-for="cat in categoriasResumen" :key="cat.nombre" class="text-center">
          <p class="text-xs text-gray-500 dark:text-gray-400 mb-1 uppercase tracking-wide">{{ cat.nombre_display }}</p>
          <p class="text-lg font-bold" :class="cat.color">{{ fmt(cat.total_prediccion) }}</p>
        </UCard>
      </div>

      <!-- Leyenda confianza -->
      <div class="flex flex-wrap gap-3 text-xs text-gray-500 dark:text-gray-400">
        <span class="flex items-center gap-1"><UBadge color="green" variant="subtle" size="xs">ALTA</UBadge> ≥ 8 meses de historial (Holt-Winters)</span>
        <span class="flex items-center gap-1"><UBadge color="amber" variant="subtle" size="xs">MEDIA</UBadge> 4-7 meses (promedio ponderado)</span>
        <span class="flex items-center gap-1"><UBadge color="red" variant="subtle" size="xs">BAJA</UBadge> &lt; 4 meses (estimación aproximada)</span>
      </div>

      <!-- Tabla por categoría -->
      <div v-for="cat in resultado.categorias" :key="cat.nombre">
        <UCard>
          <template #header>
            <button
              class="flex items-center justify-between w-full text-left"
              :aria-expanded="abiertos.has(cat.nombre)"
              :aria-controls="`pred-table-${cat.nombre}`"
              @click="toggleCat(cat.nombre)"
            >
              <div class="flex items-center gap-3">
                <h3 class="text-sm font-bold text-gray-800 dark:text-gray-200 uppercase tracking-wide">
                  {{ cat.nombre_display }}
                </h3>
                <span class="text-sm font-semibold text-primary-600 dark:text-primary-400">
                  {{ fmt(cat.total_prediccion) }}
                </span>
              </div>
              <UIcon
                :name="abiertos.has(cat.nombre) ? 'i-heroicons-chevron-up' : 'i-heroicons-chevron-down'"
                class="w-4 h-4 text-gray-400"
                aria-hidden="true"
              />
            </button>
          </template>

          <div v-if="abiertos.has(cat.nombre)" :id="`pred-table-${cat.nombre}`" class="overflow-x-auto">
            <table class="w-full text-xs">
              <thead>
                <tr class="border-b border-gray-200 dark:border-gray-700">
                  <th scope="col" class="text-left py-2 pr-4 font-medium text-gray-500 min-w-[180px]">Rubro</th>
                  <th scope="col" class="text-center py-2 px-3 font-medium text-gray-500">Historial reciente</th>
                  <th scope="col" class="text-right py-2 px-3 font-medium text-gray-500 min-w-[110px]">Predicción</th>
                  <th scope="col" class="text-right py-2 px-3 font-medium text-gray-500 min-w-[150px]">Rango estimado</th>
                  <th scope="col" class="text-center py-2 px-2 font-medium text-gray-500">Tendencia</th>
                  <th scope="col" class="text-center py-2 px-2 font-medium text-gray-500">Confianza</th>
                  <th scope="col" class="text-right py-2 pl-2 font-medium text-gray-500">Datos</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="rub in cat.rubros"
                  :key="rub.nombre"
                  class="border-b border-gray-100 dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800/50"
                >
                  <td class="py-2 pr-4 text-gray-700 dark:text-gray-300 font-medium">{{ rub.nombre }}</td>

                  <!-- Sparkline numérica: últimos valores -->
                  <td class="py-2 px-3 text-center">
                    <div v-if="rub.ultimos_valores.length" class="flex items-center justify-center gap-1">
                      <span
                        v-for="(v, i) in rub.ultimos_valores"
                        :key="i"
                        class="text-gray-400 dark:text-gray-500"
                        :class="{ 'font-medium text-gray-600 dark:text-gray-300': i === rub.ultimos_valores.length - 1 }"
                      >{{ fmtCorto(v) }}<span v-if="i < rub.ultimos_valores.length - 1" class="mx-0.5 text-gray-300" aria-hidden="true">→</span></span>
                    </div>
                    <span v-else class="text-gray-300 dark:text-gray-600">Sin datos</span>
                  </td>

                  <!-- Predicción -->
                  <td class="py-2 px-3 text-right font-semibold text-gray-900 dark:text-white">
                    {{ rub.n_datos ? fmt(rub.prediccion) : '—' }}
                  </td>

                  <!-- Rango -->
                  <td class="py-2 px-3 text-right text-gray-400 dark:text-gray-500">
                    <span v-if="rub.n_datos">
                      {{ fmtCorto(rub.intervalo_inferior) }} – {{ fmtCorto(rub.intervalo_superior) }}
                    </span>
                    <span v-else>—</span>
                  </td>

                  <!-- Tendencia -->
                  <td class="py-2 px-2 text-center">
                    <span v-if="rub.n_datos >= 2">
                      <UIcon
                        :name="iconTendencia(rub.tendencia)"
                        class="w-4 h-4"
                        :class="colorTendencia(rub.tendencia, cat.nombre)"
                        :aria-label="rub.tendencia === 'ALZA' ? 'Tendencia al alza' : rub.tendencia === 'BAJA' ? 'Tendencia a la baja' : 'Tendencia estable'"
                      />
                    </span>
                    <span v-else class="text-gray-300" aria-hidden="true">—</span>
                  </td>

                  <!-- Confianza -->
                  <td class="py-2 px-2 text-center">
                    <UBadge
                      v-if="rub.n_datos"
                      :color="colorConfianza(rub.confianza)"
                      variant="subtle"
                      size="xs"
                    >
                      {{ rub.confianza }}
                    </UBadge>
                    <span v-else class="text-gray-300">—</span>
                  </td>

                  <!-- Nº datos -->
                  <td class="py-2 pl-2 text-right text-gray-400 tabular-nums">
                    {{ rub.n_datos }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </UCard>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import type { CategoriaPrediccion, Moneda, PrediccionResponse, Tendencia } from '~/types/api'

const { get } = useApi()
const { resolver: resolverClienteId } = useClienteId()

const MESES = useMeses().MESES_COMPLETOS

const hoy = new Date()
// Sugerir el mes siguiente como objetivo por defecto
const mesSig = hoy.getMonth() + 2 > 12 ? 1 : hoy.getMonth() + 2
const anioSig = hoy.getMonth() + 2 > 12 ? hoy.getFullYear() + 1 : hoy.getFullYear()

const form = reactive({ anio: anioSig, mes: mesSig })

const mesesOpciones = MESES.map((l, i) => ({ value: i + 1, label: l }))
const aniosOpciones = [
  { value: hoy.getFullYear(), label: String(hoy.getFullYear()) },
  { value: hoy.getFullYear() + 1, label: String(hoy.getFullYear() + 1) },
]

const cargando = ref(false)
const errorMsg = ref<string | null>(null)
const resultado = ref<PrediccionResponse | null>(null)
const clienteId = ref<number>(0)
const abiertos = ref(new Set<string>())
const modalCierreAbierto = ref(false)

// El mes a cerrar es el anterior al objetivo: cerrar ese mes propone el
// presupuesto del mes objetivo (mes_destino = mes_cierre + 1).
const mesCierre = computed(() => {
  const m = Number(form.mes)
  const a = Number(form.anio)
  return m <= 1 ? { anio: a - 1, mes: 12 } : { anio: a, mes: m - 1 }
})

const horaGenerado = computed(() => {
  if (!resultado.value) return ''
  return new Date(resultado.value.generado_en).toLocaleTimeString('es-CR', { hour: '2-digit', minute: '2-digit' })
})

// Abrir todas las categorías por defecto al recibir resultados
watch(resultado, (r) => {
  if (r) r.categorias.forEach(c => abiertos.value.add(c.nombre))
})

function toggleCat(nombre: string) {
  if (abiertos.value.has(nombre)) abiertos.value.delete(nombre)
  else abiertos.value.add(nombre)
}

// Cards de resumen: solo ingresos, ahorros y gastos totales
const CATEGORIAS_INGRESO = new Set(['INGRESOS'])
const CATEGORIAS_AHORRO = new Set(['AHORROS_PROVISIONES'])

const categoriasResumen = computed(() => {
  if (!resultado.value) return []
  const cats = resultado.value.categorias
  const ingresos = cats.filter(c => CATEGORIAS_INGRESO.has(c.nombre)).reduce((s, c) => s + c.total_prediccion, 0)
  const ahorros = cats.filter(c => CATEGORIAS_AHORRO.has(c.nombre)).reduce((s, c) => s + c.total_prediccion, 0)
  const gastos = cats.filter(c => !CATEGORIAS_INGRESO.has(c.nombre) && !CATEGORIAS_AHORRO.has(c.nombre)).reduce((s, c) => s + c.total_prediccion, 0)
  const saldo = ingresos - ahorros - gastos
  return [
    { nombre: 'INGRESOS', nombre_display: 'Ingresos', total_prediccion: ingresos, color: 'text-green-600 dark:text-green-400' },
    { nombre: 'AHORROS_PROVISIONES', nombre_display: 'Ahorros', total_prediccion: ahorros, color: 'text-blue-600 dark:text-blue-400' },
    { nombre: 'GASTOS', nombre_display: 'Gastos', total_prediccion: gastos, color: 'text-red-600 dark:text-red-400' },
    { nombre: 'SALDO', nombre_display: 'Saldo estimado', total_prediccion: saldo, color: saldo >= 0 ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400' },
  ]
})

// Formateo
function fmt(v: number): string {
  const moneda = resultado.value?.moneda
  if (moneda === 'CRC') return `₡${Math.round(v).toLocaleString('es-CR')}`
  return `$${v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
}

function fmtCorto(v: number): string {
  if (v >= 1_000_000) return (v / 1_000_000).toFixed(1) + 'M'
  if (v >= 1_000) return (v / 1_000).toFixed(0) + 'k'
  return Math.round(v).toString()
}

function colorConfianza(c: string): 'green' | 'amber' | 'red' {
  if (c === 'ALTA') return 'green'
  if (c === 'MEDIA') return 'amber'
  return 'red'
}

function iconTendencia(t: Tendencia): string {
  if (t === 'ALZA') return 'i-heroicons-arrow-trending-up'
  if (t === 'BAJA') return 'i-heroicons-arrow-trending-down'
  return 'i-heroicons-minus'
}

function colorTendencia(t: Tendencia, catNombre: string): string {
  const esIngreso = CATEGORIAS_INGRESO.has(catNombre)
  if (t === 'ALZA') return esIngreso ? 'text-green-500' : 'text-red-500'
  if (t === 'BAJA') return esIngreso ? 'text-red-500' : 'text-green-500'
  return 'text-gray-400'
}

async function predecir() {
  if (!clienteId.value) return
  cargando.value = true
  errorMsg.value = null
  resultado.value = null
  try {
    resultado.value = await get<PrediccionResponse>(
      `/prediccion/${clienteId.value}?anio=${Number(form.anio)}&mes=${Number(form.mes)}`
    )
  } catch (e: unknown) {
    errorMsg.value = e instanceof Error ? e.message : 'Error al generar predicción'
  } finally {
    cargando.value = false
  }
}

onMounted(async () => {
  clienteId.value = await resolverClienteId()
  if (clienteId.value) await predecir()
})
</script>
