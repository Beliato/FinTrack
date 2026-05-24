import { defineStore } from 'pinia'
import type { Usuario, TokenResponse } from '~/types/api'

export const useAuthStore = defineStore('auth', () => {
  const usuario = ref<Usuario | null>(null)
  const token = useCookie<string | null>('ft_token', {
    maxAge: 60 * 60 * 24,
    sameSite: 'lax',
  })

  const isAuthenticated = computed(() => !!token.value && !!usuario.value)
  const isAsesor = computed(() => usuario.value?.rol === 'ASESOR')
  const isCliente = computed(() => usuario.value?.rol === 'CLIENTE')
  const isIndependiente = computed(() => usuario.value?.rol === 'INDEPENDIENTE')
  const isClienteOIndependiente = computed(() => isCliente.value || isIndependiente.value)

  async function login(email: string, password: string) {
    const config = useRuntimeConfig()
    const res = await fetch(`${config.public.apiBase}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      throw new Error(err.detail || 'Credenciales incorrectas')
    }
    const data: TokenResponse = await res.json()
    token.value = data.access_token
    usuario.value = data.usuario
    return data.usuario
  }

  async function fetchMe() {
    if (!token.value) return
    const config = useRuntimeConfig()
    try {
      const res = await fetch(`${config.public.apiBase}/auth/me`, {
        headers: { Authorization: `Bearer ${token.value}` },
      })
      if (res.ok) {
        usuario.value = await res.json()
      } else {
        logout()
      }
    } catch {
      logout()
    }
  }

  function logout() {
    token.value = null
    usuario.value = null
    navigateTo('/login')
  }

  function updateUser(data: Partial<Usuario>) {
    if (usuario.value) Object.assign(usuario.value, data)
  }

  return { usuario, token, isAuthenticated, isAsesor, isCliente, isIndependiente, isClienteOIndependiente, login, fetchMe, logout, updateUser }
})
