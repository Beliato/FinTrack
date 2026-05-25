export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  devtools: { enabled: true },

  modules: ['@nuxt/ui', '@pinia/nuxt', '@vueuse/nuxt', '@vite-pwa/nuxt'],

  pwa: {
    registerType: 'autoUpdate',
    manifest: {
      name: 'FinTrack — Gestión Financiera',
      short_name: 'FinTrack',
      description: 'Gestión Financiera Personal',
      theme_color: '#6366f1',
      background_color: '#f9fafb',
      display: 'standalone',
      start_url: '/dashboard',
      lang: 'es',
      icons: [
        { src: '/icon-192.png', sizes: '192x192', type: 'image/png', purpose: 'any maskable' },
        { src: '/icon-512.png', sizes: '512x512', type: 'image/png', purpose: 'any maskable' },
      ],
    },
    workbox: {
      navigateFallback: null,
      globPatterns: ['**/*.{js,css,html,svg,png,ico,woff2}'],
      runtimeCaching: [
        {
          // Cachea llamadas a la API (tanto local como producción)
          urlPattern: ({ url }: { url: URL }) => {
            const apiBase = process.env.NUXT_PUBLIC_API_BASE || 'http://localhost:8000'
            return url.href.startsWith(apiBase)
          },
          handler: 'NetworkFirst' as const,
          options: { cacheName: 'api-cache', networkTimeoutSeconds: 5 },
        },
      ],
    },
    devOptions: { enabled: false },
  },

  components: {
    dirs: [{ path: '~/components', pathPrefix: false }],
  },

  app: {
    pageTransition: { name: 'page', mode: 'out-in' },
    head: {
      htmlAttrs: { lang: 'es' },
      meta: [
        { name: 'description', content: 'FinTrack — Gestión Financiera Personal' },
      ],
    },
  },

  runtimeConfig: {
    public: {
      apiBase: process.env.NUXT_PUBLIC_API_BASE || 'http://localhost:8000',
    },
  },

  css: ['~/assets/css/main.css'],

  typescript: {
    strict: true,
  },

  nitro: {
    preset: 'netlify',
  },
})
