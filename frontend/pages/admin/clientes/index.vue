<template>
  <div class="p-4 sm:p-6 space-y-4 sm:space-y-6">
    <div class="flex items-center justify-between">
      <h1 class="text-xl sm:text-2xl font-bold text-gray-900 dark:text-white">Mis Clientes</h1>
      <UButton icon="i-heroicons-plus" size="sm" @click="modalNuevo = true">Nuevo cliente</UButton>
    </div>

    <div v-if="loading" class="flex justify-center py-12" role="status" aria-label="Cargando clientes">
      <UIcon name="i-heroicons-arrow-path" class="w-8 h-8 animate-spin text-primary-500" aria-hidden="true" />
    </div>

    <UCard v-else-if="clientes.length" :ui="{ body: { padding: 'p-0 sm:p-0' } }">
      <div class="overflow-x-auto">
        <table class="w-full text-sm">
          <thead>
            <tr class="border-b border-gray-200 dark:border-gray-700 text-xs text-gray-500">
              <th scope="col" class="text-left font-medium px-4 py-3">Cliente</th>
              <th scope="col" class="text-left font-medium px-3 py-3">Estado de {{ mesLabel }}</th>
              <th scope="col" class="text-right font-medium px-3 py-3">% ejecución registrada</th>
              <th scope="col" class="text-left font-medium px-3 py-3">Última actividad</th>
              <th scope="col" class="text-right font-medium px-4 py-3"><span class="sr-only">Acciones</span></th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="c in clientes"
              :key="c.id"
              class="border-b border-gray-100 dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800/40 cursor-pointer"
              @click="seleccionar(c)"
            >
              <td class="px-4 py-3">
                <div class="flex items-center gap-3">
                  <UAvatar :alt="c.nombre" size="sm" class="shrink-0" />
                  <div class="min-w-0">
                    <p class="font-medium text-gray-900 dark:text-white truncate">{{ c.nombre }}</p>
                    <p class="text-xs text-gray-500 dark:text-gray-400 truncate">{{ c.email }}</p>
                  </div>
                </div>
              </td>
              <td class="px-3 py-3">
                <div class="flex items-center gap-1.5">
                  <UBadge :color="estadoColor(c.estado_mes)" variant="subtle" size="xs">
                    {{ estadoLabel(c.estado_mes) }}
                  </UBadge>
                  <UTooltip v-if="c.mes_cerrado" text="Mes cerrado">
                    <UIcon name="i-heroicons-lock-closed" class="w-3.5 h-3.5 text-gray-400" aria-hidden="true" />
                  </UTooltip>
                </div>
                <p v-if="c.saldo != null" class="text-xs text-gray-400 mt-0.5">
                  Saldo: {{ fmtSaldo(c) }}
                </p>
              </td>
              <td class="px-3 py-3 text-right">
                <template v-if="c.pct_ejecucion != null">
                  <span class="font-medium" :class="c.pct_ejecucion >= 80 ? 'text-green-600 dark:text-green-400' : c.pct_ejecucion >= 40 ? 'text-amber-600 dark:text-amber-400' : 'text-red-600 dark:text-red-400'">
                    {{ c.pct_ejecucion }}%
                  </span>
                </template>
                <span v-else class="text-xs text-gray-400">—</span>
              </td>
              <td class="px-3 py-3 text-xs text-gray-500 dark:text-gray-400">
                {{ c.ultima_actividad ? fechaRelativa(c.ultima_actividad) : 'Sin movimientos' }}
              </td>
              <td class="px-4 py-3 text-right whitespace-nowrap">
                <UButton
                  size="xs"
                  variant="ghost"
                  color="gray"
                  icon="i-heroicons-cog-6-tooth"
                  :aria-label="`Gestionar ${c.nombre}`"
                  @click.stop="abrirGestion(c)"
                />
                <UButton
                  size="xs"
                  variant="soft"
                  icon="i-heroicons-arrow-right"
                  :aria-label="`Seleccionar ${c.nombre}`"
                  @click.stop="seleccionar(c)"
                >
                  Entrar
                </UButton>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </UCard>

    <EmptyState
      v-if="!loading && !clientes.length"
      icon="i-heroicons-users"
      title="Sin clientes asignados"
      description="Creá tu primer cliente para comenzar a gestionar sus finanzas."
      action="Nuevo cliente"
      action-icon="i-heroicons-plus"
      @action="modalNuevo = true"
    />

    <!-- Modal nuevo cliente -->
    <UModal v-model="modalNuevo">
      <UCard>
        <template #header><h3 class="font-semibold">Nuevo cliente</h3></template>
        <div class="space-y-3">
          <div>
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Nombre completo</label>
            <UInput v-model="form.nombre" class="w-full" />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Email (login)</label>
            <UInput v-model="form.email" type="email" class="w-full" />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Contraseña temporal</label>
            <UInput v-model="form.password" type="password" class="w-full" />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">País</label>
            <UInput v-model="form.pais" class="w-full" />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Celular</label>
            <UInput v-model="form.celular" class="w-full" />
          </div>
        </div>
        <template #footer>
          <div class="flex justify-end gap-2">
            <UButton variant="ghost" @click="modalNuevo = false">Cancelar</UButton>
            <UButton :loading="guardando" @click="crear">Crear</UButton>
          </div>
        </template>
      </UCard>
    </UModal>

    <!-- Modal gestión de cliente -->
    <UModal v-model="modalGestion" :ui="{ width: 'sm:max-w-lg' }">
      <UCard v-if="clienteActivo">
        <template #header>
          <div class="flex items-center gap-3">
            <UAvatar :alt="clienteActivo.nombre" size="sm" />
            <div>
              <h3 class="font-semibold text-gray-900 dark:text-white">{{ clienteActivo.nombre }}</h3>
              <p class="text-xs text-gray-500 dark:text-gray-400">Gestión de acceso y datos</p>
            </div>
          </div>
        </template>

        <div class="space-y-5">
          <!-- Credenciales de acceso -->
          <div>
            <h4 class="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wide mb-2">Acceso a la app</h4>
            <div class="bg-gray-50 dark:bg-gray-800 rounded-lg p-3 mb-3">
              <p class="text-xs text-gray-500 dark:text-gray-400 mb-0.5">Email de login</p>
              <p class="text-sm font-medium text-gray-900 dark:text-white">{{ clienteActivo.email }}</p>
            </div>
            <div class="space-y-2">
              <div>
                <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Nueva contraseña</label>
                <UInput
                  v-model="nuevaPassword"
                  type="password"
                  placeholder="Mínimo 6 caracteres"
                  class="w-full"
                />
              </div>
              <UButton
                size="sm"
                color="orange"
                variant="soft"
                icon="i-heroicons-key"
                :loading="reseteando"
                :disabled="nuevaPassword.length < 6"
                @click="resetearPassword"
              >
                Cambiar contraseña
              </UButton>
            </div>
          </div>

          <UDivider />

          <!-- Datos del cliente -->
          <div>
            <h4 class="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wide mb-2">Datos del cliente</h4>
            <div class="space-y-3">
              <div>
                <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Nombre completo</label>
                <UInput v-model="formEditar.nombre" class="w-full" />
              </div>
              <div>
                <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">País</label>
                <UInput v-model="formEditar.pais" class="w-full" />
              </div>
              <div>
                <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Celular</label>
                <UInput v-model="formEditar.celular" class="w-full" />
              </div>
              <div>
                <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Instagram</label>
                <UInput v-model="formEditar.instagram" placeholder="@usuario" class="w-full" />
              </div>
            </div>
          </div>
        </div>

        <template #footer>
          <div class="flex items-center justify-between gap-2">
            <UButton
              variant="soft"
              color="primary"
              icon="i-heroicons-arrow-right-on-rectangle"
              @click="seleccionarYCerrar"
            >
              Seleccionar cliente
            </UButton>
            <div class="flex gap-2">
              <UButton variant="ghost" color="gray" @click="modalGestion = false">Cancelar</UButton>
              <UButton :loading="actualizando" icon="i-heroicons-check" @click="actualizarCliente">
                Guardar cambios
              </UButton>
            </div>
          </div>
        </template>
      </UCard>
    </UModal>
  </div>
