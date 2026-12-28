export type Rol = 'ASESOR' | 'CLIENTE' | 'INDEPENDIENTE'
export type TipoMovimientoPresupuesto = 'GASTO' | 'INGRESO'
export type Moneda = 'CRC' | 'USD'
export type FrecuenciaRecurrencia = 'QUINCENAL' | 'BISEMANAL' | 'MENSUAL' | 'TRIMESTRAL' | 'SEMESTRAL' | 'ANUAL'
export type Plazo = 'CORTO' | 'MEDIANO' | 'LARGO'
export type EstadoPresupuesto = 'SUPERAVIT' | 'DEFICIT' | 'EQUILIBRIO'

// El nombre de categoría ahora es texto libre (las de fábrica conservan sus
// claves como "VIVIENDA"; las personalizadas usan su nombre, p.ej. "Bebé").
export type NombreCategoria = string

export type TipoCategoria = 'INGRESO' | 'AHORRO' | 'GASTO'

export type ModoMultimoneda = 'CONVERTIR' | 'ORIGINAL'

export interface Usuario {
  id: number
  email: string
  nombre: string
  rol: Rol
  moneda_preferida: Moneda
  modo_multimoneda: ModoMultimoneda
}

export interface TokenResponse {
  access_token: string
  token_type: string
  usuario: Usuario
}

export interface ClienteResumen {
  id: number
  nombre: string
  email: string
  pais: string | null
}

export type EstadoMesCliente = EstadoPresupuesto | 'SIN_DATOS' | 'SIN_PRESUPUESTO'

export interface ClienteEstadoMes extends ClienteResumen {
  estado_mes: EstadoMesCliente
  saldo: number | null
  moneda: string | null
  pct_ejecucion: number | null
  ultima_actividad: string | null
  mes_cerrado: boolean
}

export interface ValorMensual {
  mes: number
  presupuestado: number | null
  ejecutado: number | null
}

export type TipoCuenta = 'PLANILLA' | 'CORRIENTE' | 'AHORRO' | 'TARJETA' | 'EFECTIVO' | 'PAGO_DIRECTO'

export interface CuentaFinanciera {
  id: number
  nombre: string
  tipo: TipoCuenta
  moneda: Moneda
  ingreso_mensual: number | null
  activo: boolean
}

export interface FondeoCuenta {
  cuenta_id: number | null
  cuenta_nombre: string
  ingreso: number
  total_presupuestado: number
  total_real: number
  saldo_planificado: number
  saldo_real: number
}

export interface FondeoMes {
  cuentas: FondeoCuenta[]
  total_ingreso: number
  total_presupuestado: number
  total_real: number
  saldo_neto_planificado: number
  saldo_neto_real: number
}

export interface FilaTransferencia {
  plan_id: number
  rubro_id: number
  rubro_nombre: string
  categoria: NombreCategoria
  cuenta_origen_id: number | null
  cuenta_origen_nombre: string | null
  cuenta_destino_id: number | null
  cuenta_destino_nombre: string | null
  dia_pago: number | null
  cuenta_como_gasto: boolean
  presupuestado: number
  efectuada: boolean
  monto_real: number | null
  diferencia: number | null
}

export interface Rubro {
  id: number
  nombre: string
  orden: number
  oculto: boolean
  valores: ValorMensual[]
}

export interface Categoria {
  id: number
  nombre: NombreCategoria
  tipo: TipoCategoria
  orden: number
  rubros: Rubro[]
}

export interface Presupuesto {
  id: number
  cliente_id: number
  anio: number
  moneda: Moneda
  categorias: Categoria[]
}

export interface ResumenMensual {
  mes: number
  total_ingresos: number
  total_ahorros: number
  total_gastos: number
  saldo: number
  estado: EstadoPresupuesto
}

export interface ResumenAnual {
  anio: number
  moneda: Moneda
  meses: ResumenMensual[]
}

export interface MovimientoPresupuesto {
  id: number
  rubro_id: number
  mes: number
  tipo: TipoMovimientoPresupuesto
  monto: number
  descripcion: string | null
  fecha: string
  frecuencia_recurrencia: string | null
  // null = moneda del presupuesto (movimientos históricos / misma moneda)
  moneda: Moneda | null
  tipo_cambio: number | null
  // Vínculo con un bolsillo de ahorro (depósito a / pago desde ahorro)
  bolsillo_id: number | null
  // gasto cubierto con dinero de un ahorro: se lista pero no resta al mes
  cubierto_por_ahorro: boolean
}

export interface RecurrenciaCustom {
  id: number
  nombre: string
  dias: number | null
}

export interface ResumenCategoriaPdf {
  categoria: string
  presupuestado: number
  ejecutado: number
  diferencia_pct: number | null
}

export interface MovimientosPaginados {
  items: MovimientoPresupuesto[]
  total: number
  pagina: number
  total_paginas: number
}

export interface Bolsillo {
  id: number
  nombre: string
  moneda: Moneda
  saldo_actual: number
}

export interface Movimiento {
  id: number
  bolsillo_id: number
  fecha: string
  monto: number
  descripcion: string | null
}

export interface LedgerResponse {
  bolsillo: Bolsillo
  movimientos: Movimiento[]
  total_paginas: number
  pagina: number
}

export interface Prestamo {
  id: number
  cliente_id: number
  nombre: string
  saldo_actual: number
  tasa_interes: number | null
  cuotas_pagadas: number | null
  cuotas_totales: number | null
  cuota_mensual: number | null
  moneda: Moneda
}

export type TipoSeguimiento = 'AHORRO' | 'CREDITO'

export interface Meta {
  id: number
  cliente_id: number
  nombre: string
  anio_objetivo: number | null
  valor_objetivo: number | null
  moneda: Moneda
  plazo: Plazo
  en_progreso: boolean
  bolsillo_id: number | null
  rubro_id: number | null
  tipo_seguimiento: TipoSeguimiento
  descripcion: string | null
  saldo_bolsillo: number | null
  acumulado_rubro: number | null
  rubro_nombre: string | null
}

export interface Diagnostico {
  id: number
  cliente_id: number
  metodo_financiero: string | null
  sentimiento: string | null
  ingresos_fijos: string | null
  conoce_finanzas: string | null
  hace_presupuesto: string | null
  revisa_finanzas: string | null
  tiene_emprendimiento: string | null
  cuentas_separadas: string | null
  objetivo_asesoria: string | null
  que_cambiar: string | null
  referido_por: string | null
  es_padre_madre: string | null
  num_hijos: string | null
  responsable_finanzas: string | null
  created_at: string
}

export type Confianza = 'ALTA' | 'MEDIA' | 'BAJA'
export type Tendencia = 'ALZA' | 'BAJA' | 'ESTABLE'

export interface RubroPrediccion {
  nombre: string
  prediccion: number
  intervalo_inferior: number
  intervalo_superior: number
  confianza: Confianza
  n_datos: number
  ultimos_valores: number[]
  tendencia: Tendencia
}

export interface CategoriaPrediccion {
  nombre: string
  nombre_display: string
  total_prediccion: number
  rubros: RubroPrediccion[]
}

export interface PrediccionResponse {
  anio_objetivo: number
  mes_objetivo: number
  moneda: Moneda
  generado_en: string
  categorias: CategoriaPrediccion[]
}

export interface Recomendacion {
  id: number
  cliente_id: number
  asesor_id: number
  contenido: string
  created_at: string
}
