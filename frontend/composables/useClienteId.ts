export function useClienteId() {
  const auth = useAuthStore()
  const clienteStore = useClienteStore()
  const { get } = useApi()

  async function resolver(): Promise<number> {
    if (auth.isAsesor) {
      return clienteStore.clienteActivo?.id ?? 0
    }
    if (auth.isClienteOIndependiente) {
      if (clienteStore.miClienteId) return clienteStore.miClienteId
      try {
        const c = await get<{ id: number }>('/auth/me/cliente')
        clienteStore.setMiClienteId(c.id)
        return c.id
      } catch {
        return 0
      }
    }
    return 0
  }

  return { resolver }
}
