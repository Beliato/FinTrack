<template>
  <div class="p-4 sm:p-6 space-y-4">
    <!-- Header -->
    <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <div class="flex items-center gap-3">
        <NuxtLink to="/presupuesto" class="text-gray-400 hover:text-gray-600 shrink-0" :aria-label="`Volver a la lista de presupuestos`">
          <UIcon name="i-heroicons-arrow-left" class="w-5 h-5" aria-hidden="true" />
        </NuxtLink>
        <h1 class="text-lg sm:text-2xl font-bold text-gray-900 dark:text-white">Presupuesto {{ anio }}</h1>
      </div>
      <div class="flex items-center gap-2 flex-wrap">
        <UBadge v-if="presupuesto" :color="presupuesto.moneda === 'CRC' ? 'blue' : 'green'" variant="subtle">
          {{ presupuesto.moneda }}
        </UBadge>
        <!-- CTA agregar transacción (solo modo ejecución) -->
        <UButton
          v-if="presupuesto && !modoEdicion"
          icon="i-heroicons-plus-circle"
          color="primary"
          size="sm"
          @click="modalAbierto = true"
        >
          <span class="hidden sm:inline">Agregar gasto / ingreso</span>
          <span class="sm:hidden">Agregar</span>
        </UButton>
        <UButton
          v-if="presupuesto && !modoEdicion"
          icon="i-heroicons-arrow-down-on-square-stack"
          color="green"
          variant="soft"
          size="sm"
          @click="modalDepositoAbierto = true"
        >
          <span class="hidden sm:inline">Depositar a ahorro</span>
          <span class="sm:hidden">Depositar</span>
        </UButton>
        <UButton
          v-if="presupuesto && !modoEdicion"
          icon="i-heroicons-arrow-up-on-square-stack"
          color="amber"
          variant="soft"
          size="sm"
          @click="modalPagoAbierto = true"
        >
          <span class="hidden sm:inline">Pagar desde ahorro</span>
          <span class="sm:hidden">Pagar</span>
        </UButton>
        <UButton
          v-if="presupuesto && !modoEdicion"
          icon="i-heroicons-lock-closed"
          color="violet"
          variant="soft"
          size="sm"
          @click="modalCierreAbierto = true"
        >
          <span class="hidden sm:inline">Cerrar mes</span>
          <span class="sm:hidden">Cerrar</span>
        </UButton>
        <!-- Toggle números completos -->
        <UButton
          v-if="presupuesto"
          :icon="numerosCompletos ? 'i-heroicons-calculator' : 'i-heroicons-hashtag'"
          color="gray"
          variant="outline"
          size="sm"
          :aria-label="numerosCompletos ? 'Mostrar números abreviados' : 'Mostrar números completos'"
          :aria-pressed="numerosCompletos"
          @click="numerosCompletos = !numerosCompletos"
        >
          <span class="hidden sm:inline">{{ numerosCompletos ? 'Abreviar' : 'Completo' }}</span>
        </UButton>
        <!-- Toggle mostrar rubros ocultos (solo en edición y si hay ocultos) -->
        <UButton
          v-if="presupuesto && modoEdicion && (rubrosOcultosCount > 0 || mostrarOcultos)"
          :icon="mostrarOcultos ? 'i-heroicons-eye-slash' : 'i-heroicons-eye'"
          color="gray"
          variant="outline"
          size="sm"
          :aria-pressed="mostrarOcultos"
          @click="mostrarOcultos = !mostrarOcultos"
        >
          <span class="hidden sm:inline">{{ mostrarOcultos ? 'Ocultar ocultos' : `Ver ocultos (${rubrosOcultosCount})` }}</span>
        </UButton>
        <!-- Toggle modo edición -->
        <UButton
          v-if="presupuesto"
          :icon="modoEdicion ? 'i-heroicons-eye' : 'i-heroicons-pencil-square'"
          :color="modoEdicion ? 'amber' : 'gray'"
          :variant="modoEdicion ? 'solid' : 'outline'"
          size="sm"
          @click="modoEdicion = !modoEdicion"
        >
          <span class="hidden sm:inline">{{ modoEdicion ? 'Viendo presupuesto' : 'Editar presupuesto' }}</span>
          <span class="sm:hidden">{{ modoEdicion ? 'Ver' : 'Editar' }}</span>
        </UButton>
      </div>
    </div>

    <!-- Leyenda del modo activo -->
    <UAlert
      v-if="modoEdicion"
      color="amber"
      icon="i-heroicons-pencil-square"
      description="Modo edición: haz clic en cualquier celda para cambiar el monto presupuestado. Puedes agregar o eliminar rubros en cada categoría."
    />

    <!-- Banner de cambios sin guardar -->
    <UAlert
      v-if="modoEdicion && cambiosSinGuardar"
      color="orange"
      icon="i-heroicons-exclamation-circle"
      title="Cambios sin guardar"
      description="Tienes cambios pendientes. Cada celda se guarda automáticamente al confirmar o al hacer clic fuera. Si ves este mensaje, verifica que todos los valores se guardaron correctamente."
    />

    <div v-if="loading" class="space-y-4">
      <UCard v-for="i in 3" :key="i">
        <SkeletonTabla :filas="4" :anchos="['30%', '12%', '12%', '12%', '12%', '12%', '12%']" label="Cargando categoría del presupuesto" />
      </UCard>
    </div>

    <UAlert v-else-if="error" color="red" :description="error" />

    <template v-else-if="presupuesto">
      <!-- Resumen de estados por mes (solo en modo visualización) -->
      <UCard v-if="!modoEdicion && resumen">
        <template #header>
          <h2 class="text-sm font-semibold text-gray-700 dark:text-gray-300">Estado por mes</h2>
        </template>
        <div class="flex flex-wrap gap-2">
          <button
            v-for="mes in resumen.meses"
            :key="mes.mes"
            class="flex flex-col items-center p-2 rounded-lg min-w-[56px] transition-colors"
            :class="[
              mes.estado === 'SUPERAVIT' ? 'bg-green-50 dark:bg-green-900/20' : 'bg-red-50 dark:bg-red-900/20',
              mesSeleccionado === mes.mes ? 'ring-2 ring-primary-400' : ''
            ]"
            :aria-pressed="mesSeleccionado === mes.mes"
            :aria-label="`${MESES_CORTOS[mes.mes - 1]}: ${mes.estado === 'SUPERAVIT' ? 'Superávit' : mes.estado === 'DEFICIT' ? 'Déficit' : 'Equilibrio'}${mesesCerrados.has(mes.mes) ? ' (cerrado)' : ''}`"
            @click="mesSeleccionado = mesSeleccionado === mes.mes ? null : mes.mes"
          >
            <span class="text-xs text-gray-500 dark:text-gray-400 flex items-center gap-0.5" aria-hidden="true">
              {{ MESES_CORTOS[mes.mes - 1] }}
              <UIcon v-if="mesesCerrados.has(mes.mes)" name="i-heroicons-lock-closed" class="w-3 h-3 text-violet-500" />
            </span>
            <EstadoBadge :estado="mes.estado" class="mt-1" aria-hidden="true" />
          </button>
        </div>
      </UCard>

      <!-- Balance del presupuesto (lo planeado) -->
      <UCard v-if="presupuesto">
        <template #header>
          <div class="flex items-center justify-between gap-2">
            <h2 class="text-sm font-semibold text-gray-700 dark:text-gray-300">
              Balance del presupuesto
              <span class="font-normal text-gray-400">· {{ mesSeleccionado ? MESES_CORTOS[mesSeleccionado - 1] : 'todo el año' }}</span>
            </h2>
            <UBadge :color="balance.saldo >= 0 ? 'green' : 'red'" variant="subtle">
              {{ balance.saldo >= 0 ? 'Superávit' : 'Déficit' }} {{ fmtCorto(Math.abs(balance.saldo)) }}
            </UBadge>
          </div>
        </template>

        <!-- Totales -->
        <div class="grid grid-cols-2 sm:grid-cols-4 gap-2 mb-4">
          <div class="rounded-lg p-2 text-center bg-green-50 dark:bg-green-900/20">
            <p class="text-[11px] text-gray-500 dark:text-gray-400">Ingresos</p>
            <p class="text-sm font-bold text-green-600 dark:text-green-400">{{ fmtCorto(balance.ing) }}</p>
          </div>
          <div class="rounded-lg p-2 text-center bg-blue-50 dark:bg-blue-900/20">
            <p class="text-[11px] text-gray-500 dark:text-gray-400">− Ahorros</p>
            <p class="text-sm font-bold text-blue-600 dark:text-blue-400">{{ fmtCorto(balance.aho) }}</p>
          </div>
          <div class="rounded-lg p-2 text-center bg-amber-50 dark:bg-amber-900/20">
            <p class="text-[11px] text-gray-500 dark:text-gray-400">− Gastos</p>
            <p class="text-sm font-bold text-amber-600 dark:text-amber-400">{{ fmtCorto(balance.gas) }}</p>
          </div>
          <div class="rounded-lg p-2 text-center" :class="balance.saldo >= 0 ? 'bg-green-50 dark:bg-green-900/20' : 'bg-red-50 dark:bg-red-900/20'">
            <p class="text-[11px] text-gray-500 dark:text-gray-400">= Saldo</p>
            <p class="text-sm font-bold" :class="balance.saldo >= 0 ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'">{{ fmtCorto(balance.saldo) }}</p>
          </div>
        </div>

        <!-- Saldo por mes (para ubicar el déficit) -->
        <div class="mb-4">
          <p class="text-[11px] text-gray-500 dark:text-gray-400 mb-1">Saldo por mes (según lo presupuestado) — tocá un mes para enfocarlo</p>
          <div class="flex flex-wrap gap-1">
            <button
              v-for="m in balance.meses"
              :key="m.mes"
              class="flex flex-col items-center px-1.5 py-1 rounded min-w-[46px] transition-colors"
              :class="[
                m.saldo < 0 ? 'bg-red-50 dark:bg-red-900/20' : 'bg-green-50 dark:bg-green-900/20',
                mesSeleccionado === m.mes ? 'ring-2 ring-primary-400' : ''
              ]"
              :aria-label="`${MESES_CORTOS[m.mes - 1]}: saldo ${m.saldo}`"
              @click="mesSeleccionado = mesSeleccionado === m.mes ? null : m.mes"
            >
              <span class="text-[10px] text-gray-500 dark:text-gray-400">{{ MESES_CORTOS[m.mes - 1] }}</span>
              <span class="text-[10px] font-semibold" :class="m.saldo < 0 ? 'text-red-600 dark:text-red-400' : 'text-green-600 dark:text-green-400'">{{ fmtCorto(m.saldo) }}</span>
            </button>
          </div>
        </div>

        <!-- Gastos por categoría (para saber qué ajustar) -->
        <div v-if="gastosCats.length">
          <p class="text-[11px] text-gray-500 dark:text-gray-400 mb-1">Gastos por categoría</p>
          <div class="space-y-1.5">
            <div v-for="c in gastosCats" :key="c.nombre" class="flex items-center gap-2 text-xs">
              <span class="w-24 sm:w-32 truncate text-gray-700 dark:text-gray-300">{{ CATEGORIA_LABELS[c.nombre] ?? c.nombre }}</span>
              <div class="flex-1 h-2 bg-gray-100 dark:bg-gray-800 rounded-full overflow-hidden">
                <div class="h-full bg-amber-400 dark:bg-amber-500 rounded-full" :style="{ width: (balance.gas > 0 ? (c.total / balance.gas * 100) : 0) + '%' }" />
              </div>
              <span class="w-14 text-right font-medium text-gray-700 dark:text-gray-300">{{ fmtCorto(c.total) }}</span>
              <span class="w-9 text-right text-gray-400">{{ balance.gas > 0 ? Math.round(c.total / balance.gas * 100) : 0 }}%</span>
            </div>
          </div>
        </div>
      </UCard>

      <!-- Tabla de categorías -->
      <div v-for="cat in categoriasVisibles" :key="cat.id">
        <UCard>
          <template #header>
            <div class="flex items-center justify-between gap-2 w-full">
              <!-- Renombrando -->
              <div v-if="renombrandoCat === cat.id" class="flex items-center gap-2 flex-1">
                <UInput v-model="nombreCatEdit" size="xs" class="flex-1" autofocus @keydown="onKeydownRenombrar($event, cat.id)" @click.stop />
                <UButton size="2xs" :loading="guardandoCat" @click.stop="confirmarRenombrar(cat.id)">Guardar</UButton>
                <UButton size="2xs" variant="ghost" color="gray" @click.stop="renombrandoCat = null">Cancelar</UButton>
              </div>
              <!-- Normal -->
              <template v-else>
                <button
                  class="flex items-center gap-2 text-left min-w-0 flex-1"
                  :aria-expanded="abiertos.has(cat.id)"
                  :aria-controls="`cat-table-${cat.id}`"
                  @click="toggle(cat.id)"
                >
                  <h3 class="text-sm font-bold text-gray-800 dark:text-gray-200 uppercase tracking-wide truncate">
                    {{ CATEGORIA_LABELS[cat.nombre] ?? cat.nombre }}
                  </h3>
                  <UIcon :name="abiertos.has(cat.id) ? 'i-heroicons-chevron-up' : 'i-heroicons-chevron-down'" class="w-4 h-4 text-gray-400 shrink-0" aria-hidden="true" />
                </button>
                <UButton
                  v-if="modoEdicion"
                  size="2xs"
                  variant="ghost"
                  color="gray"
                  icon="i-heroicons-pencil"
                  :aria-label="`Renombrar categoría ${CATEGORIA_LABELS[cat.nombre] ?? cat.nombre}`"
                  @click.stop="iniciarRenombrar(cat)"
                />
                <UButton
                  v-if="modoEdicion"
                  size="2xs"
                  variant="ghost"
                  color="red"
                  icon="i-heroicons-trash"
                  :aria-label="`Borrar categoría ${CATEGORIA_LABELS[cat.nombre] ?? cat.nombre}`"
                  @click.stop="borrarCategoria(cat)"
                />
              </template>
            </div>
          </template>

          <div v-if="abiertos.has(cat.id)" :id="`cat-table-${cat.id}`" class="overflow-x-auto">
            <table class="w-full text-xs">
              <thead>
                <tr class="border-b border-gray-200 dark:border-gray-700">
                  <th scope="col" class="text-left py-2 pr-4 font-medium text-gray-600 dark:text-gray-400 min-w-[160px]">Rubro</th>
                  <th
                    v-for="m in mesesVisibles"
                    :key="m"
                    scope="col"
                    class="text-right py-2 px-1 font-medium min-w-[68px]"
                    :class="modoEdicion ? 'text-amber-600 dark:text-amber-400' : 'text-gray-600 dark:text-gray-400'"
                  >
                    {{ MESES_CORTOS[m - 1] }}
                  </th>
                  <th scope="col" class="text-right py-2 px-1 font-medium text-gray-500 dark:text-gray-500 min-w-[68px] border-l border-gray-200 dark:border-gray-700">
                    Total año
                  </th>
                  <th v-if="modoEdicion" scope="col" class="w-8"><span class="sr-only">Acciones</span></th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="rub in cat.rubros"
                  :key="rub.id"
                  class="group border-b border-gray-100 dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800/50"
                  :class="rub.oculto ? 'opacity-50' : ''"
                >
                  <td class="py-1.5 pr-4 text-gray-700 dark:text-gray-300 font-medium">
                    <div v-if="renombrandoRubro === rub.id" class="flex items-center gap-1">
                      <UInput v-model="nombreRubroEdit" size="2xs" class="flex-1" autofocus @keydown="onKeydownRenombrarRubro($event, rub.id)" />
                      <UButton size="2xs" :loading="guardandoRubroNombre" @click="confirmarRenombrarRubro(rub.id)">OK</UButton>
                      <UButton size="2xs" variant="ghost" color="gray" @click="renombrandoRubro = null">✕</UButton>
                    </div>
                    <div v-else class="flex items-center gap-1">
                      <span>{{ rub.nombre }}</span>
                      <UBadge v-if="rub.oculto" color="gray" variant="subtle" size="xs" class="ml-1">oculto</UBadge>
                      <button
                        v-if="modoEdicion"
                        class="text-gray-300 hover:text-primary-500 transition-colors ml-0.5"
                        :aria-label="`Renombrar rubro ${rub.nombre}`"
                        @click="iniciarRenombrarRubro(rub)"
                      >
                        <UIcon name="i-heroicons-pencil" class="w-3 h-3" aria-hidden="true" />
                      </button>
                    </div>
                  </td>
                  <td v-for="mes in mesesVisibles" :key="mes" class="py-1.5 px-1 text-right">
                    <CeldaValor
                      :rubro-id="rub.id"
                      :mes="mes"
                      :valor="getValor(rub, mes)"
                      :moneda="presupuesto!.moneda"
                      :modo="modoEdicion ? 'presupuesto' : 'ejecucion'"
                      :compacto="!numerosCompletos"
                      :mostrar-barra="!modoEdicion && mes === mesActual"
                      :permitir-propagar="modoEdicion && mesesVisibles.length > 1"
                      @actualizar="modoEdicion
                        ? actualizarPresupuestado(rub.id, mes, $event, rub)
                        : actualizarEjecucion(rub.id, mes, $event)"
                      @propagar="propagarPresupuestado(rub.id, mes, $event, rub)"
                    />
                  </td>
                  <!-- Total anual del rubro -->
                  <td class="py-1.5 px-1 text-right border-l border-gray-200 dark:border-gray-700">
                    <span class="text-xs font-semibold text-gray-600 dark:text-gray-400">
                      {{ fmtCorto(totalRubro(rub)) }}
                    </span>
                  </td>
                  <!-- Acciones del rubro -->
                  <td v-if="modoEdicion" class="py-1.5 pl-1">
                    <div class="flex items-center gap-1.5">
                      <button
                        class="text-gray-300 hover:text-primary-500 transition-colors"
                        :aria-label="rub.oculto ? `Mostrar rubro ${rub.nombre}` : `Ocultar rubro ${rub.nombre}`"
                        @click="toggleOculto(rub)"
                      >
                        <UIcon :name="rub.oculto ? 'i-heroicons-eye' : 'i-heroicons-eye-slash'" class="w-3.5 h-3.5" aria-hidden="true" />
                      </button>
                      <button
                        class="text-gray-300 hover:text-red-500 transition-colors"
                        :aria-label="`Eliminar rubro ${rub.nombre}`"
                        @click="eliminarRubro(rub.id, cat.id)"
                      >
                        <UIcon name="i-heroicons-x-mark" class="w-3.5 h-3.5" aria-hidden="true" />
                      </button>
                    </div>
                  </td>
                </tr>
                <!-- Fila total categoría -->
                <tr class="border-t-2 border-gray-300 dark:border-gray-600 bg-gray-50 dark:bg-gray-800/30">
                  <td class="py-1.5 pr-4 text-xs font-bold text-gray-700 dark:text-gray-300 uppercase tracking-wide">Total</td>
                  <td v-for="mes in mesesVisibles" :key="mes" class="py-1.5 px-1 text-right">
                    <span class="text-xs font-bold text-gray-700 dark:text-gray-300">
                      {{ fmtCorto(totalCategoriaMes(cat, mes)) }}
                    </span>
                  </td>
                  <td class="py-1.5 px-1 text-right border-l border-gray-200 dark:border-gray-700">
                    <span class="text-xs font-bold text-gray-700 dark:text-gray-300">
                      {{ fmtCorto(totalCategoriaAnual(cat)) }}
                    </span>
                  </td>
                  <td v-if="modoEdicion" />
                </tr>
                <!-- Fila agregar rubro -->
                <tr v-if="modoEdicion">
                  <td :colspan="mesesVisibles.length + 2" class="py-2">
                    <div v-if="agregandoRubro === cat.id" class="flex items-center gap-2">
                      <UInput
                        v-model="nuevoRubroNombre"
                        size="xs"
                        placeholder="Nombre del rubro..."
                        class="flex-1"
                        @keydown="onKeydownNuevoRubro($event, cat.id)"
                      />
                      <UButton size="xs" @click="confirmarRubro(cat.id)">Agregar</UButton>
                      <UButton size="xs" variant="ghost" color="gray" @click="agregandoRubro = null">Cancelar</UButton>
                    </div>
                    <button
                      v-else
                      class="text-xs text-primary-500 hover:text-primary-700 flex items-center gap-1"
                      @click="iniciarAgregarRubro(cat.id)"
                    >
                      <UIcon name="i-heroicons-plus" class="w-3.5 h-3.5" />
                      Agregar rubro
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </UCard>
      </div>

      <!-- Agregar categoría (solo modo edición) -->
      <UCard v-if="modoEdicion">
        <div v-if="agregandoCategoria" class="flex flex-wrap items-end gap-2">
          <UFormGroup label="Nombre de la categoría" class="flex-1 min-w-[180px]">
            <UInput v-model="nuevaCategoria.nombre" size="sm" placeholder="Ej. Bebé" class="w-full" @keydown.enter="confirmarCategoria" />
          </UFormGroup>
          <UFormGroup label="Tipo">
            <USelect
              v-model="nuevaCategoria.tipo"
              size="sm"
              :options="[{ label: 'Gasto', value: 'GASTO' }, { label: 'Ingreso', value: 'INGRESO' }, { label: 'Ahorro', value: 'AHORRO' }]"
              value-attribute="value"
              option-attribute="label"
            />
          </UFormGroup>
          <UButton size="sm" :loading="guardandoCat" :disabled="!nuevaCategoria.nombre.trim()" @click="confirmarCategoria">Agregar</UButton>
          <UButton size="sm" variant="ghost" color="gray" @click="agregandoCategoria = false">Cancelar</UButton>
        </div>
        <button
          v-else
          class="text-sm text-primary-500 hover:text-primary-700 flex items-center gap-1"
          @click="iniciarAgregarCategoria"
        >
          <UIcon name="i-heroicons-plus-circle" class="w-4 h-4" />
          Agregar categoría
        </button>
      </UCard>

      <!-- Donut distribución de gastos -->
      <UCard v-if="!modoEdicion && mesSeleccionado && presupuesto">
        <template #header>
          <h2 class="text-sm font-semibold text-gray-700 dark:text-gray-300">
            Distribución de gastos — {{ MESES_CORTOS[mesSeleccionado - 1] }}
          </h2>
        </template>
        <div class="h-64 relative">
          <DonutCategorias
            :categorias="presupuesto.categorias"
            :mes="mesSeleccionado"
            :moneda="presupuesto.moneda"
          />
        </div>
      </UCard>

      <!-- Tabla de movimientos -->
      <UCard v-if="!modoEdicion">
        <template #header>
          <div class="space-y-2">
            <div class="flex items-center justify-between gap-2">
              <h2 class="text-sm font-semibold text-gray-700 dark:text-gray-300">
                Movimientos registrados
                <span v-if="mesSeleccionado" class="ml-1 font-normal text-gray-500">— {{ MESES_CORTOS[mesSeleccionado - 1] }}</span>
              </h2>
              <div class="flex items-center gap-2">
                <UBadge v-if="movimientosPaginados" color="gray" variant="subtle">{{ movimientosPaginados.total }}</UBadge>
                <UButton
                  v-if="mesSeleccionado"
                  icon="i-heroicons-arrow-path"
                  color="violet"
                  variant="ghost"
                  size="xs"
                  :loading="aplicandoRecurrentes"
                  aria-label="Aplicar movimientos recurrentes del mes anterior"
                  @click="aplicarRecurrentes"
                >Recurrentes</UButton>
                <UButton
                  icon="i-heroicons-arrow-down-tray"
                  color="gray"
                  variant="ghost"
                  size="xs"
                  :aria-label="`Exportar movimientos a CSV`"
                  @click="exportarCSV"
                >CSV</UButton>
              </div>
            </div>
            <UInput
              v-model="busqueda"
              icon="i-heroicons-magnifying-glass"
              placeholder="Buscar por descripción..."
              size="sm"
              :loading="loadingMovimientos"
            />
          </div>
        </template>

        <div v-if="loadingMovimientos" class="flex justify-center py-6" role="status" aria-label="Cargando movimientos">
          <UIcon name="i-heroicons-arrow-path" class="w-5 h-5 animate-spin text-gray-400" aria-hidden="true" />
        </div>
        <p v-else-if="!movimientosPaginados?.items.length" class="text-sm text-gray-400 text-center py-6">
          No hay movimientos{{ mesSeleccionado ? ' para este mes' : '' }}{{ busqueda ? ' con esa descripción' : '. Usa "Agregar gasto / ingreso" para registrar uno.' }}
        </p>
        <div v-else class="overflow-x-auto">
          <table class="w-full text-xs">
            <thead>
              <tr class="border-b border-gray-200 dark:border-gray-700">
                <th scope="col" class="text-left py-2 pr-3 font-medium text-gray-500">Fecha</th>
                <th scope="col" class="text-left py-2 pr-3 font-medium text-gray-500">Tipo</th>
                <th scope="col" class="text-left py-2 pr-3 font-medium text-gray-500 hidden sm:table-cell">Categoría</th>
                <th scope="col" class="text-left py-2 pr-3 font-medium text-gray-500 hidden sm:table-cell">Rubro</th>
                <th scope="col" class="text-left py-2 pr-3 font-medium text-gray-500">Descripción</th>
                <th scope="col" class="text-left py-2 pr-3 font-medium text-gray-500 hidden md:table-cell">Recurrencia</th>
                <th scope="col" class="text-right py-2 font-medium text-gray-500">Monto</th>
                <th scope="col" class="w-8"><span class="sr-only">Acciones</span></th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="mov in movimientosPaginados!.items"
                :key="mov.id"
                class="group border-b border-gray-100 dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800/50"
              >
                <td class="py-2 pr-3 text-gray-600 dark:text-gray-400 whitespace-nowrap">{{ mov.fecha }}</td>
                <td class="py-2 pr-3">
                  <UBadge :color="mov.tipo === 'GASTO' ? 'red' : 'green'" variant="subtle" size="xs">
                    {{ mov.tipo === 'GASTO' ? 'Gasto' : 'Ingreso' }}
                  </UBadge>
                </td>
                <td class="py-2 pr-3 text-gray-700 dark:text-gray-300 hidden sm:table-cell">{{ nombreCategoria(mov.rubro_id) }}</td>
                <td class="py-2 pr-3 text-gray-700 dark:text-gray-300 hidden sm:table-cell">{{ nombreRubro(mov.rubro_id) }}</td>
                <td class="py-2 pr-3 text-gray-500 dark:text-gray-400">
                  <span>{{ mov.descripcion ?? '—' }}</span>
                  <UBadge v-if="mov.cubierto_por_ahorro" color="amber" variant="subtle" size="xs" class="ml-1">
                    Cubierto por ahorro
                  </UBadge>
                  <UBadge v-else-if="mov.bolsillo_id" color="green" variant="subtle" size="xs" class="ml-1">
                    Depósito a ahorro
                  </UBadge>
                </td>
                <td class="py-2 pr-3 hidden md:table-cell">
                  <UBadge v-if="mov.frecuencia_recurrencia" color="violet" variant="subtle" size="xs">
                    {{ frecuenciaLabel(mov.frecuencia_recurrencia) }}
                  </UBadge>
                  <span v-else class="text-gray-300 dark:text-gray-600">—</span>
                </td>
                <td class="py-2 text-right font-medium" :class="mov.tipo === 'GASTO' ? 'text-red-600 dark:text-red-400' : 'text-green-600 dark:text-green-400'">
                  {{ fmtMonto(mov.monto, mov.moneda) }}
                </td>
                <td class="py-2 pl-2 whitespace-nowrap">
                  <div class="flex items-center gap-2">
                    <button
                      class="text-gray-400 hover:text-primary-500 transition-colors"
                      :aria-label="`Editar movimiento del ${mov.fecha}`"
                      @click="editarMovimiento(mov)"
                    >
                      <UIcon name="i-heroicons-pencil" class="w-3.5 h-3.5" aria-hidden="true" />
                    </button>
                    <button
                      class="text-gray-400 hover:text-red-500 transition-colors"
                      :aria-label="`Eliminar movimiento del ${mov.fecha}`"
                      @click="eliminarMovimiento(mov)"
                    >
                      <UIcon name="i-heroicons-trash" class="w-3.5 h-3.5" aria-hidden="true" />
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div v-if="movimientosPaginados && movimientosPaginados.total_paginas > 1" class="flex justify-center pt-4">
          <UPagination v-model="paginaMovimientos" :total="movimientosPaginados.total_paginas" :ui="{ wrapper: 'flex gap-1' }" />
        </div>
      </UCard>
    </template>

    <!-- Modal crear transacción -->
    <ModalTransaccion
      v-if="presupuesto"
      v-model="modalAbierto"
      :categorias="presupuesto.categorias"
      :moneda="presupuesto.moneda"
      :mes-actual="mesActual"
      :recurrencias-custom="recurrenciasCustom"
      @creado="onMovimientoCreado"
    />

    <!-- Modal editar transacción -->
    <ModalEditarMovimiento
      v-if="presupuesto"
      v-model="modalEdicionAbierto"
      :movimiento="movimientoEditando"
      :moneda="presupuesto.moneda"
      :recurrencias-custom="recurrenciasCustom"
      @actualizado="onMovimientoActualizado"
    />

    <!-- Modal depositar a ahorro -->
    <ModalDepositoAhorro
      v-if="presupuesto"
      v-model="modalDepositoAbierto"
      :categorias="presupuesto.categorias"
      :bolsillos="bolsillos"
      :moneda="presupuesto.moneda"
      :mes-actual="mesActual"
      @creado="onMovimientoAhorroCreado"
    />

    <!-- Modal pagar desde ahorro -->
    <ModalPagoDesdeAhorro
      v-if="presupuesto"
      v-model="modalPagoAbierto"
      :categorias="presupuesto.categorias"
      :bolsillos="bolsillos"
      :moneda="presupuesto.moneda"
      :mes-actual="mesActual"
      @creado="onMovimientoAhorroCreado"
    />

    <!-- Modal cierre de mes -->
    <ModalCierreMes
      v-if="presupuesto"
      v-model="modalCierreAbierto"
      :cliente-id="clienteIdActual"
      :anio="anio"
      :mes="mesSeleccionado ?? mesActual"
      :moneda="presupuesto.moneda"
      :categorias="presupuesto.categorias"
      :bolsillos="bolsillos"
      @aplicado="onCierreAplicado"
      @deposito="onMovimientoAhorroCreado"
    />
  </div>
