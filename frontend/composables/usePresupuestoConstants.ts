import type { NombreCategoria } from '~/types/api'

export const MESES_CORTOS = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'] as const

export const MESES_COMPLETOS = [
  'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
  'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre',
] as const

export const CATEGORIA_LABELS: Record<NombreCategoria, string> = {
  INGRESOS: 'Ingresos',
  AHORROS_PROVISIONES: 'Ahorros / Provisiones',
  VIVIENDA: 'Vivienda',
  SERVICIOS: 'Servicios',
  MEDICINA: 'Medicina',
  MOVILIDAD: 'Movilidad',
  ALIMENTACION: 'Alimentación y Hogar',
  CREDITOS: 'Créditos',
  RECREACION: 'Recreación',
  MASCOTAS: 'Mascotas',
  REGALOS: 'Regalos',
  OTROS: 'Otros',
  IMPREVISTOS: 'Imprevistos',
}

export function useMeses() {
  return { MESES_CORTOS, MESES_COMPLETOS }
}

export function useCategoriaLabels() {
  return CATEGORIA_LABELS
}
