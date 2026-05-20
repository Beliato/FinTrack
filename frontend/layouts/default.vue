<template>
  <div class="min-h-screen bg-gray-50 dark:bg-gray-950 flex">
    <!-- Sidebar -->
    <aside class="w-64 bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-800 flex flex-col">
      <!-- Logo -->
      <div class="h-16 flex items-center px-6 border-b border-gray-200 dark:border-gray-800">
        <span class="text-xl font-bold text-primary-600 dark:text-primary-400">FinTrack</span>
      </div>

      <!-- Selector de cliente (solo asesor) -->
      <div v-if="auth.isAsesor && clienteActivo" class="px-4 py-3 border-b border-gray-200 dark:border-gray-800">
        <p class="text-xs text-gray-500 dark:text-gray-400 mb-1">Cliente activo</p>
        <div class="flex items-center justify-between">
          <span class="text-sm font-medium text-gray-900 dark:text-white truncate">{{ clienteActivo.nombre }}</span>
          <NuxtLink to="/admin/clientes" class="text-xs text-primary-500 hover:text-primary-700 ml-2">cambiar</NuxtLink>
        </div>
      </div>

      <!-- Nav -->
      <nav class="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        <NuxtLink
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors"
          :class="[
            $route.path.startsWith(item.to)
              ? 'bg-primary-50 dark:bg-primary-900/20 text-primary-700 dark:text-primary-300'
              : 'text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-900 dark:hover:text-white'
          ]"
        >
          <UIcon :name="item.icon" class="w-5 h-5 flex-shrink-0" />
          {{ item.label }}
        </NuxtLink>

        <div v-if="auth.isAsesor" class="pt-4">
          <p class="px-3 text-xs font-semibold text-gray-400 dark:text-gray-500 uppercase tracking-wider mb-2">Asesor</p>
          <NuxtLink
            to="/admin/clientes"
            class="flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors"
            :class="[
              $route.path.startsWith('/admin')
                ? 'bg-primary-50 dark:bg-primary-900/20 text-primary-700 dark:text-primary-300'
                : 'text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800'
            ]"
          >
            <UIcon name="i-heroicons-users" class="w-5 h-5 flex-shrink-0" />
            Mis clientes
          </NuxtLink>
        </div>
      </nav>

      <!-- Footer: usuario -->
      <div class="p-4 border-t border-gray-200 dark:border-gray-800">
        <div class="flex items-center gap-3">
          <UAvatar :alt="auth.usuario?.nombre" size="sm" />
          <div class="flex-1 min-w-0">
            <p class="text-sm font-medium text-gray-900 dark:text-white truncate">{{ auth.usuario?.nombre }}</p>
            <p class="text-xs text-gray-500 dark:text-gray-400 truncate">{{ auth.usuario?.rol }}</p>
          </div>
          <UButton icon="i-heroicons-arrow-right-on-rectangle" variant="ghost" color="gray" size="xs" @click="auth.logout()" />
        </div>
      </div>
    </aside>

    <!-- Main content -->
    <main class="flex-1 overflow-y-auto">
      <slot />
    </main>
  </div>
</template>

<script setup lang="ts">
const auth = useAuthStore()
const clienteStore = useClienteStore()
const clienteActivo = computed(() => clienteStore.clienteActivo)
const route = useRoute()

const navItems = [
  { to: '/dashboard', label: 'Dashboard', icon: 'i-heroicons-chart-bar' },
  { to: '/presupuesto', label: 'Presupuesto', icon: 'i-heroicons-calculator' },
  { to: '/ahorros', label: 'Ahorros', icon: 'i-heroicons-banknotes' },
  { to: '/prestamos', label: 'Préstamos', icon: 'i-heroicons-building-library' },
  { to: '/metas', label: 'Mis Metas', icon: 'i-heroicons-flag' },
  { to: '/prediccion', label: 'Predicción IA', icon: 'i-heroicons-sparkles' },
  { to: '/diagnostico', label: 'Diagnóstico', icon: 'i-heroicons-clipboard-document-list' },
  { to: '/recomendaciones', label: 'Recomendaciones', icon: 'i-heroicons-light-bulb' },
]
</script>
