/**
 * Composable para exportar el resumen mensual o anual como PDF.
 * Usa jsPDF + jspdf-autotable.
 */
import type { ResumenMensual, ResumenAnual, ResumenCategoriaPdf } from '~/types/api'

const MESES = [
  '', 'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
  'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre',
]

export function usePdfExport() {
  const { formatMoneda } = useCurrency()

  async function exportarResumenMes(
    resumen: ResumenMensual,
    anio: number,
    moneda: string,
    analisisNarrativo?: string | null,
    clienteNombre?: string,
    categorias?: ResumenCategoriaPdf[],
  ) {
    // Import dinámico para no bloquear el bundle inicial
    const { jsPDF } = await import('jspdf')
    const { default: autoTable } = await import('jspdf-autotable')

    const doc = new jsPDF({ orientation: 'portrait', unit: 'mm', format: 'a4' })

    const PRIMARIO = [99, 102, 241] as [number, number, number]
    const GRIS = [107, 114, 128] as [number, number, number]
    const NEGRO = [17, 24, 39] as [number, number, number]

    const fmt = (v: number) => formatMoneda(v, moneda as 'CRC' | 'USD')
    const mesNombre = MESES[resumen.mes]
    const fechaGenerado = new Date().toLocaleDateString('es-CR', { day: '2-digit', month: 'long', year: 'numeric' })

    // ── Encabezado ──────────────────────────────────────────────────────────
    doc.setFillColor(...PRIMARIO)
    doc.rect(0, 0, 210, 28, 'F')

    doc.setTextColor(255, 255, 255)
    doc.setFontSize(18)
    doc.setFont('helvetica', 'bold')
    doc.text('FinTrack', 14, 12)

    doc.setFontSize(11)
    doc.setFont('helvetica', 'normal')
    doc.text('Reporte Financiero Mensual', 14, 20)

    doc.setFontSize(10)
    doc.text(`${mesNombre} ${anio}`, 210 - 14, 12, { align: 'right' })
    if (clienteNombre) doc.text(clienteNombre, 210 - 14, 20, { align: 'right' })

    // ── Subtítulo ───────────────────────────────────────────────────────────
    doc.setTextColor(...GRIS)
    doc.setFontSize(8)
    doc.text(`Generado el ${fechaGenerado}`, 14, 34)

    // ── Cards resumen ───────────────────────────────────────────────────────
    const estadoColor = resumen.estado === 'SUPERAVIT'
      ? ([22, 163, 74] as [number, number, number])
      : ([220, 38, 38] as [number, number, number])
    const estadoLabel = resumen.estado === 'SUPERAVIT' ? 'Superávit' : resumen.estado === 'DEFICIT' ? 'Déficit' : 'Equilibrio'

    const cards = [
      { label: 'Ingresos', value: fmt(resumen.total_ingresos), color: [22, 163, 74] as [number, number, number] },
      { label: 'Ahorros', value: fmt(resumen.total_ahorros), color: [59, 130, 246] as [number, number, number] },
      { label: 'Gastos', value: fmt(resumen.total_gastos), color: [249, 115, 22] as [number, number, number] },
      { label: estadoLabel, value: fmt(Math.abs(resumen.saldo)), color: estadoColor },
    ]

    const cardW = 43, cardH = 22, cardY = 40, gap = 3.5, startX = 14
    cards.forEach((c, i) => {
      const x = startX + i * (cardW + gap)
      doc.setFillColor(248, 250, 252)
      doc.roundedRect(x, cardY, cardW, cardH, 2, 2, 'F')
      doc.setDrawColor(226, 232, 240)
      doc.roundedRect(x, cardY, cardW, cardH, 2, 2, 'S')
      doc.setFillColor(...c.color)
      doc.roundedRect(x, cardY, 3, cardH, 1, 1, 'F')
      doc.setTextColor(...GRIS)
      doc.setFontSize(7)
      doc.setFont('helvetica', 'normal')
      doc.text(c.label, x + 6, cardY + 7)
      doc.setTextColor(...NEGRO)
      doc.setFontSize(9)
      doc.setFont('helvetica', 'bold')
      doc.text(c.value, x + 6, cardY + 15)
    })

    // ── Análisis narrativo ───────────────────────────────────────────────────
    let cursorY = cardY + cardH + 10

    if (analisisNarrativo) {
      doc.setTextColor(...PRIMARIO)
      doc.setFontSize(10)
      doc.setFont('helvetica', 'bold')
      doc.text('Análisis del mes', 14, cursorY)
      cursorY += 5

      doc.setTextColor(...GRIS)
      doc.setFontSize(8.5)
      doc.setFont('helvetica', 'normal')
      const lines = doc.splitTextToSize(analisisNarrativo, 182) as string[]
      doc.text(lines, 14, cursorY)
      cursorY += lines.length * 4.5 + 4
    }

    // ── Tabla de categorías ─────────────────────────────────────────────────
    doc.setTextColor(...PRIMARIO)
    doc.setFontSize(10)
    doc.setFont('helvetica', 'bold')
    doc.text('Resumen por categoría', 14, cursorY)
    cursorY += 4

    if (categorias?.length) {
      autoTable(doc, {
        startY: cursorY,
        head: [['Categoría', 'Presupuestado', 'Ejecutado', 'Desvío']],
        body: categorias.map(c => [
          c.categoria,
          fmt(c.presupuestado),
          fmt(c.ejecutado),
          c.diferencia_pct != null ? `${c.diferencia_pct > 0 ? '+' : ''}${c.diferencia_pct}%` : '—',
        ]),
        styles: { fontSize: 8, cellPadding: 3 },
        headStyles: { fillColor: PRIMARIO, textColor: [255, 255, 255], fontStyle: 'bold' },
        alternateRowStyles: { fillColor: [248, 250, 252] },
        columnStyles: {
          0: { cellWidth: 70 },
          1: { halign: 'right' },
          2: { halign: 'right' },
          3: { halign: 'right' },
        },
        didParseCell: (data) => {
          if (data.column.index === 3 && data.section === 'body') {
            const val = parseFloat(String(data.cell.raw).replace('%', '').replace('+', ''))
            if (val > 25) data.cell.styles.textColor = [194, 6, 6]
            else if (val > 15) data.cell.styles.textColor = [255, 204, 0]
            else if (val >= 0) data.cell.styles.textColor = [6, 194, 43]
          }
        },
      })
    } else {
      doc.setTextColor(...GRIS)
      doc.setFontSize(8)
      doc.text('Sin desglose de categorías disponible para este mes.', 14, cursorY + 5)
    }

    // ── Pie de página ────────────────────────────────────────────────────────
    const pageCount = doc.getNumberOfPages()
    for (let i = 1; i <= pageCount; i++) {
      doc.setPage(i)
      doc.setDrawColor(226, 232, 240)
      doc.line(14, 287, 196, 287)
      doc.setTextColor(...GRIS)
      doc.setFontSize(7)
      doc.text('FinTrack — Gestión Financiera Personal', 14, 292)
      doc.text(`Página ${i} de ${pageCount}`, 196, 292, { align: 'right' })
    }

    doc.save(`fintrack_${mesNombre.toLowerCase()}_${anio}.pdf`)
  }

  async function exportarResumenAnual(
    resumen: ResumenAnual,
    clienteNombre?: string,
  ) {
    const { jsPDF } = await import('jspdf')
    const { default: autoTable } = await import('jspdf-autotable')

    const doc = new jsPDF({ orientation: 'portrait', unit: 'mm', format: 'a4' })
    const PRIMARIO = [99, 102, 241] as [number, number, number]
    const GRIS = [107, 114, 128] as [number, number, number]
    const NEGRO = [17, 24, 39] as [number, number, number]
    const VERDE = [22, 163, 74] as [number, number, number]
    const ROJO = [220, 38, 38] as [number, number, number]

    const fmt = (v: number) => formatMoneda(v, resumen.moneda as 'CRC' | 'USD')
    const fechaGenerado = new Date().toLocaleDateString('es-CR', { day: '2-digit', month: 'long', year: 'numeric' })

    // ── Encabezado ──────────────────────────────────────────────────────────
    doc.setFillColor(...PRIMARIO)
    doc.rect(0, 0, 210, 28, 'F')
    doc.setTextColor(255, 255, 255)
    doc.setFontSize(18)
    doc.setFont('helvetica', 'bold')
    doc.text('FinTrack', 14, 12)
    doc.setFontSize(11)
    doc.setFont('helvetica', 'normal')
    doc.text('Reporte Financiero Anual', 14, 20)
    doc.setFontSize(10)
    doc.text(String(resumen.anio), 210 - 14, 12, { align: 'right' })
    if (clienteNombre) doc.text(clienteNombre, 210 - 14, 20, { align: 'right' })

    doc.setTextColor(...GRIS)
    doc.setFontSize(8)
    doc.text(`Generado el ${fechaGenerado}`, 14, 34)

    // ── Totales del año ─────────────────────────────────────────────────────
    const totalIngresos = resumen.meses.reduce((s, m) => s + m.total_ingresos, 0)
    const totalAhorros = resumen.meses.reduce((s, m) => s + m.total_ahorros, 0)
    const totalGastos = resumen.meses.reduce((s, m) => s + m.total_gastos, 0)
    const saldoAnual = totalIngresos - totalAhorros - totalGastos

    const cards = [
      { label: 'Ingresos año', value: fmt(totalIngresos), color: VERDE },
      { label: 'Ahorros año', value: fmt(totalAhorros), color: [59, 130, 246] as [number, number, number] },
      { label: 'Gastos año', value: fmt(totalGastos), color: [249, 115, 22] as [number, number, number] },
      { label: saldoAnual >= 0 ? 'Superávit' : 'Déficit', value: fmt(Math.abs(saldoAnual)), color: saldoAnual >= 0 ? VERDE : ROJO },
    ]

    const cardW = 43, cardH = 22, cardY = 40, gap = 3.5, startX = 14
    cards.forEach((c, i) => {
      const x = startX + i * (cardW + gap)
      doc.setFillColor(248, 250, 252)
      doc.roundedRect(x, cardY, cardW, cardH, 2, 2, 'F')
      doc.setDrawColor(226, 232, 240)
      doc.roundedRect(x, cardY, cardW, cardH, 2, 2, 'S')
      doc.setFillColor(...c.color)
      doc.roundedRect(x, cardY, 3, cardH, 1, 1, 'F')
      doc.setTextColor(...GRIS)
      doc.setFontSize(7)
      doc.setFont('helvetica', 'normal')
      doc.text(c.label, x + 6, cardY + 7)
      doc.setTextColor(...NEGRO)
      doc.setFontSize(9)
      doc.setFont('helvetica', 'bold')
      doc.text(c.value, x + 6, cardY + 15)
    })

    // ── Tabla mensual ────────────────────────────────────────────────────────
    let cursorY = cardY + cardH + 10
    doc.setTextColor(...PRIMARIO)
    doc.setFontSize(10)
    doc.setFont('helvetica', 'bold')
    doc.text('Resumen mensual', 14, cursorY)
    cursorY += 4

    const MESES_CORTOS_PDF = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic']

    autoTable(doc, {
      startY: cursorY,
      head: [['Mes', 'Ingresos', 'Ahorros', 'Gastos', 'Saldo', 'Estado']],
      body: resumen.meses.map(m => [
        MESES_CORTOS_PDF[m.mes - 1],
        fmt(m.total_ingresos),
        fmt(m.total_ahorros),
        fmt(m.total_gastos),
        fmt(Math.abs(m.saldo)),
        m.estado === 'SUPERAVIT' ? 'Superávit' : m.estado === 'DEFICIT' ? 'Déficit' : 'Equilibrio',
      ]),
      foot: [['Total', fmt(totalIngresos), fmt(totalAhorros), fmt(totalGastos), fmt(Math.abs(saldoAnual)), saldoAnual >= 0 ? 'Superávit' : 'Déficit']],
      styles: { fontSize: 7.5, cellPadding: 2.5 },
      headStyles: { fillColor: PRIMARIO, textColor: [255, 255, 255], fontStyle: 'bold' },
      footStyles: { fillColor: [240, 240, 255], textColor: NEGRO, fontStyle: 'bold' },
      alternateRowStyles: { fillColor: [248, 250, 252] },
      columnStyles: {
        0: { cellWidth: 14 },
        1: { halign: 'right' },
        2: { halign: 'right' },
        3: { halign: 'right' },
        4: { halign: 'right' },
        5: { halign: 'center' },
      },
      didParseCell: (data) => {
        if (data.column.index === 5 && data.section === 'body') {
          const v = String(data.cell.raw)
          if (v === 'Superávit') data.cell.styles.textColor = [22, 163, 74]
          else if (v === 'Déficit') data.cell.styles.textColor = [220, 38, 38]
        }
      },
    })

    // ── Pie de página ────────────────────────────────────────────────────────
    const pageCount = doc.getNumberOfPages()
    for (let i = 1; i <= pageCount; i++) {
      doc.setPage(i)
      doc.setDrawColor(226, 232, 240)
      doc.line(14, 287, 196, 287)
      doc.setTextColor(...GRIS)
      doc.setFontSize(7)
      doc.text('FinTrack — Gestión Financiera Personal', 14, 292)
      doc.text(`Página ${i} de ${pageCount}`, 196, 292, { align: 'right' })
    }

    doc.save(`fintrack_anual_${resumen.anio}.pdf`)
  }

  return { exportarResumenMes, exportarResumenAnual }
}
