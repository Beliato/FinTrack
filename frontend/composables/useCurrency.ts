import type { Moneda } from '~/types/api'

export function useCurrency() {
  const { tc } = useTipoCambio()

  function formatCRC(amount: number | null | undefined): string {
    if (amount == null) return '₡0'
    return new Intl.NumberFormat('es-CR', {
      style: 'currency',
      currency: 'CRC',
      minimumFractionDigits: 0,
      maximumFractionDigits: 0,
    }).format(amount)
  }

  function formatUSD(amount: number | null | undefined): string {
    if (amount == null) return '$0.00'
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 2,
    }).format(amount)
  }

  function formatMoneda(amount: number | null | undefined, moneda: Moneda): string {
    return moneda === 'CRC' ? formatCRC(amount) : formatUSD(amount)
  }

  function convertir(amount: number, de: Moneda, a: Moneda, tcOverride?: number): number {
    if (de === a) return amount
    const rate = tcOverride ?? tc.value ?? 520
    if (de === 'CRC' && a === 'USD') return amount / rate
    if (de === 'USD' && a === 'CRC') return amount * rate
    return amount
  }

  return { formatCRC, formatUSD, formatMoneda, convertir }
}
