<template>
  <div class="p-4 sm:p-6 max-w-lg mx-auto space-y-5">
    <h1 class="text-xl sm:text-2xl font-bold text-gray-900 dark:text-white">Mi Perfil</h1>

    <div v-if="cargando" class="flex justify-center py-12">
      <UIcon name="i-heroicons-arrow-path" class="w-8 h-8 animate-spin text-primary-500" />
    </div>

    <template v-else>
      <!-- Datos personales -->
      <UCard>
        <template #header>
          <h2 class="text-sm font-semibold text-gray-900 dark:text-white flex items-center gap-2">
            <UIcon name="i-heroicons-user-circle" class="w-4 h-4 text-primary-500" />
            Datos personales
          </h2>
        </template>
        <div class="space-y-3">
          <div>
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Nombre completo</label>
            <UInput v-model="formDatos.nombre" class="w-full" />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Email</label>
            <UInput v-model="formDatos.email" type="email" class="w-full" />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Moneda preferida</label>
            <USelect
              v-model="formDatos.moneda_preferida"
              :options="[{ label: 'Colones (₡)', value: 'CRC' }, { label: 'Dólares ($)', value: 'USD' }]"
              class="w-full"
            />
          </div>
        </div>
        <template #footer>
          <div class="flex justify-end">
            <UButton :loading="guardandoDatos" icon="i-heroicons-check" @click="guardarDatos">
              Guardar cambios
            </UButton>
          </div>
        </template>
      </UCard>

      <!-- Cambiar contraseña -->
      <UCard>
        <template #header>
          <h2 class="text-sm font-semibold text-gray-900 dark:text-white flex items-center gap-2">
            <UIcon name="i-heroicons-lock-closed" class="w-4 h-4 text-orange-500" />
            Cambiar contraseña
          </h2>
        </template>
        <div class="space-y-3">
          <div>
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Contraseña actual</label>
            <UInput v-model="formPassword.actual" type="password" placeholder="••••••••" class="w-full" />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Nueva contraseña</label>
            <UInput v-model="formPassword.nueva" type="password" placeholder="Mínimo 6 caracteres" class="w-full" />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Confirmar nueva contraseña</label>
            <UInput v-model="formPassword.confirmar" type="password" placeholder="Repetí la nueva contraseña" class="w-full" />
            <p v-if="noCoincide" class="text-xs text-red-500 mt-1">Las contraseñas no coinciden</p>
          </div>
        </div>
        <template #footer>
          <div class="flex justify-end">
            <UButton
              color="orange"
              variant="soft"
              :loading="guardandoPassword"
              :disabled="!passwordValida"
              icon="i-heroicons-key"
              @click="cambiarPassword"
            >
              Cambiar contraseña
            </UButton>
          </div>
        </template>
      </UCard>
    </template>
  </div>
</template>

<script setup lang="ts">
import type { Usuario } from '~/types/api'

const { get, patch } = useApi()
const authStore = useAuthStore()
const toast = useToast()

const cargando = ref(true)
const guardandoDatos = ref(false)
const guardandoPassword = ref(false)

const formDatos = reactive({ nombre: '', email: '', moneda_preferida: 'CRC' as 'CRC' | 'USD' })
const formPassword = reactive({ actual: '', nueva: '', confirmar: '' })

const noCoincide = computed(() =>
  formPassword.confirmar.length > 0 && formPassword.nueva !== formPassword.confirmar
)

const passwordValida = computed(() =>
  formPassword.actual.length > 0 &&
  formPassword.nueva.length >= 6 &&
  formPassword.nueva === formPassword.confirmar
)

async function cargar() {
  try {
    const user = await get<Usuario>('/auth/me')
    formDatos.nombre = user.nombre
    formDatos.email = user.email
    formDatos.moneda_preferida = user.moneda_preferida as 'CRC' | 'USD'
  } finally {
    cargando.value = false
  }
}

async function guardarDatos() {
  guardandoDatos.value = true
  try {
    const updated = await patch<Usuario>('/auth/me', {
      nombre: formDatos.nombre,
      email: formDatos.email,
      moneda_preferida: formDatos.moneda_preferida,
    })
    authStore.updateUser(updated)
    toast.add({ title: 'Perfil actualizado', color: 'green', icon: 'i-heroicons-check-circle' })
  } catch (e: any) {
    toast.add({ title: 'Error al guardar', description: e?.message ?? '', color: 'red', icon: 'i-heroicons-exclamation-triangle' })
  } finally {
    guardandoDatos.value = false
  }
}

async function cambiarPassword() {
  if (!passwordValida.value) return
  guardandoPassword.value = true
  try {
    await patch('/auth/me', {
      password_actual: formPassword.actual,
      nueva_password: formPassword.nueva,
    })
    formPassword.actual = ''
    formPassword.nueva = ''
    formPassword.confirmar = ''
    toast.add({ title: 'Contraseña actualizada', description: 'Tu nueva contraseña está activa.', color: 'green', icon: 'i-heroicons-check-circle' })
  } catch (e: any) {
    toast.add({ title: 'Error al cambiar contraseña', description: e?.message ?? 'Revisá la contraseña actual.', color: 'red', icon: 'i-heroicons-exclamation-triangle' })
  } finally {
    guardandoPassword.value = false
  }
}

onMounted(cargar)
</script>
