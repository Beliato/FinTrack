<template>
  <div class="min-h-screen bg-gray-50 dark:bg-gray-950">

    <!-- Skip link -->
    <a
      href="#main-content"
      class="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:px-4 focus:py-2 focus:bg-white focus:text-primary-600 focus:rounded-lg focus:shadow-lg focus:outline-none"
    >
      Saltar al contenido principal
    </a>

    <!-- Top bar móvil -->
    <header class="lg:hidden fixed top-0 inset-x-0 z-40 h-14 bg-white dark:bg-gray-900 border-b border-gray-200 dark:border-gray-800 flex items-center justify-between px-4">
      <span class="text-lg font-bold text-primary-600 dark:text-primary-400">FinTrack</span>
      <button
        class="p-2 rounded-lg text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
        aria-label="Abrir menú"
        @click="menuAbierto = true"
      >
        <UIcon name="i-heroicons-bars-3" class="w-6 h-6" aria-hidden="true" />
      </button>
    </header>

    <!-- Overlay mobile -->
    <Transition name="fade">
      <div
        v-if="menuAbierto"
        class="lg:hidden fixed inset-0 z-40 bg-black/40"
        aria-hidden="true"
        @click="menuAbierto = false"
      />
    </Transition>

    <!-- Sidebar (drawer en mobile, fijo en desktop) -->
    <Transition name="slide">
      <aside
        v-show="menuAbierto || isDesktop"
        class="fixed top-0 left-0 z-50 h-full w-72 lg:w-64 bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-800 flex flex-col lg:translate-x-0 transition-transform duration-200"
        :class="{ '-translate-x-full': !menuAbierto && !isDesktop }"
        aria-label="Navegación principal"
      >
        <!-- Logo -->
        <div class="h-14 lg:h-16 flex items-center justify-between px-5 border-b border-gray-200 dark:border-gray-800 shrink-0">
          <span class="text-xl font-bold text-primary-600 dark:text-primary-400">FinTrack</span>
          <button
            class="lg:hidden p-1.5 rounded-lg text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800"
            aria-label="Cerrar menú"
            @click="menuAbierto = false"
          >
            <UIcon name="i-heroicons-x-mark" class="w-5 h-5" aria-hidden="true" />
          </button>
        </div>

        <!-- Selector de cliente (solo asesor) -->
        <div v-if="auth.isAsesor && clienteActivo" class="px-4 py-3 border-b border-gray-200 dark:border-gray-800 shrink-0">
          <p class="text-xs text-gray-500 dark:text-gray-400 mb-1">Cliente activo</p>
          <div class="flex items-center justify-between">
            <span class="text-sm font-medium text-gray-900 dark:text-white truncate">{{ clienteActivo.nombre }}</span>
            <NuxtLink to="/admin/clientes" class="text-xs text-primary-500 hover:text-primary-700 ml-2 shrink-0" @click="menuAbierto = false">cambiar</NuxtLink>
          </div>
        </div>

        <!-- Nav -->
        <nav class="flex-1 px-3 py-3 overflow-y-auto space-y-4" aria-label="Navegación principal">
          <div v-for="grupo in navGroups" :key="grupo.label">
            <p class="px-3 mb-1 text-[10px] font-bold text-gray-400 dark:text-gray-500 uppercase tracking-widest">
              {{ grupo.label }}
            </p>
            <div class="space-y-0.5">
              <NuxtLink
                v-for="item in grupo.items"
                :key="item.to"
                :to="item.to"
                class="flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors"
                :class="[
                  $route.path === item.to || (item.to !== '/dashboard' && $route.path.startsWith(item.to))
                    ? 'bg-primary-50 dark:bg-primary-900/20 text-primary-700 dark:text-primary-300'
                    : 'text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-900 dark:hover:text-white'
                ]"
                :aria-current="$route.path === item.to || (item.to !== '/dashboard' && $route.path.startsWith(item.to)) ? 'page' : undefined"
                @click="menuAbierto = false"
              >
                <UIcon :name="item.icon" class="w-4 h-4 flex-shrink-0" aria-hidden="true" />
                {{ item.label }}
              </NuxtLink>
            </div>
          </div>

          <!-- Sección asesor -->
          <div v-if="auth.isAsesor">
            <p class="px-3 mb-1 text-[10px] font-bold text-gray-400 dark:text-gray-500 uppercase tracking-widest">Asesor</p>
            <div class="space-y-0.5">
              <NuxtLink
                to="/admin/clientes"
                class="flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors"
                :class="[
                  $route.path.startsWith('/admin')
                    ? 'bg-primary-50 dark:bg-primary-900/20 text-primary-700 dark:text-primary-300'
                    : 'text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800'
                ]"
                :aria-current="$route.path.startsWith('/admin') ? 'page' : undefined"
                @click="menuAbierto = false"
              >
                <UIcon name="i-heroicons-users" class="w-4 h-4 flex-shrink-0" aria-hidden="true" />
                Mis clientes
              </NuxtLink>
            </div>
          </div>
        </nav>

        <!-- Footer: usuario -->
        <footer class="p-4 border-t border-gray-200 dark:border-gray-800 shrink-0">
          <div class="flex items-center gap-3">
            <UAvatar :alt="auth.usuario?.nombre" size="sm" />
            <div class="flex-1 min-w-0">
              <p class="text-sm font-medium text-gray-900 dark:text-white truncate">{{ auth.usuario?.nombre }}</p>
              <p class="text-xs text-gray-500 dark:text-gray-400 truncate">
                {{ auth.isAsesor ? 'Asesor' : auth.isIndependiente ? 'Independiente' : 'Cliente' }}
              </p>
            </div>
            <UButton
              icon="i-heroicons-arrow-right-on-rectangle"
              variant="ghost"
              color="gray"
              size="xs"
              aria-label="Cerrar sesión"
              @click="auth.logout()"
            />
          </div>
        </footer>
      </aside>
    </Transition>

    <!-- Main content: margen top en mobile (por el header fijo), margen left en desktop -->
    <main
      id="main-content"
      class="lg:ml-64 min-h-screen pt-14 lg:pt-0 overflow-x-hidden"
    >
      <slot />
    </main>
  </div>
