<template>
  <UBadge
    :color="estado === 'SUPERAVIT' ? 'green' : estado === 'DEFICIT' ? 'red' : 'gray'"
    variant="subtle"
    size="xs"
  >
    {{ estado }}
  </UBadge>
</template>

<script setup lang="ts">
import type { EstadoPresupuesto } from '~/types/api'
defineProps<{ estado: EstadoPresupuesto }>()
</script>