</template>

<script setup lang="ts">
import type { Bolsillo, Categoria, Moneda, MovimientoPresupuesto, MovimientosPaginados, Presupuesto, RecurrenciaCustom, ResumenAnual, Rubro, TipoCategoria, ValorMensual } from '~/types/api'

const route = useRoute()
const anio = Number(route.params.anio)
const { get, patch, post, del } = useApi()
const { resolver: resolverClienteId } = useClienteId()
const { confirmEliminar } = useConfirm()

const MESES_CORTOS = useMeses().MESES_CORTOS
const CATEGORIA_LABELS = useCategoriaLabels()

const mesActual = new Date().getMonth() + 1

const loading = ref(true)
const error = ref<string | null>(null)
const presupuesto = ref<Presupuesto | null>(null)
const resumen = ref<ResumenAnual | null>(null)
const abiertos = ref(new Set<number>())
const modoEdicion = ref(false)
// Mostrar rubros ocultos (solo relevante en modo edición para gestionarlos)
const mostrarOcultos = ref(false)
const numerosCompletos = ref(
  import.meta.client ? localStorage.getItem('presupuesto:numerosCompletos') === 'true' : false
)
watch(numerosCompletos, v => {
  if (import.meta.client) localStorage.setItem('presupuesto:numerosCompletos', String(v))
})
const cambiosSinGuardar = ref(false)
const modalAbierto = ref(false)
const modalDepositoAbierto = ref(false)
const modalPagoAbierto = ref(false)
const bolsillos = ref<Bolsillo[]>([])
const modalEdicionAbierto = ref(false)
const modalCierreAbierto = ref(false)
const movimientoEditando = ref<MovimientoPresupuesto | null>(null)
const mesSeleccionado = ref<number | null>(null)

