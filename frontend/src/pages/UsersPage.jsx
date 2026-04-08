import { useEffect, useState } from 'react'
import useAppStore from '../store/useAppStore'
import {
  listUsers, register, changeMyPassword,
  resetUserPassword, deactivateUser, activateUser,
} from '../api/auth'

const ROLES = ['INGENIERO', 'SUPERVISOR', 'GERENTE']
const ROLE_BADGE = {
  ADMIN:      'bg-error text-white',
  GERENTE:    'bg-tertiary text-white',
  SUPERVISOR: 'bg-primary text-white',
  INGENIERO:  'bg-slate-200 text-slate-700',
}

const INPUT = 'w-full bg-surface-container-low border-none rounded p-3 text-sm focus:ring-2 focus:ring-primary text-on-surface placeholder:text-slate-400'

function Modal({ title, onClose, children }) {
  return (
    <div className="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-lg shadow-2xl w-full max-w-md">
        <div className="flex justify-between items-center px-6 py-4 border-b border-slate-100">
          <h3 className="text-sm font-black uppercase tracking-widest text-on-surface">{title}</h3>
          <button onClick={onClose} className="material-symbols-outlined text-slate-400 hover:text-slate-700">close</button>
        </div>
        <div className="p-6">{children}</div>
      </div>
    </div>
  )
}

