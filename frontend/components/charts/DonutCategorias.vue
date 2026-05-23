<template>
  <div class="w-full h-full" role="img" :aria-label="`Distribución de gastos por categoría — ${mes}`">
    <Doughnut :data="chartData" :options="chartOptions" aria-hidden="true" />
  </div>
</template>

<script setup lang="ts">
import { Doughnut } from 'vue-chartjs'
import { Chart as ChartJS, ArcElement, Tooltip, Legend } from 'chart.js'
import type { Categoria } from '~/types/api'

ChartJS.register(ArcElement, Tooltip, Legend)

const props = defineProps<{
  categorias: Categoria[]
  mes: number
  moneda: string
}>()

const EXCLUIR = new Set(['INGRESOS', 'AHORROS_PROVISIONES'])

const COLORES = [
  '#6366f1', '#f59e0b', '#10b981', '#ef4444', '#3b82f6',
  '#8b5cf6', '#ec4899', '#14b8a6', '#f97316', '#84cc16',
  '#06b6d4', '#a855f7',
]

const CATEGORIA_LABELS = useCategoriaLabels()

const chartData = computed(() => {
  const datos = props.categorias
    .filter(c => !EXCLUIR.has(c.nombre))
    .map(c => ({
      label: CATEGORIA_LABELS[c.nombre] ?? c.nombre,
      total: c.rubros.reduce((sum, r) => {
        const val = r.valores.find(v => v.mes === props.mes)
        return sum + (val?.ejecutado ?? 0)
      }, 0),
    }))
    .filter(d => d.total > 0)
    .sort((a, b) => b.total - a.total)

  return {
    labels: datos.map(d => d.label),
    datasets: [{
      data: datos.map(d => d.total),
      backgroundColor: datos.map((_, i) => COLORES[i % COLORES.length]),
      borderWidth: 2,
      borderColor: '#ffffff',
    }],
  }
})

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  cutout: '62%',
  plugins: {
    legend: {
      position: 'right' as const,
      labels: { boxWidth: 10, font: { size: 10 }, padding: 8 },
    },
    tooltip: {
      callbacks: {
        label: (ctx: any) => {
          const val = ctx.raw as number
          const total = (ctx.dataset.data as number[]).reduce((a: number, b: number) => a + b, 0)
          const pct = total > 0 ? ((val / total) * 100).toFixed(1) : '0'
          const sym = props.moneda === 'CRC' ? '₡' : '$'
          const fmtd = props.moneda === 'CRC'
            ? val.toLocaleString('es-CR', { maximumFractionDigits: 0 })
            : val.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
          return ` ${sym}${fmtd} (${pct}%)`
        },
      },
    },
  },
}
</script>