// Meses de este año que ya tienen un cierre registrado.
const mesesCerrados = ref(new Set<number>())

async function cargarCierres() {
  if (!clienteIdActual) return
  try {
    const hist = await get<Array<{ anio: number; mes: number }>>(`/cierre/${clienteIdActual}/historial`)
    mesesCerrados.value = new Set(hist.filter(c => c.anio === anio).map(c => c.mes))
  } catch { /* sin historial disponible */ }
}

// Movimientos con paginación y búsqueda
const movimientosPaginados = ref<MovimientosPaginados | null>(null)
const loadingMovimientos = ref(false)
const busqueda = ref('')
const paginaMovimientos = ref(1)
let clienteIdActual = 0

// Estado para agregar rubros
const agregandoRubro = ref<number | null>(null)
const nuevoRubroNombre = ref('')

// Recurrencias custom del usuario (para los modales)
const recurrenciasCustom = ref<RecurrenciaCustom[]>([])

// ── Totales ──────────────────────────────────────────────────────────────────

function totalRubro(rub: Rubro): number {
  return rub.valores.reduce((sum, v) =>
    sum + (modoEdicion.value ? (v.presupuestado ?? 0) : (v.ejecutado ?? 0)), 0)
}

function totalCategoriaMes(cat: { rubros: Rubro[] }, mes: number): number {
  return cat.rubros.reduce((sum, r) => {
    const v = getValor(r, mes)
    return sum + (modoEdicion.value ? (v?.presupuestado ?? 0) : (v?.ejecutado ?? 0))
  }, 0)
}