export default function UsersPage() {
  const currentUser = useAppStore((s) => s.user)
  const isAdmin = currentUser?.role === 'ADMIN'
  const isSupervisorPlus = ['ADMIN', 'GERENTE', 'SUPERVISOR'].includes(currentUser?.role)

  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(false)
  const [search, setSearch] = useState('')

  // Modals
  const [showCreate, setShowCreate] = useState(false)
  const [showMyPwd, setShowMyPwd] = useState(false)
  const [resetTarget, setResetTarget] = useState(null) // user object

  // Create user form
  const [newUser, setNewUser] = useState({
    full_name: '', email: '', job_title: '', plant: '', role: 'INGENIERO', password: '', confirm: '',
  })
  const [createError, setCreateError] = useState('')
  const [createLoading, setCreateLoading] = useState(false)

  // My password form
  const [myPwd, setMyPwd] = useState({ current: '', next: '', confirm: '' })
  const [myPwdError, setMyPwdError] = useState('')
  const [myPwdLoading, setMyPwdLoading] = useState(false)
  const [myPwdOk, setMyPwdOk] = useState(false)

  // Reset password form
  const [resetPwd, setResetPwd] = useState({ next: '', confirm: '' })
  const [resetError, setResetError] = useState('')
  const [resetLoading, setResetLoading] = useState(false)
  const [resetOk, setResetOk] = useState(false)

  async function load() {
    setLoading(true)
    try {
      const data = await listUsers()
      setUsers(data)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const filtered = users.filter(
    (u) =>
      u.full_name.toLowerCase().includes(search.toLowerCase()) ||
      u.email.toLowerCase().includes(search.toLowerCase())
  )

  // ── Create user ──────────────────────────────────────────────────────────────
  async function handleCreate(e) {
    e.preventDefault()
    setCreateError('')
    if (newUser.password !== newUser.confirm) {
      setCreateError('Las contraseñas no coinciden.')
      return
    }
    setCreateLoading(true)
    try {
      await register({
        email: newUser.email,
        full_name: newUser.full_name,
        job_title: newUser.job_title || undefined,
        plant: newUser.plant || undefined,
        role: newUser.role,
        password: newUser.password,
      })
      setShowCreate(false)
      setNewUser({ full_name: '', email: '', job_title: '', plant: '', role: 'INGENIERO', password: '', confirm: '' })
      await load()
    } catch (err) {
      setCreateError(err.response?.data?.detail || 'Error al crear el usuario.')
    } finally {
      setCreateLoading(false)
    }
  }

  // ── My password ───────────────────────────────────────────────────────────────
  async function handleMyPwd(e) {
    e.preventDefault()
    setMyPwdError('')
    setMyPwdOk(false)
    if (myPwd.next !== myPwd.confirm) {
      setMyPwdError('Las contraseñas nuevas no coinciden.')
      return
    }
    setMyPwdLoading(true)
    try {
      await changeMyPassword(myPwd.current, myPwd.next)
      setMyPwdOk(true)
      setMyPwd({ current: '', next: '', confirm: '' })
    } catch (err) {
      setMyPwdError(err.response?.data?.detail || 'Error al cambiar la contraseña.')
    } finally {
      setMyPwdLoading(false)
    }
  }

  // ── Reset password ────────────────────────────────────────────────────────────
  async function handleReset(e) {
    e.preventDefault()
    setResetError('')
    setResetOk(false)
    if (resetPwd.next !== resetPwd.confirm) {
      setResetError('Las contraseñas no coinciden.')
      return
    }
    setResetLoading(true)
    try {
      await resetUserPassword(resetTarget.id, resetPwd.next)
      setResetOk(true)
      setResetPwd({ next: '', confirm: '' })
    } catch (err) {
      setResetError(err.response?.data?.detail || 'Error al restablecer la contraseña.')
    } finally {
      setResetLoading(false)
    }
  }

  // ── Toggle active ─────────────────────────────────────────────────────────────
  async function handleToggleActive(user) {
    if (!confirm(`¿${user.is_active ? 'Desactivar' : 'Activar'} a ${user.full_name}?`)) return
    try {
      user.is_active ? await deactivateUser(user.id) : await activateUser(user.id)
      await load()
    } catch (err) {
      alert(err.response?.data?.detail || 'Error al cambiar estado del usuario.')
    }
  }

  return (
    <div className="px-10 py-10 pb-16">
      {/* Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-end gap-6 mb-10">
        <div>
          <span className="text-primary font-bold tracking-[0.2em] text-xs uppercase block mb-2">
            Administración
          </span>
          <h1 className="text-4xl font-black text-on-surface tracking-tighter">
            Gestión de Usuarios
          </h1>
          <p className="text-slate-500 text-sm mt-1">{users.length} usuarios registrados</p>
        </div>
        <div className="flex gap-3">
          <button
            onClick={() => setShowMyPwd(true)}
            className="flex items-center gap-2 px-5 py-3 border border-slate-200 rounded text-xs font-bold uppercase tracking-widest text-slate-600 hover:bg-slate-50 transition-colors"
          >
            <span className="material-symbols-outlined text-sm">lock_reset</span>
            Mi Contraseña
          </button>
          {isSupervisorPlus && (
            <button
              onClick={() => setShowCreate(true)}
              className="flex items-center gap-2 px-5 py-3 bg-gradient-to-r from-primary to-primary-container text-white rounded text-xs font-bold uppercase tracking-widest shadow hover:brightness-110 transition-all"
            >
              <span className="material-symbols-outlined text-sm">person_add</span>
              Nuevo Usuario
            </button>
          )}
        </div>
      </div>

      {/* Search */}
      <div className="flex items-center bg-white px-4 py-2 rounded shadow-sm border border-slate-100 w-full max-w-sm mb-6">
        <span className="material-symbols-outlined text-slate-400 text-sm mr-2">search</span>
        <input
          className="border-none focus:ring-0 text-sm p-0 w-full placeholder-slate-400"
          placeholder="Buscar por nombre o correo..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      {/* Users table */}
      <div className="bg-surface-container-low rounded overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-100 text-[10px] font-black uppercase tracking-[0.2em] text-slate-500">
                <th className="px-6 py-4">Nombre</th>
                <th className="px-6 py-4">Correo</th>
                <th className="px-6 py-4">Puesto</th>
                <th className="px-6 py-4">Rol</th>
                <th className="px-6 py-4">Estado</th>
                <th className="px-6 py-4 text-right">Acciones</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200/50">
              {loading ? (
                <tr>
                  <td colSpan={6} className="text-center py-12 text-slate-400 text-sm">
                    <span className="material-symbols-outlined animate-spin mr-2">progress_activity</span>
                    Cargando usuarios...
                  </td>
                </tr>
              ) : filtered.length === 0 ? (
                <tr>
                  <td colSpan={6} className="text-center py-12 text-slate-400 text-sm">
                    No se encontraron usuarios.
                  </td>
                </tr>
              ) : (
                filtered.map((u) => (
                  <tr key={u.id} className={`bg-white hover:bg-slate-50 transition-colors ${!u.is_active ? 'opacity-50' : ''}`}>
                    <td className="px-6 py-4">
                      <div className="flex items-center gap-3">
                        <div className="h-8 w-8 rounded-full bg-primary flex items-center justify-center text-white text-xs font-black">
                          {u.full_name.charAt(0).toUpperCase()}
                        </div>
                        <span className="text-sm font-bold text-on-surface">{u.full_name}</span>
                        {u.id === currentUser?.id && (
                          <span className="text-[10px] bg-tertiary/10 text-tertiary font-bold px-2 py-0.5 rounded-full">Tú</span>
                        )}
                      </div>
                    </td>
                    <td className="px-6 py-4 text-sm text-slate-500">{u.email}</td>
                    <td className="px-6 py-4 text-sm text-slate-500">{u.job_title || '—'}</td>
                    <td className="px-6 py-4">
                      <span className={`text-[10px] font-black px-2 py-1 rounded-full uppercase tracking-widest ${ROLE_BADGE[u.role] || 'bg-slate-100'}`}>
                        {u.role}
                      </span>
                    </td>
                    <td className="px-6 py-4">
                      <span className={`text-[10px] font-black px-2 py-1 rounded-full uppercase ${u.is_active ? 'bg-green-100 text-green-700' : 'bg-slate-100 text-slate-400'}`}>
                        {u.is_active ? 'Activo' : 'Inactivo'}
                      </span>
                    </td>
                    <td className="px-6 py-4 text-right">
                      <div className="flex items-center justify-end gap-3">
                        {/* Reset password — SUPERVISOR+ can reset others, always your own */}
                        {(isSupervisorPlus || u.id === currentUser?.id) && u.id !== currentUser?.id && (
                          <button
                            onClick={() => { setResetTarget(u); setResetPwd({ next: '', confirm: '' }); setResetOk(false); setResetError('') }}
                            className="text-tertiary font-bold text-xs uppercase tracking-widest hover:underline"
                          >
                            Cambiar Contraseña
                          </button>
                        )}
                        {/* Activate / Deactivate — ADMIN only */}
                        {isAdmin && u.id !== currentUser?.id && (
                          <button
                            onClick={() => handleToggleActive(u)}
                            className={`font-bold text-xs uppercase tracking-widest hover:underline ${u.is_active ? 'text-error' : 'text-green-600'}`}
                          >
                            {u.is_active ? 'Desactivar' : 'Activar'}
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* ── Modal: Create user ───────────────────────────────────────────────── */}
      {showCreate && (
        <Modal title="Nuevo Usuario" onClose={() => { setShowCreate(false); setCreateError('') }}>
          <form onSubmit={handleCreate} className="space-y-4">
            {createError && (
              <div className="p-3 bg-error-container text-error text-xs font-bold rounded border-l-4 border-error">
                {createError}
              </div>
            )}
            <div className="space-y-1">
              <label className="text-[10px] font-black uppercase tracking-widest text-slate-500">Nombre Completo *</label>
              <input required value={newUser.full_name} onChange={(e) => setNewUser((f) => ({ ...f, full_name: e.target.value }))} placeholder="Nombre Apellido" className={INPUT} />
            </div>
            <div className="space-y-1">
              <label className="text-[10px] font-black uppercase tracking-widest text-slate-500">Correo Corporativo *</label>
              <input required type="email" value={newUser.email} onChange={(e) => setNewUser((f) => ({ ...f, email: e.target.value }))} placeholder="usuario@mx.yazaki.com" className={INPUT} />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-1">
                <label className="text-[10px] font-black uppercase tracking-widest text-slate-500">Puesto</label>
                <input value={newUser.job_title} onChange={(e) => setNewUser((f) => ({ ...f, job_title: e.target.value }))} placeholder="Ingeniero de Calidad" className={INPUT} />
              </div>
              <div className="space-y-1">
                <label className="text-[10px] font-black uppercase tracking-widest text-slate-500">Rol *</label>
                <select required value={newUser.role} onChange={(e) => setNewUser((f) => ({ ...f, role: e.target.value }))} className={INPUT}>
                  {ROLES.map((r) => <option key={r} value={r}>{r}</option>)}
                </select>
              </div>
            </div>
            <div className="space-y-1">
              <label className="text-[10px] font-black uppercase tracking-widest text-slate-500">Planta</label>
              <input value={newUser.plant} onChange={(e) => setNewUser((f) => ({ ...f, plant: e.target.value }))} placeholder="Yazaki Componentes de México — Durango" className={INPUT} />
            </div>
            <div className="space-y-1">
              <label className="text-[10px] font-black uppercase tracking-widest text-slate-500">Contraseña *</label>
              <input required type="password" value={newUser.password} onChange={(e) => setNewUser((f) => ({ ...f, password: e.target.value }))} placeholder="Mín. 8 caracteres, 1 mayúscula, 1 número, 1 especial" className={INPUT} />
            </div>
            <div className="space-y-1">
              <label className="text-[10px] font-black uppercase tracking-widest text-slate-500">Confirmar Contraseña *</label>
              <input required type="password" value={newUser.confirm} onChange={(e) => setNewUser((f) => ({ ...f, confirm: e.target.value }))} placeholder="Repita la contraseña" className={INPUT} />
            </div>
            <div className="flex gap-3 pt-2">
              <button type="button" onClick={() => setShowCreate(false)} className="flex-1 px-4 py-3 border border-slate-200 rounded text-xs font-bold uppercase tracking-widest text-slate-600 hover:bg-slate-50">
                Cancelar
              </button>
              <button type="submit" disabled={createLoading} className="flex-1 px-4 py-3 bg-gradient-to-r from-primary to-primary-container text-white rounded text-xs font-black uppercase tracking-widest disabled:opacity-60">
                {createLoading ? 'Creando...' : 'Crear Usuario'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {/* ── Modal: My password ───────────────────────────────────────────────── */}
      {showMyPwd && (
        <Modal title="Cambiar Mi Contraseña" onClose={() => { setShowMyPwd(false); setMyPwdError(''); setMyPwdOk(false) }}>
          <form onSubmit={handleMyPwd} className="space-y-4">
            {myPwdError && (
              <div className="p-3 bg-error-container text-error text-xs font-bold rounded border-l-4 border-error">{myPwdError}</div>
            )}
            {myPwdOk && (
              <div className="p-3 bg-green-50 text-green-700 text-xs font-bold rounded border-l-4 border-green-500">
                ✓ Contraseña actualizada correctamente.
              </div>
            )}
            <div className="space-y-1">
              <label className="text-[10px] font-black uppercase tracking-widest text-slate-500">Contraseña Actual *</label>
              <input required type="password" value={myPwd.current} onChange={(e) => setMyPwd((f) => ({ ...f, current: e.target.value }))} placeholder="Tu contraseña actual" className={INPUT} />
            </div>
            <div className="space-y-1">
              <label className="text-[10px] font-black uppercase tracking-widest text-slate-500">Nueva Contraseña *</label>
              <input required type="password" value={myPwd.next} onChange={(e) => setMyPwd((f) => ({ ...f, next: e.target.value }))} placeholder="Mín. 8 caracteres" className={INPUT} />
            </div>
            <div className="space-y-1">
              <label className="text-[10px] font-black uppercase tracking-widest text-slate-500">Confirmar Nueva Contraseña *</label>
              <input required type="password" value={myPwd.confirm} onChange={(e) => setMyPwd((f) => ({ ...f, confirm: e.target.value }))} placeholder="Repita la nueva contraseña" className={INPUT} />
            </div>
            <div className="flex gap-3 pt-2">
              <button type="button" onClick={() => setShowMyPwd(false)} className="flex-1 px-4 py-3 border border-slate-200 rounded text-xs font-bold uppercase tracking-widest text-slate-600 hover:bg-slate-50">
                Cancelar
              </button>
              <button type="submit" disabled={myPwdLoading} className="flex-1 px-4 py-3 bg-gradient-to-r from-primary to-primary-container text-white rounded text-xs font-black uppercase tracking-widest disabled:opacity-60">
                {myPwdLoading ? 'Guardando...' : 'Actualizar Contraseña'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {/* ── Modal: Reset user password ───────────────────────────────────────── */}
      {resetTarget && (
        <Modal title={`Restablecer Contraseña — ${resetTarget.full_name}`} onClose={() => { setResetTarget(null); setResetError(''); setResetOk(false) }}>
          <form onSubmit={handleReset} className="space-y-4">
            {resetError && (
              <div className="p-3 bg-error-container text-error text-xs font-bold rounded border-l-4 border-error">{resetError}</div>
            )}
            {resetOk && (
              <div className="p-3 bg-green-50 text-green-700 text-xs font-bold rounded border-l-4 border-green-500">
                ✓ Contraseña restablecida correctamente.
              </div>
            )}
            <p className="text-xs text-slate-500">
              Establezca una nueva contraseña para <span className="font-bold text-on-surface">{resetTarget.email}</span>.
              El usuario deberá cambiarla en su próximo acceso.
            </p>
            <div className="space-y-1">
              <label className="text-[10px] font-black uppercase tracking-widest text-slate-500">Nueva Contraseña *</label>
              <input required type="password" value={resetPwd.next} onChange={(e) => setResetPwd((f) => ({ ...f, next: e.target.value }))} placeholder="Mín. 8 caracteres" className={INPUT} />
            </div>
            <div className="space-y-1">
              <label className="text-[10px] font-black uppercase tracking-widest text-slate-500">Confirmar Contraseña *</label>
              <input required type="password" value={resetPwd.confirm} onChange={(e) => setResetPwd((f) => ({ ...f, confirm: e.target.value }))} placeholder="Repita la contraseña" className={INPUT} />
            </div>
            <div className="flex gap-3 pt-2">
              <button type="button" onClick={() => setResetTarget(null)} className="flex-1 px-4 py-3 border border-slate-200 rounded text-xs font-bold uppercase tracking-widest text-slate-600 hover:bg-slate-50">
                Cancelar
              </button>
              <button type="submit" disabled={resetLoading} className="flex-1 px-4 py-3 bg-gradient-to-r from-primary to-primary-container text-white rounded text-xs font-black uppercase tracking-widest disabled:opacity-60">
                {resetLoading ? 'Guardando...' : 'Restablecer'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  )
}
