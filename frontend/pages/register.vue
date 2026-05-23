<template>
  <UCard class="w-full max-w-md">
    <template #header>
      <div class="text-center">
        <h1 class="text-2xl font-bold text-gray-900 dark:text-white">FinTrack</h1>
        <p class="text-sm text-gray-500 dark:text-gray-400 mt-1">Crear cuenta gratuita</p>
      </div>
    </template>

    <form class="space-y-4" @submit.prevent="onSubmit">
      <div>
        <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Nombre completo</label>
        <UInput
          v-model="form.nombre"
          placeholder="Tu nombre"
          icon="i-heroicons-user"
          size="lg"
          class="w-full"
          autocomplete="name"
        />
      </div>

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
        />
      </div>

      <div>
        <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Contraseña</label>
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
        <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Moneda preferida</label>
        <USelect
          v-model="form.moneda_preferida"
          :options="[
            { label: 'Colones (₡)', value: 'CRC' },
            { label: 'Dólares ($)', value: 'USD' },
          ]"
          size="lg"
          class="w-full"
        />
      </div>

      <div role="alert">
        <UAlert v-if="error" color="red" icon="i-heroicons-exclamation-circle" :description="error" />
      </div>

      <UButton type="submit" :loading="loading" block size="lg">
        Crear cuenta
      </UButton>
    </form>

    <template #footer>
      <p class="text-center text-sm text-gray-500 dark:text-gray-400">
        ¿Ya tenés cuenta?
        <NuxtLink to="/login" class="text-primary-500 hover:text-primary-700 font-medium ml-1">
          Ingresar
        </NuxtLink>
      </p>
    </template>
  </UCard>
</template>

<script setup lang="ts">
import type { Moneda } from '~/types/api'

definePageMeta({ layout: 'auth' })

const auth = useAuthStore()
const router = useRouter()
const config = useRuntimeConfig()

const form = reactive({
  nombre: '',
  email: '',
  password: '',
  moneda_preferida: 'CRC' as Moneda,
})
const loading = ref(false)
const error = ref<string | null>(null)

async function onSubmit() {
  error.value = null
  if (!form.nombre.trim()) { error.value = 'El nombre es requerido'; return }
  if (!form.email) { error.value = 'El correo es requerido'; return }
  if (form.password.length < 6) { error.value = 'La contraseña debe tener al menos 6 caracteres'; return }

  loading.value = true
  try {
    const res = await fetch(`${config.public.apiBase}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(form),
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      throw new Error(err.detail || 'Error al crear la cuenta')
    }
    const data = await res.json()
    // Loguear automáticamente al nuevo usuario
    const token = useCookie<string | null>('ft_token', { maxAge: 60 * 60 * 24, sameSite: 'lax' })
    token.value = data.access_token
    auth.usuario = data.usuario
    await router.push('/dashboard')
  } catch (e: unknown) {
    error.value = e instanceof Error ? e.message : 'Error al crear la cuenta'
  } finally {
    loading.value = false
  }
}
</script>
