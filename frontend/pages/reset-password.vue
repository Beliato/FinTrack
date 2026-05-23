<template>
  <UCard class="w-full max-w-md">
    <template #header>
      <div class="text-center">
        <h1 class="text-2xl font-bold text-gray-900 dark:text-white">FinTrack</h1>
        <p class="text-sm text-gray-500 dark:text-gray-400 mt-1">Nueva contraseña</p>
      </div>
    </template>

    <!-- Sin token -->
    <div v-if="!token" class="text-center py-4 space-y-3">
      <UIcon name="i-heroicons-exclamation-triangle" class="w-10 h-10 text-red-500 mx-auto" />
      <p class="text-sm text-gray-600 dark:text-gray-400">Enlace inválido. Solicitá uno nuevo.</p>
      <NuxtLink to="/forgot-password">
        <UButton variant="outline" block>Solicitar nuevo enlace</UButton>
      </NuxtLink>
    </div>

    <!-- Éxito -->
    <div v-else-if="exitoso" class="text-center space-y-4 py-2">
      <div class="flex justify-center">
        <div class="p-3 bg-green-50 dark:bg-green-900/20 rounded-full">
          <UIcon name="i-heroicons-check-circle" class="w-8 h-8 text-green-600 dark:text-green-400" />
        </div>
      </div>
      <div>
        <p class="text-sm font-medium text-gray-900 dark:text-white">¡Contraseña actualizada!</p>
        <p class="text-sm text-gray-500 dark:text-gray-400 mt-1">Ya podés ingresar con tu nueva contraseña.</p>
      </div>
      <NuxtLink to="/login">
        <UButton block>Ir al inicio de sesión</UButton>
      </NuxtLink>
    </div>

    <!-- Formulario -->
    <div v-else class="space-y-4">
      <div>
        <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Nueva contraseña</label>
        <UInput
          v-model="form.password"
          type="password"
          placeholder="Mínimo 6 caracteres"
          icon="i-heroicons-lock-closed"
          size="lg"
          class="w-full"
          autocomplete="new-password"
        />
      </div>
      <div>
        <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Confirmar contraseña</label>
        <UInput
          v-model="form.confirmar"
          type="password"
          placeholder="Repetí la contraseña"
          icon="i-heroicons-lock-closed"
          size="lg"
          class="w-full"
          autocomplete="new-password"
          @keydown.enter="guardar"
        />
      </div>

      <div role="alert">
        <UAlert v-if="error" color="red" icon="i-heroicons-exclamation-circle" :description="error" />
      </div>

      <UButton :loading="loading" block size="lg" @click="guardar">
        Guardar contraseña
      </UButton>
    </div>

    <template #footer>
      <p class="text-center text-sm text-gray-500 dark:text-gray-400">
        <NuxtLink to="/login" class="text-primary-500 hover:text-primary-700 flex items-center justify-center gap-1">
          <UIcon name="i-heroicons-arrow-left" class="w-3.5 h-3.5" />
          Volver al inicio de sesión
        </NuxtLink>
      </p>
    </template>
  </UCard>
</template>

<script setup lang="ts">
definePageMeta({ layout: 'auth' })

const route = useRoute()
const { post } = useApi()

const token = computed(() => route.query.token as string | undefined)
const form = reactive({ password: '', confirmar: '' })
const loading = ref(false)
const error = ref<string | null>(null)
const exitoso = ref(false)

async function guardar() {
  error.value = null
  if (form.password.length < 6) {
    error.value = 'La contraseña debe tener al menos 6 caracteres'
    return
  }
  if (form.password !== form.confirmar) {
    error.value = 'Las contraseñas no coinciden'
    return
  }
  loading.value = true
  try {
    await post('/auth/reset-password', { token: token.value, nueva_password: form.password })
    exitoso.value = true
  } catch (e: unknown) {
    error.value = e instanceof Error ? e.message : 'Token inválido o expirado. Solicitá un nuevo enlace.'
  } finally {
    loading.value = false
  }
}
</script>
