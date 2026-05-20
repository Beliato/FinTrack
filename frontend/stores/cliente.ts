import { defineStore } from 'pinia'
import type { ClienteResumen } from '~/types/api'

export const useClienteStore = defineStore('cliente', () => {
  const clienteActivo = ref<ClienteResumen | null>(null)
  const miClienteId = ref<number | null>(null)

  function setCliente(cliente: ClienteResumen | null) {
    clienteActivo.value = cliente
  }

  function setMiClienteId(id: number) {
    miClienteId.value = id
  }

  return { clienteActivo, miClienteId, setCliente, setMiClienteId }
})
