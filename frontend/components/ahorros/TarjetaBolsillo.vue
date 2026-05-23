<template>
  <NuxtLink :to="`/ahorros/${bolsillo.id}`" class="block">
    <UCard class="hover:shadow-md transition-shadow cursor-pointer h-full">
      <div class="flex items-start justify-between">
        <div class="flex-1 min-w-0">
          <p class="text-xs text-gray-500 dark:text-gray-400 truncate">{{ bolsillo.nombre }}</p>
          <p class="text-base font-bold text-gray-900 dark:text-white mt-0.5">
            {{ formatMoneda(bolsillo.saldo_actual, bolsillo.moneda) }}
          </p>
        </div>
        <div class="p-1.5 rounded-lg ml-2 shrink-0" :class="iconBg">
          <UIcon :name="iconName" class="w-4 h-4" :class="iconColor" />
        </div>
      </div>

      <!-- Barra de progreso hacia meta -->
      <template v-if="metaObjetivo && metaObjetivo > 0">
        <div class="mt-2 space-y-1">
          <div class="flex justify-between items-center text-xs text-gray-400 dark:text-gray-500">
            <span class="truncate mr-1">{{ metaNombre ?? 'Meta' }}</span>
            <span class="font-semibold shrink-0" :class="pctMeta >= 100 ? 'text-green-500' : 'text-primary-500'">
              {{ pctMeta }}%
            </span>
          </div>
          <div class="h-1.5 bg-gray-100 dark:bg-gray-800 rounded-full overflow-hidden">
            <div
              class="h-full rounded-full transition-all duration-500"
              :class="pctMeta >= 100 ? 'bg-green-500' : 'bg-primary-500'"
              :style="{ width: `${Math.min(100, pctMeta)}%` }"
            />
          </div>
          <p class="text-xs text-gray-400 dark:text-gray-500">
            de {{ formatMoneda(metaObjetivo, bolsillo.moneda) }}
          </p>
        </div>
      </template>

      <div v-else-if="!compact" class="mt-2 text-xs text-gray-400 dark:text-gray-500">
        {{ bolsillo.moneda }}
      </div>
    </UCard>
  </NuxtLink>
</template>

<script setup lang="ts">
import type { Bolsillo } from '~/types/api'

const props = defineProps<{
  bolsillo: Bolsillo
  compact?: boolean
  metaObjetivo?: number
  metaNombre?: string
}>()

const { formatMoneda } = useCurrency()

const pctMeta = computed(() => {
  if (!props.metaObjetivo || props.metaObjetivo <= 0) return 0
  return Math.min(100, Math.round((props.bolsillo.saldo_actual / props.metaObjetivo) * 100))
})

// Ícono y color según si tiene meta y qué tan cerca está
const iconBg = computed(() => {
  if (!props.metaObjetivo) return 'bg-blue-50 dark:bg-blue-900/20'
  if (pctMeta.value >= 100) return 'bg-green-50 dark:bg-green-900/20'
  if (pctMeta.value >= 75) return 'bg-primary-50 dark:bg-primary-900/20'
  return 'bg-blue-50 dark:bg-blue-900/20'
})

const iconName = computed(() => {
  if (props.metaObjetivo && pctMeta.value >= 100) return 'i-heroicons-check-badge'
  if (props.metaObjetivo) return 'i-heroicons-flag'
  return 'i-heroicons-banknotes'
})

const iconColor = computed(() => {
  if (!props.metaObjetivo) return 'text-blue-600 dark:text-blue-400'
  if (pctMeta.value >= 100) return 'text-green-600 dark:text-green-400'
  return 'text-primary-600 dark:text-primary-400'
})
</script>
