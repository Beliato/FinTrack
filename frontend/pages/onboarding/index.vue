<template>
  <div class="p-4 sm:p-6 max-w-3xl mx-auto space-y-6">
    <div>
      <h1 class="text-xl sm:text-2xl font-bold text-gray-900 dark:text-white">Tu primer presupuesto</h1>
      <p class="text-sm text-gray-500 dark:text-gray-400 mt-1">
        Tres pasos y listo: ingresos, gastos fijos y creamos tu presupuesto de {{ MESES_COMPLETOS[mesInicio - 1] }} a diciembre.
      </p>
    </div>

    <!-- Indicador de pasos -->
    <ol class="flex items-center gap-2" aria-label="Progreso del onboarding">
      <li
        v-for="(label, i) in PASOS"
        :key="label"
        class="flex-1 flex items-center gap-2 text-xs font-medium"
        :class="i <= paso ? 'text-primary-600 dark:text-primary-400' : 'text-gray-400'"
        :aria-current="i === paso ? 'step' : undefined"
      >
        <span
          class="w-6 h-6 rounded-full flex items-center justify-center shrink-0 border-2"
          :class="i < paso
            ? 'bg-primary-500 border-primary-500 text-white'
            : i === paso ? 'border-primary-500' : 'border-gray-300 dark:border-gray-600'"
        >
          <UIcon v-if="i < paso" name="i-heroicons-check" class="w-4 h-4" aria-hidden="true" />
          <template v-else>{{ i + 1 }}</template>
        </span>
        <span class="hidden sm:inline">{{ label }}</span>
      </li>
    </ol>

    <UCard>
      <!-- ── Paso 1: ingresos ─────────────────────────────────────────────── -->
      <div v-if="paso === 0" class="space-y-4">
        <div>
          <h2 class="font-semibold text-gray-900 dark:text-white">¿Cuánto recibes al mes?</h2>
          <p class="text-xs text-gray-500 dark:text-gray-400 mt-0.5">
            Salario, ingresos de tu negocio, pensiones... lo que entra cada mes.
          </p>
        </div>
        <div v-for="(ing, i) in ingresos" :key="`ing-${i}`" class="flex items-center gap-2">
          <UInput v-model="ing.nombre" placeholder="Nombre del ingreso" class="flex-1" />
          <UInput v-model.number="ing.monto" type="number" placeholder="0" class="w-36">
            <template #leading><span class="text-gray-400 text-sm">{{ simbolo }}</span></template>
          </UInput>
          <UButton
            icon="i-heroicons-trash"
            color="gray"
            variant="ghost"
            size="xs"
            :disabled="ingresos.length === 1"
            :aria-label="`Eliminar ${ing.nombre || 'ingreso'}`"
            @click="ingresos.splice(i, 1)"
          />
        </div>
        <UButton size="xs" variant="soft" icon="i-heroicons-plus" @click="ingresos.push({ nombre: '', monto: 0 })">
          Agregar otro ingreso
        </UButton>
      </div>

      <!-- ── Paso 2: gastos fijos ─────────────────────────────────────────── -->
      <div v-else-if="paso === 1" class="space-y-4">
        <div>
          <h2 class="font-semibold text-gray-900 dark:text-white">¿Cuáles son tus gastos fijos?</h2>
          <p class="text-xs text-gray-500 dark:text-gray-400 mt-0.5">
            Deja en 0 los que no apliquen; podrás afinar el resto del presupuesto después.
          </p>
        </div>
        <div v-for="(g, i) in gastos" :key="`g-${i}`" class="flex items-center gap-2">
          <USelect
            v-model="g.categoria"
            :options="opcionesCategorias"
            value-attribute="value"
            option-attribute="label"
            class="w-40 shrink-0"
            :aria-label="`Categoría de ${g.nombre || 'gasto'}`"
          />
          <UInput v-model="g.nombre" placeholder="Nombre del gasto" class="flex-1" />
          <UInput v-model.number="g.monto" type="number" placeholder="0" class="w-36">
            <template #leading><span class="text-gray-400 text-sm">{{ simbolo }}</span></template>
          </UInput>
          <UButton
            icon="i-heroicons-trash"
            color="gray"
            variant="ghost"
            size="xs"
            :aria-label="`Eliminar ${g.nombre || 'gasto'}`"
            @click="gastos.splice(i, 1)"
          />
        </div>
        <UButton size="xs" variant="soft" icon="i-heroicons-plus" @click="gastos.push({ categoria: 'OTROS', nombre: '', monto: 0 })">
          Agregar otro gasto
        </UButton>
      </div>

      <!-- ── Paso 3: confirmación ─────────────────────────────────────────── -->
      <div v-else class="space-y-5">
        <div>
          <h2 class="font-semibold text-gray-900 dark:text-white">Revisa y crea tu presupuesto</h2>
          <p class="text-xs text-gray-500 dark:text-gray-400 mt-0.5">
            Se crea el presupuesto {{ anio }} con la plantilla completa y estos montos de {{ MESES_COMPLETOS[mesInicio - 1] }} a diciembre.
          </p>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 text-center">
          <div class="rounded-lg p-3 bg-green-50 dark:bg-green-900/20">
            <p class="text-xs text-gray-500 dark:text-gray-400">Ingresos / mes</p>
            <p class="text-lg font-bold text-green-600 dark:text-green-400">{{ fmt(totalIngresos) }}</p>
          </div>
          <div class="rounded-lg p-3 bg-red-50 dark:bg-red-900/20">
            <p class="text-xs text-gray-500 dark:text-gray-400">Gastos fijos / mes</p>
            <p class="text-lg font-bold text-red-600 dark:text-red-400">{{ fmt(totalGastos) }}</p>
          </div>
          <div class="rounded-lg p-3" :class="saldo >= 0 ? 'bg-blue-50 dark:bg-blue-900/20' : 'bg-amber-50 dark:bg-amber-900/20'">
            <p class="text-xs text-gray-500 dark:text-gray-400">Disponible</p>
            <p class="text-lg font-bold" :class="saldo >= 0 ? 'text-blue-600 dark:text-blue-400' : 'text-amber-600 dark:text-amber-400'">
              {{ fmt(saldo) }}
            </p>
          </div>
        </div>

        <UAlert
          v-if="saldo < 0"
          color="amber"
          icon="i-heroicons-exclamation-triangle"
          description="Tus gastos fijos superan tus ingresos. Puedes crear el presupuesto igual y ajustarlo después."
        />

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <UFormGroup label="Moneda">
            <USelect
              v-model="moneda"
              :options="[{ label: 'Colones (₡)', value: 'CRC' }, { label: 'Dólares ($)', value: 'USD' }]"
              value-attribute="value"
              option-attribute="label"
            />
          </UFormGroup>
          <UFormGroup label="Comenzar en">
            <USelect
              v-model.number="mesInicio"
              :options="opcionesMeses"
              value-attribute="value"
              option-attribute="label"
            />
          </UFormGroup>
        </div>
      </div>

      <template #footer>
        <div class="flex items-center justify-between">
          <UButton v-if="paso > 0" color="gray" variant="ghost" icon="i-heroicons-arrow-left" @click="paso--">
            Atrás
          </UButton>
          <span v-else />
          <UButton
            v-if="paso < 2"
            icon="i-heroicons-arrow-right"
            trailing
            :disabled="paso === 0 && totalIngresos <= 0"
            @click="paso++"
          >
            Continuar
          </UButton>
          <UButton
            v-else
            color="primary"
            icon="i-heroicons-check"
            :loading="creando"
            @click="crear"
          >
            Crear mi presupuesto
          </UButton>
        </div>
      </template>
    </UCard>
  </div>
