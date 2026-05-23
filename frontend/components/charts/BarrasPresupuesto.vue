<template>
  <div
    role="img"
    :aria-label="`Gráfica de barras: Ingresos, Gastos y Ahorros mensuales del año ${resumen.anio} en ${resumen.moneda}`"
  >
    <Bar :data="chartData" :options="chartOptions" aria-hidden="true" />
  </div>
</template>

<script setup lang="ts">
import { Bar } from 'vue-chartjs'
import {
  Chart as ChartJS, CategoryScale, LinearScale, BarElement,
  Title, Tooltip, Legend
} from 'chart.js'
import type { ResumenAnual } from '~/types/api'

ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend)

const props = defineProps<{ resumen: ResumenAnual }>()

const MESES = ['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic']

const chartData = computed(() => ({
  labels: props.resumen.meses.map(m => MESES[m.mes - 1]),
  datasets: [
    {
      label: 'Ingresos',
      data: props.resumen.meses.map(m => m.total_ingresos),
      backgroundColor: 'rgba(34, 197, 94, 0.7)',
    },
    {
      label: 'Gastos',
      data: props.resumen.meses.map(m => m.total_gastos),
      backgroundColor: 'rgba(249, 115, 22, 0.7)',
    },
    {
      label: 'Ahorros',
      data: props.resumen.meses.map(m => m.total_ahorros),
      backgroundColor: 'rgba(59, 130, 246, 0.7)',
    },
  ],
}))

const chartOptions = {
  responsive: true,
  plugins: { legend: { position: 'top' as const } },
  scales: { y: { beginAtZero: true } },
}
</script>
