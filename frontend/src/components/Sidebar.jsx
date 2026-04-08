import { NavLink, useNavigate } from 'react-router-dom'

const NAV_ITEMS = [
  { icon: 'dashboard',        label: 'Dashboard',    to: '/dashboard' },
  { icon: 'assignment_late',  label: 'Reclamos',     to: '/dashboard' },
  { icon: 'manage_accounts',  label: 'Usuarios',     to: '/users' },
  { icon: 'analytics',        label: 'Reportes',     to: '/dashboard' },
  { icon: 'settings',         label: 'Ajustes',      to: '/dashboard' },
]

export default function Sidebar() {
  const navigate = useNavigate()

  return (
    <aside className="fixed left-0 top-0 h-full flex flex-col pt-16 pb-6 w-64 z-40 border-r border-slate-200 bg-slate-50">
      <div className="px-6 py-6 mb-2">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-primary flex items-center justify-center rounded">
            <span className="material-symbols-outlined text-white icon-fill">factory</span>
          </div>
          <div>
            <h1 className="font-black text-red-700 uppercase tracking-tighter text-lg leading-none">
              Yazaki
            </h1>
            <p className="text-[10px] font-bold uppercase tracking-widest text-slate-500">
              Quality Management
            </p>
          </div>
        </div>
      </div>

      <nav className="flex-1 space-y-1">
        <div className="px-4 py-2 text-slate-400 text-[10px] font-bold uppercase tracking-widest">
          Menú Principal
        </div>
        {NAV_ITEMS.map(({ icon, label, to }) => (
          <NavLink
            key={label}
            to={to}
            className={({ isActive }) =>
              isActive
                ? 'flex items-center gap-3 bg-white text-red-700 border-l-4 border-red-700 px-4 py-3 shadow-sm font-sans uppercase tracking-widest text-xs font-bold transition-all'
                : 'flex items-center gap-3 text-slate-500 px-4 py-3 hover:text-red-600 hover:bg-slate-200/50 transition-all font-sans uppercase tracking-widest text-xs font-bold'
            }
          >
            <span className="material-symbols-outlined">{icon}</span>
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="px-4 mb-6">
        <button
          onClick={() => navigate('/claims/new')}
          className="w-full bg-gradient-to-r from-primary to-primary-container text-white py-4 px-4 rounded font-bold text-sm tracking-widest uppercase flex items-center justify-center gap-2 shadow-lg active:scale-[0.98] transition-transform"
        >
          <span className="material-symbols-outlined icon-fill">add_circle</span>
          Nuevo Reclamo
        </button>
      </div>

      <div className="border-t border-slate-200 pt-4 space-y-1">
        <a className="flex items-center gap-3 text-slate-400 px-4 py-2 hover:text-slate-900 transition-colors font-sans uppercase tracking-widest text-[10px] font-bold">
          <span className="material-symbols-outlined text-sm">contact_support</span>
          <span>Soporte</span>
        </a>
        <a className="flex items-center gap-3 text-slate-400 px-4 py-2 hover:text-slate-900 transition-colors font-sans uppercase tracking-widest text-[10px] font-bold">
          <span className="material-symbols-outlined text-sm">inventory_2</span>
          <span>Archivo</span>
        </a>
      </div>
    </aside>
  )
}
