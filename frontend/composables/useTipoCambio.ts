/**
 * Composable para obtener el tipo de cambio CRC/USD en tiempo real desde
 * la API de Hacienda (con caché de 1 hora en el backend).
 * Usa useState para compartir el valor entre componentes sin refetch.
 */
export function useTipoCambio() {
  const tc = useState<number>('tipoCambio', () => 520)
  const fuente = useState<string>('tipoCambioFuente', () => '')
  // Guarda el timestamp del último fetch para no repetir en la misma sesión
  const fetchedAt = useState<number>('tipoCambioFetchedAt', () => 0)

  async function fetchTc() {
    // Evitar múltiples llamadas simultáneas; refrescar si pasó más de 1 hora
    const ahora = Date.now()
    if (fetchedAt.value > 0 && ahora - fetchedAt.value < 3_600_000) return
    try {
      const { get } = useApi()
      const data = await get<{ venta: number; compra: number; fuente: string }>('/configuracion/tipo-cambio')
      tc.value = data.venta
      fuente.value = data.fuente
      fetchedAt.value = ahora
    } catch {
      // Mantiene el valor actual (default 520 o el último exitoso)
    }
  }

  return { tc, fuente, fetchTc }
}
