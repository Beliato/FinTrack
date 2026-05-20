import type { Moneda } from '~/types/api'

export function useCurrency() {
  const TC_DEFAULT = 520 // tipo de cambio CRC/USD por defecto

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

  function convertir(amount: number, de: Moneda, a: Moneda, tc = TC_DEFAULT): number {
    if (de === a) return amount
    if (de === 'CRC' && a === 'USD') return amount / tc
    if (de === 'USD' && a === 'CRC') return amount * tc
    return amount
  }

  return { formatCRC, formatUSD, formatMoneda, convertir }
}