function totalCategoriaAnual(cat: { rubros: Rubro[] }): number {
  return cat.rubros.reduce((sum, r) => sum + totalRubro(r), 0)
}

function fmtCorto(v: number): string {
  if (v === 0) return '—'
  if (numerosCompletos.value) {
    const moneda = presupuesto.value?.moneda
    return moneda === 'CRC'
      ? v.toLocaleString('es-CR', { minimumFractionDigits: 0, maximumFractionDigits: 0 })
      : v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
  }
  if (v >= 1_000_000) return (v / 1_000_000).toFixed(1) + 'M'
  if (v >= 1_000) return (v / 1_000).toFixed(0) + 'k'
  return v.toFixed(0)
}

// ── Recurrentes ───────────────────────────────────────────────────────────────

const aplicandoRecurrentes = ref(false)
const toast = useToast()

async function aplicarRecurrentes() {
  if (!clienteIdActual || !mesSeleccionado.value) return
  aplicandoRecurrentes.value = true
  try {
    const res = await post<{ creados: number }>(
      `/presupuesto/${clienteIdActual}/${anio}/${mesSeleccionado.value}/aplicar-recurrentes`, {}
    )
    if (res.creados > 0) {
      toast.add({ title: `${res.creados} movimiento${res.creados > 1 ? 's' : ''} recurrente${res.creados > 1 ? 's' : ''} aplicado${res.creados > 1 ? 's' : ''}`, color: 'green', icon: 'i-heroicons-check-circle' })
      await cargarMovimientos()
    } else {
      toast.add({ title: 'Sin recurrentes pendientes', description: 'No hay movimientos recurrentes del mes anterior para aplicar.', color: 'blue', icon: 'i-heroicons-information-circle' })
    }
  } catch {
    toast.add({ title: 'Error al aplicar recurrentes', color: 'red', icon: 'i-heroicons-exclamation-triangle' })
  } finally {
    aplicandoRecurrentes.value = false
  }
}

