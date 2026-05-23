<template>
  <UCard class="w-full max-w-md">
    <template #header>
      <div class="text-center">
        <h1 class="text-2xl font-bold text-gray-900 dark:text-white">FinTrack</h1>
        <p class="text-sm text-gray-500 dark:text-gray-400 mt-1">Recuperar contraseña</p>
      </div>
    </template>

    <!-- Estado: enviado -->
    <div v-if="enviado" class="text-center space-y-4 py-2">
      <div class="flex justify-center">
        <div class="p-3 bg-green-50 dark:bg-green-900/20 rounded-full">
          <UIcon name="i-heroicons-envelope-open" class="w-8 h-8 text-green-600 dark:text-green-400" />
        </div>
      </div>
      <div>
        <p class="text-sm font-medium text-gray-900 dark:text-white">Revisá tu correo</p>
        <p class="text-sm text-gray-500 dark:text-gray-400 mt-1">
          Si <strong>{{ form.email }}</strong> está registrado, recibirás un enlace para restablecer tu contraseña.
          Expira en 1 hora.
        </p>
      </div>
      <UButton variant="ghost" block @click="enviado = false">Intentar con otro email</UButton>
    </div>

    <!-- Formulario -->
    <div v-else class="space-y-4">
      <p class="text-sm text-gray-600 dark:text-gray-400">
        Ingresá tu correo y te enviaremos un enlace para restablecer tu contraseña.
      </p>

      <div>
        <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Correo electrónico</label>
        <UInput
          v-model="form.email"
          type="email"
          placeholder="correo@ejemplo.com"
          icon="i-heroicons-envelope"
          size="lg"
          class="w-full"
          autocomplete="email"
          @keydown.enter="enviar"
        />
      </div>

      <div role="alert">
        <UAlert v-if="error" color="red" icon="i-heroicons-exclamation-circle" :description="error" />
      </div>

      <UButton :loading="loading" block size="lg" @click="enviar">
        Enviar enlace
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

const { post } = useApi()

const form = reactive({ email: '' })
const loading = ref(false)
const error = ref<string | null>(null)
const enviado = ref(false)

async function enviar() {
  if (!form.email) return
  error.value = null
  loading.value = true
  try {
    await post('/auth/forgot-password', { email: form.email })
    enviado.value = true
  } catch (e: unknown) {
    // Por seguridad mostramos un mensaje genérico
    error.value = 'No se pudo procesar la solicitud. Intentá más tarde.'
  } finally {
    loading.value = false
  }
}
</script>
