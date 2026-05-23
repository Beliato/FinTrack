/**
 * Composable para obtener el tipo de cambio CRC/USD en tiempo real desde
 * la API de Hacienda (con caché de 1 hora en el backend).
 * Usa useState para compartir el valor entre componentes sin refetch.
 */
export function useTipoCambio() {
  const tc = useState<number>('tipoCambio', () => 520)
  const fuente = useState<string>('tipoCambioFuente', () => '')
  const cargado = useState<boolean>('tipoCambioCargado', () => false)

  async function fetchTc() {
    if (cargado.value) return
    try {
      const { get } = useApi()
      const data = await get<{ venta: number; compra: number; fuente: string }>('/configuracion/tipo-cambio')
      tc.value = data.venta
      fuente.value = data.fuente
      cargado.value = true
    } catch {
      // Mantiene el valor por defecto de 520
    }
  }

  return { tc, fuente, fetchTc }
}
