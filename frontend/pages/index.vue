<script setup lang="ts">
const auth = useAuthStore()
definePageMeta({ layout: false })

onMounted(async () => {
  if (!auth.token) {
    await navigateTo('/login')
  } else {
    await auth.fetchMe()
    if (auth.isAsesor) {
      await navigateTo('/admin/clientes')
    } else {
      await navigateTo('/dashboard')
    }
  }
})
</script>

<template>
  <div class="min-h-screen flex items-center justify-center">
    <UIcon name="i-heroicons-arrow-path" class="w-8 h-8 animate-spin text-primary-500" />
  </div>
</template>