function toggle(id: number) {
  if (abiertos.value.has(id)) abiertos.value.delete(id)
  else abiertos.value.add(id)
}

function getValor(rub: Rubro, mes: number): ValorMensual | null {
  return rub.valores.find(v => v.mes === mes) ?? null
}

// Categorías con sus rubros filtrados: los ocultos se sacan de la vista activa
// (y de los totales), salvo que se active "Mostrar ocultos" en modo edición.
const categoriasVisibles = computed(() => {
  const cats = presupuesto.value?.categorias ?? []
  if (mostrarOcultos.value) return cats
  return cats.map(c => ({ ...c, rubros: c.rubros.filter(r => !r.oculto) }))
})

const rubrosOcultosCount = computed(() =>
  (presupuesto.value?.categorias ?? []).reduce((n, c) => n + c.rubros.filter(r => r.oculto).length, 0)
)

async function toggleOculto(rub: Rubro) {
  const nuevo = !rub.oculto
  try {
    await patch(`/presupuesto/rubro/${rub.id}/visibilidad`, { oculto: nuevo })
    rub.oculto = nuevo
    toast.add({
      title: nuevo ? `"${rub.nombre}" ocultado` : `"${rub.nombre}" visible de nuevo`,
      description: nuevo ? 'Se conserva el histórico; no aparece en la vista activa.' : undefined,
      color: nuevo ? 'gray' : 'green',
      icon: nuevo ? 'i-heroicons-eye-slash' : 'i-heroicons-eye',
    })
  } catch (e: unknown) {
    toast.add({ title: 'Error al cambiar la visibilidad', description: e instanceof Error ? e.message : undefined, color: 'red', icon: 'i-heroicons-exclamation-triangle' })
  }
}