</template>

<script setup lang="ts">
import type { ClienteEstadoMes, ClienteResumen, EstadoMesCliente } from '~/types/api'

const { get, post, patch, put } = useApi()
const { formatMoneda } = useCurrency()
const clienteStore = useClienteStore()
const router = useRouter()
const toast = useToast()

const loading = ref(true)
const clientes = ref<ClienteEstadoMes[]>([])
const mesLabel = new Date().toLocaleDateString('es-CR', { month: 'long' })

function estadoColor(estado: EstadoMesCliente): 'green' | 'red' | 'blue' | 'gray' {
  switch (estado) {
    case 'SUPERAVIT': return 'green'
    case 'DEFICIT': return 'red'
    case 'EQUILIBRIO': return 'blue'
    default: return 'gray'
  }
}

function estadoLabel(estado: EstadoMesCliente): string {
  switch (estado) {
    case 'SUPERAVIT': return 'Superávit'
    case 'DEFICIT': return 'Déficit'
    case 'EQUILIBRIO': return 'Equilibrio'
    case 'SIN_DATOS': return 'Sin datos'
    default: return 'Sin presupuesto'
  }
}

function fmtSaldo(c: ClienteEstadoMes): string {
  return formatMoneda(c.saldo ?? 0, (c.moneda ?? 'CRC') as 'CRC' | 'USD')
}

