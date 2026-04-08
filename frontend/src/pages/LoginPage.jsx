import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import useAppStore from '../store/useAppStore'

export default function LoginPage() {
  const loginAction = useAppStore((s) => s.login)
  const navigate = useNavigate()

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [showPwd, setShowPwd] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await loginAction(email, password)
      navigate('/dashboard')
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          'Credenciales inválidas. Verifique su correo y contraseña.'
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="bg-surface text-on-surface min-h-screen flex flex-col items-center justify-center relative overflow-hidden">
      {/* Top color bar */}
      <div className="fixed top-0 left-0 w-full h-1 bg-gradient-to-r from-primary via-primary-container to-tertiary z-50" />

      {/* Top header */}
      <header className="fixed top-0 left-0 w-full z-40 flex justify-between items-center px-6 py-4 bg-slate-50">
        <div className="text-xl font-black text-red-700 uppercase tracking-widest">
          Yazaki QMS
        </div>
        <div className="flex gap-4">
          <button className="material-symbols-outlined text-slate-600 hover:bg-slate-200 p-2 rounded transition-colors">
            language
          </button>
          <button className="material-symbols-outlined text-slate-600 hover:bg-slate-200 p-2 rounded transition-colors">
            help
          </button>
        </div>
      </header>

      {/* Main content */}
      <main className="z-10 w-full max-w-[1200px] px-6 flex flex-col md:flex-row items-center justify-center gap-12 lg:gap-24 mt-16">
        {/* Editorial side */}
        <div className="hidden lg:flex flex-col max-w-md">
          <span className="text-primary font-bold tracking-[0.2em] text-[0.75rem] uppercase mb-4">
            Ingeniería de Precisión
          </span>
          <h1 className="text-[3.5rem] font-black leading-[1.1] tracking-tighter text-on-surface mb-6">
            Control de <br />
            Calidad <br />
            <span className="text-primary">Interfaz.</span>
          </h1>
          <p className="text-secondary font-medium text-lg leading-relaxed">
            Accediendo al ecosistema de gestión 8D y QIR de Yazaki. Cumplimiento
            industrial en tiempo real para la excelencia automotriz.
          </p>
          <div className="mt-12 flex items-center gap-4 p-4 bg-surface-container-low border-l-4 border-primary">
            <span className="material-symbols-outlined text-primary icon-fill">verified_user</span>
            <span className="text-sm font-bold uppercase tracking-wider text-on-surface-variant">
              Estado del Sistema: Seguro
            </span>
          </div>
        </div>

        {/* Login card */}
        <div className="w-full max-w-[440px]">
          <div className="bg-surface-container-lowest p-10 md:p-12 shadow-[0_12px_32px_-4px_rgba(17,28,45,0.08)] rounded-lg">
            <div className="flex flex-col items-center mb-10">
              <div className="w-24 h-8 bg-primary-container flex items-center justify-center rounded mb-6">
                <span className="text-on-primary-container font-black tracking-widest text-xs">
                  YAZAKI
                </span>
              </div>
              <h2 className="text-xl font-bold tracking-tight text-on-surface uppercase">
                Acceso al Sistema
              </h2>
              <div className="w-12 h-1 bg-primary mt-3" />
            </div>

            <form className="space-y-6" onSubmit={handleSubmit}>
              {error && (
                <div className="p-3 bg-error-container text-error text-xs font-bold rounded border-l-4 border-error">
                  {error}
                </div>
              )}

              <div className="space-y-2">
                <label className="text-[0.75rem] font-bold text-secondary uppercase tracking-wider">
                  Correo Corporativo
                </label>
                <div className="relative group">
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="usuario@mx.yazaki.com"
                    className="w-full h-16 px-5 bg-surface-container-low border-none focus:ring-2 focus:ring-primary focus:bg-surface-container-highest transition-all rounded text-on-surface font-medium placeholder:text-slate-400"
                  />
                  <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-primary transition-colors">
                    alternate_email
                  </span>
                </div>
              </div>

              <div className="space-y-2">
                <div className="flex justify-between items-end">
                  <label className="text-[0.75rem] font-bold text-secondary uppercase tracking-wider">
                    Contraseña
                  </label>
                </div>
                <div className="relative group">
                  <input
                    type={showPwd ? 'text' : 'password'}
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                    className="w-full h-16 px-5 bg-surface-container-low border-none focus:ring-2 focus:ring-primary focus:bg-surface-container-highest transition-all rounded text-on-surface font-medium"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPwd((v) => !v)}
                    className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-primary transition-colors"
                  >
                    {showPwd ? 'visibility_off' : 'visibility'}
                  </button>
                </div>
              </div>

              <div className="pt-4">
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full h-16 bg-gradient-to-r from-primary to-primary-container text-on-primary font-bold text-lg rounded hover:brightness-110 active:scale-[0.98] transition-all flex items-center justify-center gap-3 disabled:opacity-60"
                >
                  {loading ? (
                    <>
                      <span className="material-symbols-outlined animate-spin">progress_activity</span>
                      Verificando...
                    </>
                  ) : (
                    <>
                      <span>Ingresar</span>
                      <span className="material-symbols-outlined">arrow_forward</span>
                    </>
                  )}
                </button>
              </div>

              <div className="mt-8 p-5 bg-surface-container-low rounded border-l-4 border-tertiary">
                <div className="flex gap-3">
                  <span className="material-symbols-outlined text-tertiary text-xl">info</span>
                  <p className="text-[0.8125rem] text-on-surface-variant leading-relaxed">
                    Acceso exclusivo para personal autorizado con cuenta{' '}
                    <span className="font-bold text-tertiary">@mx.yazaki.com</span>. Todos los
                    intentos de acceso son monitoreados.
                  </p>
                </div>
              </div>
            </form>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="fixed bottom-0 w-full z-20 flex flex-col md:flex-row justify-between items-center px-8 py-6">
        <div className="text-[0.75rem] uppercase font-bold tracking-wider text-slate-500">
          © Yazaki Corporation. Acceso autorizado @mx.yazaki.com exclusivamente.
        </div>
        <div className="flex gap-8 mt-4 md:mt-0">
          <a className="text-[0.75rem] uppercase font-bold tracking-wider text-slate-500 hover:text-red-600 transition-opacity">
            Política de Seguridad
          </a>
          <a className="text-[0.75rem] uppercase font-bold tracking-wider text-slate-500 hover:text-red-600 transition-opacity">
            Soporte Técnico
          </a>
          <a className="text-[0.75rem] uppercase font-bold tracking-wider text-slate-500 hover:text-red-600 transition-opacity">
            Privacidad
          </a>
        </div>
      </footer>
    </div>
  )
}
