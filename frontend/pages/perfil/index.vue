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
          <div>
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Movimientos en otra moneda</label>
            <USelect
              v-model="formDatos.modo_multimoneda"
              :options="[
                { label: 'Convertir al guardar', value: 'CONVERTIR' },
                { label: 'Guardar en moneda original', value: 'ORIGINAL' },
              ]"
              class="w-full"
            />
            <p class="text-xs text-gray-400 dark:text-gray-500 mt-1">
              Define qué pasa cuando registrás un gasto/ingreso en una moneda distinta a la del presupuesto.
              <strong>Convertir</strong>: se guarda ya convertido a la moneda del presupuesto.
              <strong>Original</strong>: se guarda en su moneda y se convierte solo al sumar.
              Cambiar esta opción no afecta los movimientos ya registrados.
            </p>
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

      <!-- Recurrencias personalizadas -->
      <UCard>
        <template #header>
          <h2 class="text-sm font-semibold text-gray-900 dark:text-white flex items-center gap-2">
            <UIcon name="i-heroicons-arrow-path" class="w-4 h-4 text-purple-500" />
            Recurrencias personalizadas
          </h2>
        </template>

        <!-- Lista de recurrencias -->
        <div class="space-y-2 mb-4">
          <p v-if="recurrencias.length === 0" class="text-sm text-gray-500 dark:text-gray-400 text-center py-3">
            No tenés recurrencias personalizadas aún.
          </p>
          <div
            v-for="rec in recurrencias"
            :key="rec.id"
            class="flex items-center justify-between px-3 py-2 rounded-lg bg-gray-50 dark:bg-gray-800"
          >
            <div class="flex items-center gap-2 min-w-0">
              <span class="text-purple-500 text-xs shrink-0">✦</span>
              <span class="text-sm text-gray-800 dark:text-gray-200 truncate">{{ rec.nombre }}</span>
              <span v-if="rec.dias" class="text-xs text-gray-400 dark:text-gray-500 shrink-0">
                · cada {{ rec.dias }} día{{ rec.dias === 1 ? '' : 's' }}
              </span>
            </div>
            <UButton
              icon="i-heroicons-trash"
              color="red"
              variant="ghost"
              size="2xs"
              aria-label="Eliminar recurrencia"
              :loading="eliminandoId === rec.id"
              @click="eliminarRecurrencia(rec.id)"
            />
          </div>
        </div>

        <!-- Agregar nueva -->
        <div class="space-y-2">
          <div class="flex gap-2">
            <UInput
              v-model="nuevaRecurrencia"
              placeholder="Ej: Cada 45 días, Cada primer viernes"
              class="flex-1"
              maxlength="100"
              @keyup.enter="agregarRecurrencia"
            />
            <UInput
              v-model.number="nuevaRecurrenciaDias"
              type="number"
              placeholder="Días"
              class="w-20"
              :min="1"
              :max="365"
            />
            <UButton
              icon="i-heroicons-plus"
              :loading="agregando"
              :disabled="!nuevaRecurrencia.trim()"
              @click="agregarRecurrencia"
            >
              Agregar
            </UButton>
          </div>
          <p class="text-xs text-gray-400 dark:text-gray-500">
            El nombre describe el patrón de frecuencia (ej: "Cada 45 días"). El número de días es opcional y sirve de referencia al momento de aplicar recurrentes.
          </p>
        </div>
      </UCard>
    </template>
  </div>
</template>

<script setup lang="ts">
import type { RecurrenciaCustom, Usuario } from '~/types/api'

const { get, patch, post, del } = useApi()
const authStore = useAuthStore()
const toast = useToast()

const cargando = ref(true)
const guardandoDatos = ref(false)
const guardandoPassword = ref(false)

const formDatos = reactive({
  nombre: '',
  email: '',
  moneda_preferida: 'CRC' as 'CRC' | 'USD',
  modo_multimoneda: 'CONVERTIR' as 'CONVERTIR' | 'ORIGINAL',
})
const formPassword = reactive({ actual: '', nueva: '', confirmar: '' })

// Recurrencias personalizadas
const recurrencias = ref<RecurrenciaCustom[]>([])
const nuevaRecurrencia = ref('')
const nuevaRecurrenciaDias = ref<number | ''>('')
const agregando = ref(false)
const eliminandoId = ref<number | null>(null)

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
    const [user, recs] = await Promise.all([
      get<Usuario>('/auth/me'),
      get<RecurrenciaCustom[]>('/auth/me/recurrencias'),
    ])
    formDatos.nombre = user.nombre
    formDatos.email = user.email
    formDatos.moneda_preferida = user.moneda_preferida as 'CRC' | 'USD'
    formDatos.modo_multimoneda = (user.modo_multimoneda ?? 'CONVERTIR') as 'CONVERTIR' | 'ORIGINAL'
    recurrencias.value = recs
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
      modo_multimoneda: formDatos.modo_multimoneda,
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

async function agregarRecurrencia() {
  const nombre = nuevaRecurrencia.value.trim()
  if (!nombre) return
  const dias = nuevaRecurrenciaDias.value !== '' && Number(nuevaRecurrenciaDias.value) > 0
    ? Number(nuevaRecurrenciaDias.value)
    : null
  agregando.value = true
  try {
    const nueva = await post<RecurrenciaCustom>('/auth/me/recurrencias', { nombre, dias })
    recurrencias.value.push(nueva)
    nuevaRecurrencia.value = ''
    nuevaRecurrenciaDias.value = ''
    toast.add({ title: 'Recurrencia agregada', color: 'green', icon: 'i-heroicons-check-circle' })
  } catch (e: any) {
    toast.add({ title: 'Error', description: e?.message ?? '', color: 'red', icon: 'i-heroicons-exclamation-triangle' })
  } finally {
    agregando.value = false
  }
}

async function eliminarRecurrencia(id: number) {
  eliminandoId.value = id
  try {
    await del(`/auth/me/recurrencias/${id}`)
    recurrencias.value = recurrencias.value.filter(r => r.id !== id)
    toast.add({ title: 'Recurrencia eliminada', color: 'green', icon: 'i-heroicons-check-circle' })
  } catch (e: any) {
    toast.add({ title: 'Error', description: e?.message ?? '', color: 'red', icon: 'i-heroicons-exclamation-triangle' })
  } finally {
    eliminandoId.value = null
  }
}

onMounted(cargar)
</script>
