<template>
  <NuxtLink :to="`/ahorros/${bolsillo.id}`" class="block">
    <UCard class="hover:shadow-md transition-shadow cursor-pointer">
      <div class="flex items-start justify-between">
        <div class="flex-1 min-w-0">
          <p class="text-xs text-gray-500 dark:text-gray-400 truncate">{{ bolsillo.nombre }}</p>
          <p class="text-base font-bold text-gray-900 dark:text-white mt-0.5">
            {{ formatMoneda(bolsillo.saldo_actual, bolsillo.moneda) }}
          </p>
        </div>
        <div class="p-1.5 bg-blue-50 dark:bg-blue-900/20 rounded-lg ml-2">
          <UIcon name="i-heroicons-banknotes" class="w-4 h-4 text-blue-600 dark:text-blue-400" />
        </div>
      </div>
      <div v-if="!compact" class="mt-2 text-xs text-gray-400 dark:text-gray-500">
        {{ bolsillo.moneda }}
      </div>
    </UCard>
  </NuxtLink>
</template>

<script setup lang="ts">
import type { Bolsillo } from '~/types/api'

const props = defineProps<{ bolsillo: Bolsillo; compact?: boolean }>()
const { formatMoneda } = useCurrency()
</script>
