import { useNavigate } from 'react-router-dom'
import { useEffect, useState } from 'react'
import useAppStore from '../store/useAppStore'
import { getMyNotifications, markAllRead } from '../api/claims'

export default function TopBar() {
  const user = useAppStore((s) => s.user)
  const notifications = useAppStore((s) => s.notifications)
  const setNotifications = useAppStore((s) => s.setNotifications)
  const logout = useAppStore((s) => s.logout)
  const navigate = useNavigate()
  const [showNotifs, setShowNotifs] = useState(false)

  const unread = notifications.filter((n) => !n.is_read).length

  useEffect(() => {
    getMyNotifications()
      .then(setNotifications)
      .catch(() => {})
  }, [])

  async function handleMarkAllRead() {
    await markAllRead()
    setNotifications(notifications.map((n) => ({ ...n, is_read: true })))
    setShowNotifs(false)
  }

  function handleLogout() {
    logout()
    navigate('/login')
  }

  return (
    <header className="bg-white fixed top-0 left-0 right-0 z-50 flex justify-between items-center px-6 py-3 border-b border-slate-200 shadow-sm h-16">
      <div className="flex items-center gap-8 ml-64">
        <span className="text-lg font-black tracking-tighter text-red-700 uppercase">
          YAZAKI Digital Foreman
        </span>
        <nav className="hidden md:flex gap-6 items-center">
          <a
            onClick={() => navigate('/dashboard')}
            className="text-red-700 font-bold border-b-2 border-red-700 text-sm tracking-tight py-1 cursor-pointer"
          >
            Dashboard
          </a>
        </nav>
      </div>

      <div className="flex items-center gap-4">
        {/* Notifications bell */}
        <div className="relative">
          <button
            className="p-2 hover:bg-slate-50 transition-colors rounded-full relative"
            onClick={() => setShowNotifs((v) => !v)}
          >
            <span className="material-symbols-outlined text-slate-600">notifications</span>
            {unread > 0 && (
              <span className="absolute top-1 right-1 h-4 w-4 rounded-full bg-error text-white text-[9px] font-black flex items-center justify-center">
                {unread}
              </span>
            )}
          </button>

          {showNotifs && (
            <div className="absolute right-0 top-12 w-80 bg-white rounded-lg shadow-xl border border-slate-100 z-50 overflow-hidden">
              <div className="flex justify-between items-center px-4 py-3 border-b border-slate-100">
                <span className="text-xs font-black uppercase tracking-widest text-on-surface">
                  Notificaciones
                </span>
                <button
                  onClick={handleMarkAllRead}
                  className="text-[10px] font-bold text-primary hover:underline uppercase"
                >
                  Marcar todas
                </button>
              </div>
              <div className="max-h-72 overflow-y-auto divide-y divide-slate-50">
                {notifications.length === 0 ? (
                  <p className="text-xs text-slate-400 text-center py-6">Sin notificaciones</p>
                ) : (
                  notifications.slice(0, 10).map((n) => (
                    <div
                      key={n.id}
                      className={`px-4 py-3 text-xs leading-relaxed ${
                        n.is_read ? 'text-slate-400' : 'text-on-surface font-medium bg-surface-container-low'
                      }`}
                    >
                      {n.message}
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </div>

        {/* User info + logout */}
        <div className="flex items-center gap-3">
          <div className="text-right hidden md:block">
            <p className="text-xs font-bold text-on-surface">{user?.full_name || '—'}</p>
            <p className="text-[10px] text-slate-500 font-bold uppercase">{user?.role || ''}</p>
          </div>
          <div className="h-8 w-8 rounded-full bg-primary flex items-center justify-center text-white text-xs font-black">
            {(user?.full_name || 'U').charAt(0).toUpperCase()}
          </div>
          <button
            onClick={handleLogout}
            className="p-2 hover:bg-slate-50 rounded-full transition-colors"
            title="Cerrar sesión"
          >
            <span className="material-symbols-outlined text-slate-500 text-sm">logout</span>
          </button>
        </div>
      </div>
    </header>
  )
}
