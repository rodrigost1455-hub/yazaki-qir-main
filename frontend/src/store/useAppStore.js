import { create } from 'zustand'
import { persist, createJSONStorage } from 'zustand/middleware'
import { login as apiLogin, getMe } from '../api/auth'

// ─── Auth slice ───────────────────────────────────────────────────────────────

const useAppStore = create(
  persist(
    (set, get) => ({
      // Auth state
      token: null,
      user: null,  // { id, uid, email, full_name, role, job_title }

      async login(email, password) {
        const data = await apiLogin(email, password)
        sessionStorage.setItem('access_token', data.access_token)
        // Fetch full user profile
        const me = await getMe()
        set({ token: data.access_token, user: me })
        return me
      },

      logout() {
        sessionStorage.removeItem('access_token')
        set({ token: null, user: null, claims: [], deptStats: {} })
      },

      // Claims list (shared across pages — no loss on tab switch)
      claims: [],
      claimsTotal: 0,
      claimsFilters: {
        status: '',
        department: '',
        prepared_by_id: '',
        sla_status: '',
        search: '',
      },

      setClaims(claims) {
        set({ claims })
      },

      setClaimsFilters(filters) {
        set((s) => ({ claimsFilters: { ...s.claimsFilters, ...filters } }))
      },

      // Department bento stats
      deptStats: {},
      setDeptStats(stats) {
        set({ deptStats: stats })
      },

      // Active claim in 8D view
      activeClaim: null,
      setActiveClaim(claim) {
        set({ activeClaim: claim })
      },

      // Notifications
      notifications: [],
      setNotifications(notifs) {
        set({ notifications: notifs })
      },

      unreadCount() {
        return get().notifications.filter((n) => !n.is_read).length
      },
    }),
    {
      name: 'yazaki-qir-store',
      storage: createJSONStorage(() => sessionStorage),
      // Only persist auth fields — everything else rehydrates from API
      partialize: (state) => ({ token: state.token, user: state.user }),
    }
  )
)

export default useAppStore
