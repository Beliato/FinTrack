<template>
  <UBadge
    :color="estado === 'SUPERAVIT' ? 'green' : estado === 'DEFICIT' ? 'red' : 'gray'"
    variant="subtle"
    size="xs"
  >
    {{ LABELS[estado] ?? estado }}
  </UBadge>
</template>

<script setup lang="ts">
import type { EstadoPresupuesto } from '~/types/api'
defineProps<{ estado: EstadoPresupuesto }>()

const LABELS: Record<EstadoPresupuesto, string> = {
  SUPERAVIT: 'Superávit',
  DEFICIT: 'Déficit',
  EQUILIBRIO: 'Equilibrio',
}
</script>