// Helpers para la tabla de movimientos
function nombreRubro(rubroId: number): string {
  for (const cat of presupuesto.value?.categorias ?? []) {
    const r = cat.rubros.find(r => r.id === rubroId)
    if (r) return r.nombre
  }
  return '—'
}

function nombreCategoria(rubroId: number): string {
  for (const cat of presupuesto.value?.categorias ?? []) {
    if (cat.rubros.some(r => r.id === rubroId)) {
      return CATEGORIA_LABELS[cat.nombre] ?? cat.nombre
    }
  }
  return '—'
}

const FRECUENCIA_LABELS: Record<string, string> = {
  QUINCENAL: 'Quincenal', BISEMANAL: 'Bisemanal', MENSUAL: 'Mensual',
  TRIMESTRAL: 'Trimestral', SEMESTRAL: 'Semestral', ANUAL: 'Anual',
}
function frecuenciaLabel(f: string): string {
  return FRECUENCIA_LABELS[f] ?? f
}

function fmtMonto(v: number, monedaMov?: Moneda | null): string {
  // Cada movimiento puede tener su propia moneda; null = la del presupuesto.
  const moneda = monedaMov ?? presupuesto.value?.moneda
  if (moneda === 'CRC') return `₡${v.toLocaleString('es-CR', { minimumFractionDigits: 0, maximumFractionDigits: 0 })}`
  return `$${v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
}

const mesesVisibles = computed(() =>
  mesSeleccionado.value ? [mesSeleccionado.value] : Array.from({ length: 12 }, (_, i) => i + 1)
)

// Balance del presupuesto PLANEADO (solo presupuestado, sin ejecutado), para
// ver de dónde sale el déficit y los totales por categoría y poder ajustarlo.
// El titular y el desglose respetan el mes seleccionado; la tira de meses es anual.
const balance = computed(() => {
  const cats = presupuesto.value?.categorias ?? []
  const visibles = new Set(mesesVisibles.value)
  const porMes = Array.from({ length: 12 }, () => ({ ing: 0, aho: 0, gas: 0 }))
  let ing = 0, aho = 0, gas = 0
  const catTotales: { nombre: string; tipo: string; total: number }[] = []

  for (const cat of cats) {
    let tot = 0
    for (const r of cat.rubros) {
      if (r.oculto) continue
      for (const v of r.valores) {
        const amt = v.presupuestado ?? 0
        if (!amt) continue
        const pm = porMes[v.mes - 1]
        if (!pm) continue
        if (cat.tipo === 'INGRESO') pm.ing += amt
        else if (cat.tipo === 'AHORRO') pm.aho += amt
        else pm.gas += amt
        if (visibles.has(v.mes)) {
          tot += amt
          if (cat.tipo === 'INGRESO') ing += amt
          else if (cat.tipo === 'AHORRO') aho += amt
          else gas += amt
        }
      }
    }
    if (tot > 0) catTotales.push({ nombre: cat.nombre, tipo: cat.tipo, total: tot })
  }

  catTotales.sort((a, b) => b.total - a.total)
  const meses = porMes.map((m, i) => ({ mes: i + 1, saldo: m.ing - m.aho - m.gas }))
  return { ing, aho, gas, saldo: ing - aho - gas, cats: catTotales, meses }
})

const gastosCats = computed(() => balance.value.cats.filter(c => c.tipo === 'GASTO'))

async function cargarMovimientos() {
  if (!clienteIdActual) return
  loadingMovimientos.value = true
  try {
    const params = new URLSearchParams()
    if (mesSeleccionado.value) params.set('mes', String(mesSeleccionado.value))
    if (busqueda.value.trim()) params.set('search', busqueda.value.trim())
    params.set('pagina', String(paginaMovimientos.value))
    movimientosPaginados.value = await get<MovimientosPaginados>(
      `/presupuesto/${clienteIdActual}/${anio}/movimientos?${params}`
    )
  } finally {
    loadingMovimientos.value = false
  }
}

// Refresca el ejecutado (y el resumen) desde el backend. Es la fuente de verdad:
// el ejecutado puede involucrar conversión de monedas, así que no lo calculamos
// en el cliente sumando montos (que podrían estar en monedas distintas).
async function refrescarEjecutado() {
  if (!clienteIdActual) return
  try {
    const [p, r] = await Promise.all([
      get<Presupuesto>(`/presupuesto/${clienteIdActual}/${anio}`),
      get<ResumenAnual>(`/presupuesto/${clienteIdActual}/${anio}/resumen`),
    ])
    presupuesto.value = p
    resumen.value = r
  } catch { /* mantener estado actual ante un fallo de red */ }
}

function editarMovimiento(mov: MovimientoPresupuesto) {
  movimientoEditando.value = mov
  modalEdicionAbierto.value = true
}

watch(modalEdicionAbierto, (v) => {
  if (!v) movimientoEditando.value = null
})

async function onMovimientoActualizado(actualizado: MovimientoPresupuesto) {
  const items = movimientosPaginados.value?.items
  if (items) {
    const idx = items.findIndex(m => m.id === actualizado.id)
    if (idx !== -1) items[idx] = actualizado
  }
  await refrescarEjecutado()
}

async function onMovimientoCreado(_mov: MovimientoPresupuesto & { categoria_id: number }) {
  paginaMovimientos.value = 1
  await cargarMovimientos()
  await refrescarEjecutado()
}

async function onCierreAplicado(_aplicados: number) {
  // Los ajustes modifican el presupuestado del mes siguiente (posiblemente del
  // mismo año en curso): refrescar para reflejarlos en la tabla y el candado.
  await Promise.all([refrescarEjecutado(), cargarCierres()])
}

async function onMovimientoAhorroCreado(_mov: MovimientoPresupuesto) {
  // Un depósito/pago afecta el presupuesto y el saldo de los bolsillos.
  paginaMovimientos.value = 1
  await Promise.all([cargarMovimientos(), refrescarEjecutado(), cargarBolsillos()])
}

async function cargarBolsillos() {
  if (!clienteIdActual) return
  try {
    bolsillos.value = await get<Bolsillo[]>(`/ahorros/${clienteIdActual}`)
  } catch { /* sin bolsillos disponibles */ }
}

async function eliminarMovimiento(mov: MovimientoPresupuesto) {
  const desc = mov.descripcion ? `"${mov.descripcion}"` : `del ${mov.fecha}`
  if (!await confirmEliminar(`el movimiento ${desc}`)) return
  await del(`/presupuesto/movimiento/${mov.id}`)
  await cargarMovimientos()
  await refrescarEjecutado()
}

async function exportarCSV() {
  const config = useRuntimeConfig()
  const token = useCookie<string | null>('ft_token')
  const params = new URLSearchParams()
  if (mesSeleccionado.value) params.set('mes', String(mesSeleccionado.value))
  const res = await fetch(
    `${config.public.apiBase}/presupuesto/${clienteIdActual}/${anio}/movimientos/csv?${params}`,
    { headers: token.value ? { Authorization: `Bearer ${token.value}` } : {} }
  )
  if (!res.ok) return
  const blob = await res.blob()
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `movimientos_${anio}${mesSeleccionado.value ? `_mes${mesSeleccionado.value}` : ''}.csv`
  a.click()
  URL.revokeObjectURL(url)
}

async function actualizarEjecucion(rubroId: number, mes: number, ejecutado: number | null) {
  cambiosSinGuardar.value = true
  try {
    await patch(`/presupuesto/ejecucion/${rubroId}/${mes}`, { ejecutado })
    const rub = presupuesto.value?.categorias.flatMap(c => c.rubros).find(r => r.id === rubroId)
    if (rub) {
      const val = rub.valores.find(v => v.mes === mes)
      if (val) val.ejecutado = ejecutado
      else rub.valores.push({ mes, presupuestado: null, ejecutado })
    }
  } finally {
    cambiosSinGuardar.value = false
  }
}

async function actualizarPresupuestado(rubroId: number, mes: number, presupuestado: number | null, rub: Rubro) {
  cambiosSinGuardar.value = true
  try {
    await patch(`/presupuesto/presupuestado/${rubroId}/${mes}`, { presupuestado })
    const val = rub.valores.find(v => v.mes === mes)
    if (val) val.presupuestado = presupuestado
    else rub.valores.push({ mes, presupuestado, ejecutado: null })
  } finally {
    cambiosSinGuardar.value = false
  }
}

// Propagar el mismo monto de `mes` hasta diciembre (botón → en la celda).
async function propagarPresupuestado(rubroId: number, mes: number, presupuestado: number | null, rub: Rubro) {
  cambiosSinGuardar.value = true
  try {
    await patch(`/presupuesto/presupuestado/${rubroId}/propagar/${mes}`, { presupuestado })
    for (let m = mes; m <= 12; m++) {
      const val = rub.valores.find(v => v.mes === m)
      if (val) val.presupuestado = presupuestado
      else rub.valores.push({ mes: m, presupuestado, ejecutado: null })
    }
    toast.add({ title: `Monto aplicado de ${MESES_CORTOS[mes - 1]} a Dic`, color: 'green', icon: 'i-heroicons-check-circle' })
  } catch (e: unknown) {
    toast.add({ title: 'No se pudo propagar', description: e instanceof Error ? e.message : undefined, color: 'red', icon: 'i-heroicons-exclamation-triangle' })
  } finally {
    cambiosSinGuardar.value = false
  }
}

// ── Renombrar rubro ─────────────────────────────────────────────────────────────
const renombrandoRubro = ref<number | null>(null)
const nombreRubroEdit = ref('')
const guardandoRubroNombre = ref(false)

function iniciarRenombrarRubro(rub: Rubro) {
  renombrandoRubro.value = rub.id
  nombreRubroEdit.value = rub.nombre
}

function onKeydownRenombrarRubro(e: KeyboardEvent, rubId: number) {
  if (e.key === 'Enter') confirmarRenombrarRubro(rubId)
  else if (e.key === 'Escape') renombrandoRubro.value = null
}

async function confirmarRenombrarRubro(rubId: number) {
  const nombre = nombreRubroEdit.value.trim()
  if (!nombre) return
  guardandoRubroNombre.value = true
  try {
    const actualizado = await patch<Rubro>(`/presupuesto/rubro/${rubId}`, { nombre })
    const rub = presupuesto.value?.categorias.flatMap(c => c.rubros).find(r => r.id === rubId)
    if (rub) rub.nombre = actualizado.nombre
    renombrandoRubro.value = null
  } catch (e: unknown) {
    toast.add({ title: 'No se pudo renombrar', description: e instanceof Error ? e.message : undefined, color: 'red', icon: 'i-heroicons-exclamation-triangle' })
  } finally {
    guardandoRubroNombre.value = false
  }
}

async function eliminarRubro(rubroId: number, catId: number) {
  const cat = presupuesto.value?.categorias.find(c => c.id === catId)
  const rub = cat?.rubros.find(r => r.id === rubroId)
  if (!await confirmEliminar(`el rubro "${rub?.nombre ?? 'este rubro'}"`)) return
  await del(`/presupuesto/rubro/${rubroId}`)
  if (cat) cat.rubros = cat.rubros.filter(r => r.id !== rubroId)
}

// Un solo handler de keydown: dos @keydown con modificadores distintos en el
// mismo elemento generan propiedades duplicadas que vue-tsc rechaza (TS1117).
function onKeydownNuevoRubro(e: KeyboardEvent, catId: number) {
  if (e.key === 'Enter') confirmarRubro(catId)
  else if (e.key === 'Escape') agregandoRubro.value = null
}

function iniciarAgregarRubro(catId: number) {
  agregandoRubro.value = catId
  nuevoRubroNombre.value = ''
}

async function confirmarRubro(catId: number) {
  if (!nuevoRubroNombre.value.trim()) return
  const rub = await post<Rubro>(`/presupuesto/categoria/${catId}/rubro`, { nombre: nuevoRubroNombre.value.trim() })
  rub.valores = []
  const cat = presupuesto.value?.categorias.find(c => c.id === catId)
  if (cat) cat.rubros.push(rub)
  agregandoRubro.value = null
}

// ── Categorías: renombrar y agregar ─────────────────────────────────────────────
const renombrandoCat = ref<number | null>(null)
const nombreCatEdit = ref('')
const guardandoCat = ref(false)
const agregandoCategoria = ref(false)
const nuevaCategoria = reactive({ nombre: '', tipo: 'GASTO' as TipoCategoria })

function iniciarRenombrar(cat: Categoria) {
  renombrandoCat.value = cat.id
  nombreCatEdit.value = CATEGORIA_LABELS[cat.nombre] ?? cat.nombre
}

function onKeydownRenombrar(e: KeyboardEvent, catId: number) {
  if (e.key === 'Enter') confirmarRenombrar(catId)
  else if (e.key === 'Escape') renombrandoCat.value = null
}

async function confirmarRenombrar(catId: number) {
  const nombre = nombreCatEdit.value.trim()
  if (!nombre) return
  guardandoCat.value = true
  try {
    const actualizada = await patch<Categoria>(`/presupuesto/categoria/${catId}`, { nombre })
    const cat = presupuesto.value?.categorias.find(c => c.id === catId)
    if (cat) cat.nombre = actualizada.nombre
    renombrandoCat.value = null
  } catch (e: unknown) {
    toast.add({ title: 'No se pudo renombrar', description: e instanceof Error ? e.message : undefined, color: 'red', icon: 'i-heroicons-exclamation-triangle' })
  } finally {
    guardandoCat.value = false
  }
}

function iniciarAgregarCategoria() {
  agregandoCategoria.value = true
  nuevaCategoria.nombre = ''
  nuevaCategoria.tipo = 'GASTO'
}

async function confirmarCategoria() {
  const nombre = nuevaCategoria.nombre.trim()
  if (!nombre) return
  guardandoCat.value = true
  try {
    const cat = await post<Categoria>(`/presupuesto/${clienteIdActual}/${anio}/categoria`, { nombre, tipo: nuevaCategoria.tipo })
    cat.rubros = cat.rubros ?? []
    presupuesto.value?.categorias.push(cat)
    abiertos.value.add(cat.id)
    agregandoCategoria.value = false
  } catch (e: unknown) {
    toast.add({ title: 'No se pudo agregar la categoría', description: e instanceof Error ? e.message : undefined, color: 'red', icon: 'i-heroicons-exclamation-triangle' })
  } finally {
    guardandoCat.value = false
  }
}

async function borrarCategoria(cat: Categoria) {
  const label = CATEGORIA_LABELS[cat.nombre] ?? cat.nombre
  const n = cat.rubros.length
  const detalle = n > 0
    ? `la categoría "${label}" y sus ${n} rubro${n === 1 ? '' : 's'}, con todo su histórico`
    : `la categoría "${label}" (está vacía)`
  if (!await confirmEliminar(detalle)) return
  try {
    await del(`/presupuesto/categoria/${cat.id}`)
    if (presupuesto.value) {
      presupuesto.value.categorias = presupuesto.value.categorias.filter(c => c.id !== cat.id)
    }
    toast.add({ title: `Categoría "${label}" eliminada`, color: 'green', icon: 'i-heroicons-check-circle' })
  } catch (e: unknown) {
    toast.add({ title: 'No se pudo borrar la categoría', description: e instanceof Error ? e.message : undefined, color: 'red', icon: 'i-heroicons-exclamation-triangle' })
  }
}

async function cargar(cid: number) {
  loading.value = true
  error.value = null
  try {
    const [p, r, recs] = await Promise.all([
      get<Presupuesto>(`/presupuesto/${cid}/${anio}`),
      get<ResumenAnual>(`/presupuesto/${cid}/${anio}/resumen`),
      get<RecurrenciaCustom[]>('/auth/me/recurrencias'),
    ])
    presupuesto.value = p
    resumen.value = r
    recurrenciasCustom.value = recs
    if (p.categorias.length > 0) abiertos.value.add(p.categorias[0].id)
    clienteIdActual = cid
    await Promise.all([cargarMovimientos(), cargarBolsillos(), cargarCierres()])
  } catch (e: unknown) {
    error.value = e instanceof Error ? e.message : 'Error al cargar presupuesto'
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  const cid = await resolverClienteId()
  if (cid) await cargar(cid)
  else { error.value = 'Selecciona un cliente primero'; loading.value = false }
})

// Watch: búsqueda con debounce de 300ms
let busquedaTimer: ReturnType<typeof setTimeout> | null = null
watch(busqueda, () => {
  if (busquedaTimer) clearTimeout(busquedaTimer)
  busquedaTimer = setTimeout(() => {
    paginaMovimientos.value = 1
    cargarMovimientos()
  }, 300)
})

// Watch: cambio de página o mes
watch(paginaMovimientos, cargarMovimientos)
watch(mesSeleccionado, () => {
  paginaMovimientos.value = 1
  cargarMovimientos()
})

// Advertir al salir si hay una operación de guardado en curso
onBeforeRouteLeave((_to, _from, next) => {
  if (modoEdicion.value && cambiosSinGuardar.value) {
    const ok = window.confirm('Hay un cambio en proceso. ¿Salir de todas formas?')
    if (!ok) return next(false)
  }
  next()
})
</script>
