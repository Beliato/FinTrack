import { describe, it, expect } from 'vitest'
import { MESES_CORTOS, MESES_COMPLETOS, CATEGORIA_LABELS } from '../composables/usePresupuestoConstants'

describe('MESES_CORTOS', () => {
  it('has exactly 12 months', () => {
    expect(MESES_CORTOS).toHaveLength(12)
  })

  it('starts with Ene and ends with Dic', () => {
    expect(MESES_CORTOS[0]).toBe('Ene')
    expect(MESES_CORTOS[11]).toBe('Dic')
  })

  it('index matches calendar month - 1', () => {
    // January = index 0, December = index 11
    expect(MESES_CORTOS[0]).toBe('Ene')  // mes 1
    expect(MESES_CORTOS[5]).toBe('Jun')  // mes 6
    expect(MESES_CORTOS[11]).toBe('Dic') // mes 12
  })
})

describe('MESES_COMPLETOS', () => {
  it('has exactly 12 months', () => {
    expect(MESES_COMPLETOS).toHaveLength(12)
  })

  it('starts with Enero and ends with Diciembre', () => {
    expect(MESES_COMPLETOS[0]).toBe('Enero')
    expect(MESES_COMPLETOS[11]).toBe('Diciembre')
  })

  it('MESES_CORTOS and MESES_COMPLETOS are in the same order', () => {
    // Both should have the same months in the same order
    expect(MESES_CORTOS[4]).toBe('May')
    expect(MESES_COMPLETOS[4]).toBe('Mayo')
    expect(MESES_CORTOS[8]).toBe('Sep')
    expect(MESES_COMPLETOS[8]).toBe('Septiembre')
  })
})

describe('CATEGORIA_LABELS', () => {
  it('has a label for INGRESOS', () => {
    expect(CATEGORIA_LABELS.INGRESOS).toBe('Ingresos')
  })

  it('has a label for AHORROS_PROVISIONES', () => {
    expect(CATEGORIA_LABELS.AHORROS_PROVISIONES).toBe('Ahorros / Provisiones')
  })

  it('has labels for all 13 categories', () => {
    const keys = Object.keys(CATEGORIA_LABELS)
    expect(keys).toHaveLength(13)
  })

  it('all label values are non-empty strings', () => {
    for (const [key, label] of Object.entries(CATEGORIA_LABELS)) {
      expect(typeof label).toBe('string')
      expect(label.length).toBeGreaterThan(0)
    }
  })
})