function fechaRelativa(iso: string): string {
  const dias = Math.floor((Date.now() - new Date(iso).getTime()) / 86400000)
  if (dias <= 0) return 'Hoy'
  if (dias === 1) return 'Ayer'
  if (dias < 30) return `Hace ${dias} días`
  return new Date(iso).toLocaleDateString('es-CR')
}
const modalNuevo = ref(false)
const guardando = ref(false)
const form = reactive({ nombre: '', email: '', password: '', pais: '', celular: '' })

// Modal gestión
const modalGestion = ref(false)
const clienteActivo = ref<ClienteResumen | null>(null)
const nuevaPassword = ref('')
const reseteando = ref(false)
const actualizando = ref(false)
const formEditar = reactive({ nombre: '', pais: '', celular: '', instagram: '' })

async function cargar() {
  loading.value = true
  try {
    clientes.value = await get<ClienteEstadoMes[]>('/clientes/tablero')
  } finally {
    loading.value = false
  }
}

function seleccionar(c: ClienteResumen) {
  clienteStore.setCliente(c)
  router.push('/dashboard')
}

function abrirGestion(c: ClienteResumen) {
  clienteActivo.value = c
  nuevaPassword.value = ''
  formEditar.nombre = c.nombre
  formEditar.pais = c.pais ?? ''
  formEditar.celular = ''
  formEditar.instagram = ''
  modalGestion.value = true
}

function seleccionarYCerrar() {
  if (clienteActivo.value) seleccionar(clienteActivo.value)
}

async function crear() {
  guardando.value = true
  try {
    await post('/clientes', form)
    modalNuevo.value = false
    Object.assign(form, { nombre: '', email: '', password: '', pais: '', celular: '' })
    await cargar()
    toast.add({ title: 'Cliente creado', color: 'green', icon: 'i-heroicons-check-circle' })
  } catch (e: any) {
    toast.add({ title: 'Error al crear cliente', description: e?.message ?? '', color: 'red', icon: 'i-heroicons-exclamation-triangle' })
  } finally {
    guardando.value = false
  }
}

async function resetearPassword() {
  if (!clienteActivo.value || nuevaPassword.value.length < 6) return
  reseteando.value = true
  try {
    await patch(`/clientes/${clienteActivo.value.id}/reset-password`, { nueva_password: nuevaPassword.value })
    nuevaPassword.value = ''
    toast.add({ title: 'Contraseña actualizada', description: `${clienteActivo.value.nombre} ya puede iniciar sesión con la nueva contraseña.`, color: 'green', icon: 'i-heroicons-check-circle' })
  } catch (e: any) {
    toast.add({ title: 'Error al cambiar contraseña', description: e?.message ?? '', color: 'red', icon: 'i-heroicons-exclamation-triangle' })
  } finally {
    reseteando.value = false
  }
}

async function actualizarCliente() {
  if (!clienteActivo.value) return
  actualizando.value = true
  try {
    await put(`/clientes/${clienteActivo.value.id}`, {
      nombre: formEditar.nombre || undefined,
      pais: formEditar.pais || undefined,
      celular: formEditar.celular || undefined,
      instagram: formEditar.instagram || undefined,
    })
    await cargar()
    modalGestion.value = false
    toast.add({ title: 'Datos actualizados', color: 'green', icon: 'i-heroicons-check-circle' })
  } catch (e: any) {
    toast.add({ title: 'Error al actualizar', description: e?.message ?? '', color: 'red', icon: 'i-heroicons-exclamation-triangle' })
  } finally {
    actualizando.value = false
  }
}

onMounted(cargar)
</script>
