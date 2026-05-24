export default defineNuxtRouteMiddleware(async (to) => {
  const auth = useAuthStore()
  const publicRoutes = ['/login', '/register', '/forgot-password', '/reset-password']

  if (publicRoutes.includes(to.path)) return

  if (!auth.token) {
    return navigateTo('/login')
  }

  if (!auth.usuario) {
    await auth.fetchMe()
    if (!auth.usuario) {
      return navigateTo('/login')
    }
  }
})