</template>

<script setup lang="ts">
import type { Moneda, NombreCategoria, Presupuesto } from '~/types/api'
import { CATEGORIA_LABELS, MESES_COMPLETOS } from '~/composables/usePresupuestoConstants'

const { post } = useApi()
const { formatMoneda } = useCurrency()
const { resolver: resolverClienteId } = useClienteId()
const toast = useToast()

const PASOS = ['Ingresos', 'Gastos fijos', 'Confirmar'] as const

const paso = ref(0)
const creando = ref(false)
const clienteId = ref(0)
const anio = new Date().getFullYear()
const mesInicio = ref(new Date().getMonth() + 1)
const moneda = ref<Moneda>('CRC')

interface FilaIngreso { nombre: string; monto: number }
interface FilaGasto { categoria: NombreCategoria; nombre: string; monto: number }

const ingresos = ref<FilaIngreso[]>([
  { nombre: 'Salario principal', monto: 0 },
  { nombre: 'Otros ingresos', monto: 0 },
])

const gastos = ref<FilaGasto[]>([
  { categoria: 'VIVIENDA', nombre: 'Alquiler / hipoteca', monto: 0 },
  { categoria: 'SERVICIOS', nombre: 'Electricidad', monto: 0 },
  { categoria: 'SERVICIOS', nombre: 'Agua', monto: 0 },
  { categoria: 'SERVICIOS', nombre: 'Internet', monto: 0 },
  { categoria: 'SERVICIOS', nombre: 'Teléfono / celular', monto: 0 },
  { categoria: 'ALIMENTACION', nombre: 'Supermercado', monto: 0 },
  { categoria: 'MOVILIDAD', nombre: 'Combustible', monto: 0 },
  { categoria: 'CREDITOS', nombre: 'Tarjeta de crédito', monto: 0 },
])

const opcionesCategorias = (Object.keys(CATEGORIA_LABELS) as NombreCategoria[])
  .filter(c => c !== 'INGRESOS')
  .map(c => ({ value: c, label: CATEGORIA_LABELS[c] }))

const opcionesMeses = MESES_COMPLETOS.map((m, i) => ({ value: i + 1, label: `${m} ${anio}` }))

const simbolo = computed(() => (moneda.value === 'CRC' ? '₡' : '$'))
const totalIngresos = computed(() => ingresos.value.reduce((s, r) => s + (Number(r.monto) || 0), 0))
const totalGastos = computed(() => gastos.value.reduce((s, r) => s + (Number(r.monto) || 0), 0))
const saldo = computed(() => totalIngresos.value - totalGastos.value)

function fmt(v: number): string {
  return formatMoneda(v, moneda.value)
}

async function crear() {
  creando.value = true
  try {
    await post<Presupuesto>(`/presupuesto/${clienteId.value}/${anio}/onboarding`, {
      moneda: moneda.value,
      mes_inicio: mesInicio.value,
      ingresos: ingresos.value
        .filter(r => r.nombre.trim() && Number(r.monto) > 0)
        .map(r => ({ categoria: 'INGRESOS', nombre: r.nombre.trim(), monto: Number(r.monto) })),
      gastos_fijos: gastos.value
        .filter(r => r.nombre.trim() && Number(r.monto) > 0)
        .map(r => ({ categoria: r.categoria, nombre: r.nombre.trim(), monto: Number(r.monto) })),
    })
    toast.add({
      title: 'Presupuesto creado',
      description: `Tu presupuesto ${anio} está listo. Puedes ajustar cualquier rubro cuando quieras.`,
      color: 'green',
      icon: 'i-heroicons-check-circle',
    })
    navigateTo(`/presupuesto/${anio}`)
  } catch (e: unknown) {
    toast.add({
      title: 'Error al crear el presupuesto',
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
  if (!clienteId.value) navigateTo('/dashboard')
})
</script>
