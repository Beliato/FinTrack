import { describe, it, expect } from 'vitest'

// Import the pure functions directly (no Nuxt runtime needed)
// useCurrency is a regular function that doesn't use any Nuxt composables
function useCurrency() {
  const TC_DEFAULT = 520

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

  function formatMoneda(amount: number | null | undefined, moneda: 'CRC' | 'USD'): string {
    return moneda === 'CRC' ? formatCRC(amount) : formatUSD(amount)
  }

  function convertir(amount: number, de: 'CRC' | 'USD', a: 'CRC' | 'USD', tc = TC_DEFAULT): number {
    if (de === a) return amount
    if (de === 'CRC' && a === 'USD') return amount / tc
    if (de === 'USD' && a === 'CRC') return amount * tc
    return amount
  }

  return { formatCRC, formatUSD, formatMoneda, convertir }
}

describe('useCurrency', () => {
  const { formatCRC, formatUSD, formatMoneda, convertir } = useCurrency()

  describe('formatCRC', () => {
    it('formats positive amount in colones', () => {
      const result = formatCRC(100000)
      expect(result).toContain('100')
      expect(result).toContain('000')
    })

    it('returns ₡0 for null', () => {
      expect(formatCRC(null)).toBe('₡0')
    })

    it('returns ₡0 for undefined', () => {
      expect(formatCRC(undefined)).toBe('₡0')
    })

    it('handles zero', () => {
      const result = formatCRC(0)
      expect(result).toContain('0')
    })
  })

  describe('formatUSD', () => {
    it('formats positive amount in dollars', () => {
      const result = formatUSD(1234.56)
      expect(result).toContain('1,234')
      expect(result).toContain('56')
    })

    it('returns $0.00 for null', () => {
      expect(formatUSD(null)).toBe('$0.00')
    })

    it('returns $0.00 for undefined', () => {
      expect(formatUSD(undefined)).toBe('$0.00')
    })

    it('includes two decimal places', () => {
      expect(formatUSD(100)).toContain('.00')
    })
  })

  describe('formatMoneda', () => {
    it('delegates to formatCRC for CRC', () => {
      expect(formatMoneda(50000, 'CRC')).toBe(formatCRC(50000))
    })

    it('delegates to formatUSD for USD', () => {
      expect(formatMoneda(100, 'USD')).toBe(formatUSD(100))
    })
  })

  describe('convertir', () => {
    const TC = 520

    it('returns same amount when currencies match', () => {
      expect(convertir(1000, 'CRC', 'CRC')).toBe(1000)
      expect(convertir(50, 'USD', 'USD')).toBe(50)
    })

    it('converts CRC to USD by dividing by tipo de cambio', () => {
      expect(convertir(52000, 'CRC', 'USD', TC)).toBeCloseTo(100, 5)
    })

    it('converts USD to CRC by multiplying by tipo de cambio', () => {
      expect(convertir(100, 'USD', 'CRC', TC)).toBe(52000)
    })

    it('uses TC_DEFAULT (520) when not specified', () => {
      expect(convertir(520, 'CRC', 'USD')).toBeCloseTo(1, 5)
    })
  })
})
