<template>
  <UCard class="w-full max-w-md">
    <template #header>
      <div class="text-center">
        <h1 class="text-2xl font-bold text-gray-900 dark:text-white">FinTrack</h1>
        <p class="text-sm text-gray-500 dark:text-gray-400 mt-1">Gestión Financiera Personal</p>
      </div>
    </template>

    <UForm :schema="schema" :state="form" @submit="onSubmit" class="space-y-4">
      <div>
        <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Correo electrónico</label>
        <UInput v-model="form.email" type="email" placeholder="correo@ejemplo.com" icon="i-heroicons-envelope" size="lg" class="w-full" autocomplete="email" />
      </div>

      <div>
        <div class="flex items-center justify-between mb-1">
          <label class="block text-sm font-medium text-gray-700 dark:text-gray-300">Contraseña</label>
          <NuxtLink to="/forgot-password" class="text-xs text-primary-500 hover:text-primary-700">
            ¿Olvidaste tu contraseña?
          </NuxtLink>
        </div>
        <UInput v-model="form.password" type="password" placeholder="••••••••" icon="i-heroicons-lock-closed" size="lg" class="w-full" autocomplete="current-password" />
      </div>

      <div role="alert" aria-live="assertive" aria-atomic="true">
        <UAlert v-if="error" color="red" icon="i-heroicons-exclamation-circle" :description="error" />
      </div>

      <UButton type="submit" :loading="loading" block size="lg" class="mt-2">
        Ingresar
      </UButton>
    </UForm>

    <template #footer>
      <p class="text-center text-sm text-gray-500 dark:text-gray-400">
        ¿No tenés cuenta?
        <NuxtLink to="/register" class="text-primary-500 hover:text-primary-700 font-medium ml-1">
          Registrate gratis
        </NuxtLink>
      </p>
    </template>
  </UCard>
</template>

<script setup lang="ts">
import { z } from 'zod'

definePageMeta({ layout: 'auth' })

const auth = useAuthStore()
const router = useRouter()

const form = reactive({ email: '', password: '' })
const loading = ref(false)
const error = ref<string | null>(null)

const schema = z.object({
  email: z.string().email('Email inválido'),
  password: z.string().min(1, 'Contraseña requerida'),
})

async function onSubmit() {
  error.value = null
  loading.value = true
  try {
    const user = await auth.login(form.email, form.password)
    if (user.rol === 'ASESOR') {
      await router.push('/admin/clientes')
    } else {
      await router.push('/dashboard')
    }
  } catch (e: unknown) {
    error.value = e instanceof Error ? e.message : 'Error al ingresar'
  } finally {
    loading.value = false
  }
}
</script>
