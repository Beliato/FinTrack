<template>
  <div class="space-y-2" role="status" :aria-label="label" aria-busy="true">
    <div
      v-for="i in filas"
      :key="i"
      class="flex gap-3 items-center"
    >
      <div
        v-for="(w, j) in anchos"
        :key="j"
        class="h-4 rounded bg-gray-200 dark:bg-gray-700 animate-pulse"
        :style="{ width: w }"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
withDefaults(defineProps<{
  filas?: number
  anchos?: string[]
  label?: string
}>(), {
  filas: 5,
  anchos: () => ['40%', '20%', '20%', '20%'],
  label: 'Cargando...',
})
</script>
