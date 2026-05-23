/**
 * Composable para diálogos de confirmación.
 * Usa window.confirm hoy; reemplazable por UModal en el futuro
 * sin tocar los call sites.
 */
export function useConfirm() {
  async function confirm(mensaje: string): Promise<boolean> {
    return window.confirm(mensaje)
  }

  async function confirmEliminar(entidad: string): Promise<boolean> {
    return confirm(`¿Eliminar ${entidad}?\nEsta acción no se puede deshacer.`)
  }

  return { confirm, confirmEliminar }
}