</template>

<script setup lang="ts">
const auth = useAuthStore()
const clienteStore = useClienteStore()
const clienteActivo = computed(() => clienteStore.clienteActivo)

const menuAbierto = ref(false)
const isDesktop = ref(false)

onMounted(() => {
  const mq = window.matchMedia('(min-width: 1024px)')
  isDesktop.value = mq.matches
  mq.addEventListener('change', (e) => {
    isDesktop.value = e.matches
    if (e.matches) menuAbierto.value = false
  })
})

// Cerrar menú al navegar
const route = useRoute()
watch(() => route.path, () => { menuAbierto.value = false })

const navGroups = computed(() => [
  {
    label: 'Tu dinero',
    items: [
      { to: '/dashboard', label: 'Dashboard', icon: 'i-heroicons-chart-bar' },
      { to: '/presupuesto', label: 'Presupuesto', icon: 'i-heroicons-calculator' },
      { to: '/transferencias', label: 'Transferencias', icon: 'i-heroicons-arrows-right-left' },
      { to: '/ahorros', label: 'Ahorros', icon: 'i-heroicons-banknotes' },
      { to: '/prestamos', label: 'Préstamos', icon: 'i-heroicons-building-library' },
      { to: '/metas', label: 'Mis Metas', icon: 'i-heroicons-flag' },
    ],
  },
  {
    label: 'Análisis',
    items: [
      { to: '/tendencia', label: 'Tendencia', icon: 'i-heroicons-arrow-trending-up' },
      { to: '/prediccion', label: 'Predicción IA', icon: 'i-heroicons-sparkles' },
      { to: '/situacion', label: 'Situación', icon: 'i-heroicons-scale' },
    ],
  },
  {
    label: 'Personal',
    items: [
      { to: '/diagnostico', label: 'Diagnóstico', icon: 'i-heroicons-clipboard-document-list' },
      // Recomendaciones solo para clientes asesorados (no independientes)
      ...(!auth.isIndependiente ? [{ to: '/recomendaciones', label: 'Recomendaciones', icon: 'i-heroicons-light-bulb' }] : []),
      { to: '/perfil', label: 'Mi Perfil', icon: 'i-heroicons-cog-6-tooth' },
    ],
  },
])
</script>

<style scoped>
.fade-enter-active, .fade-leave-active { transition: opacity 0.2s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }

.slide-enter-active, .slide-leave-active { transition: transform 0.2s ease; }
.slide-enter-from, .slide-leave-to { transform: translateX(-100%); }
</style>
