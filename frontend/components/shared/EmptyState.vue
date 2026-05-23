<template>
  <div class="flex flex-col items-center justify-center py-16 text-center px-4">
    <div class="p-4 bg-gray-100 dark:bg-gray-800 rounded-full mb-4">
      <UIcon :name="icon" class="w-8 h-8 text-gray-400 dark:text-gray-500" aria-hidden="true" />
    </div>
    <h3 class="text-base font-semibold text-gray-900 dark:text-white mb-1">{{ title }}</h3>
    <p class="text-sm text-gray-500 dark:text-gray-400 max-w-sm mb-6">{{ description }}</p>
    <UButton v-if="action" :icon="actionIcon" @click="$emit('action')">{{ action }}</UButton>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  icon: string
  title: string
  description: string
  action?: string
  actionIcon?: string
}>()

defineEmits<{ action: [] }>()
</script>
