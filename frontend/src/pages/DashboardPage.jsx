import { useEffect, useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import useAppStore from '../store/useAppStore'
import { listClaims, getDepartmentStats, getPdfUrl } from '../api/claims'
import { listUsers } from '../api/auth'

const DEPT_COLORS = {
  JBD:    { border: 'border-tertiary',   count: 'text-on-surface' },
  EMD:    { border: 'border-error',      count: 'text-error'      },
  MMD:    { border: 'border-tertiary',   count: 'text-on-surface' },
  STAMP:  { border: 'border-slate-300',  count: 'text-on-surface' },
  SUPPLY: { border: 'border-primary',    count: 'text-primary'    },
}

const SLA_STATUS_LABEL = {
  OK:      { label: 'Normal',   bar: 'bg-tertiary w-[20%]',  text: 'text-tertiary'  },
  WARNING: { label: 'Alerta',   bar: 'bg-orange-500 w-[60%]', text: 'text-orange-600' },
  OVERDUE: { label: 'Vencido',  bar: 'bg-error w-[95%]',     text: 'text-error'     },
}

const STATUS_LABELS = {
  ABIERTO:    'Abierto',
  EN_PROCESO: 'En Proceso',
  CERRADO:    'Cerrado',
  CANCELADO:  'Cancelado',
}

function computeSlaStatus(claim) {
  const STEP_ORDER = ['D0', 'D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'D7', 'D8']
  const idx = STEP_ORDER.indexOf(claim.current_8d_step)
  const due = idx <= 3 ? claim.three_d_due_date : claim.eight_d_due_date
  if (!due) return 'OK'
  const days = Math.floor((new Date(due) - new Date()) / 86400000)
  if (days < 0) return 'OVERDUE'
  if (days <= 3) return 'WARNING'
  return 'OK'
}

export default function DashboardPage() {
  const navigate = useNavigate()
  const claims = useAppStore((s) => s.claims)
  const setClaims = useAppStore((s) => s.setClaims)
  const deptStats = useAppStore((s) => s.deptStats)
  const setDeptStats = useAppStore((s) => s.setDeptStats)
  const filters = useAppStore((s) => s.claimsFilters)
  const setFilters = useAppStore((s) => s.setClaimsFilters)
  const user = useAppStore((s) => s.user)

  const [engineers, setEngineers] = useState([])
  const [loading, setLoading] = useState(false)
  const [search, setSearch] = useState(filters.search || '')

  const fetchClaims = useCallback(async () => {
    setLoading(true)
    try {
      const params = {}
      if (filters.status) params.status = filters.status
      if (filters.department) params.department = filters.department
      if (filters.prepared_by_id) params.prepared_by_id = filters.prepared_by_id
      if (filters.sla_status) params.sla_status = filters.sla_status
      if (filters.search) params.search = filters.search
      const data = await listClaims(params)
      setClaims(data)
    } finally {
      setLoading(false)
    }
  }, [filters, setClaims])

  useEffect(() => {
    fetchClaims()
  }, [fetchClaims])

  useEffect(() => {
    getDepartmentStats().then(setDeptStats).catch(() => {})
    listUsers().then((users) => {
      setEngineers(users.filter((u) => u.is_active))
    }).catch(() => {})
  }, [])

  function handleSearch(e) {
    e.preventDefault()
    setFilters({ search })
  }

  const depts = ['JBD', 'EMD', 'MMD', 'STAMP', 'SUPPLY']
  const totalActive = Object.values(deptStats).reduce((a, d) => a + (d?.active || 0), 0)

  return (
    <div className="px-10 py-10 pb-16">
      {/* Editorial Header */}
      <header className="flex flex-col md:flex-row justify-between items-start md:items-end gap-8 mb-16">
        <div className="max-w-2xl">
          <span className="text-primary font-bold tracking-[0.2em] text-xs uppercase block mb-4">
            Panel de Inteligencia de Manufactura
          </span>
          <h1 className="text-5xl md:text-6xl font-black text-on-surface tracking-tighter leading-none mb-6">
            Registro Total de Reclamos
          </h1>
          <div className="flex items-baseline gap-4">
            <span className="text-7xl font-light text-primary tracking-tighter">
              {totalActive}
            </span>
            <div className="flex flex-col">
              <span className="text-xs font-bold uppercase tracking-widest text-slate-500">
                Monitoreo Activo
              </span>
              <span className="text-sm text-slate-400">
                {claims.length} reclamos cargados
              </span>
            </div>
          </div>
        </div>

        <div className="bg-surface-container-high p-8 flex flex-col gap-4 min-w-[280px]">
          <div className="flex justify-between items-center border-b border-white/50 pb-2">
            <span className="text-[10px] font-black uppercase tracking-widest text-secondary">ID Instalación</span>
            <span className="text-sm font-mono font-bold">YAZ-NA-MX-01</span>
          </div>
          <div className="flex justify-between items-center border-b border-white/50 pb-2">
            <span className="text-[10px] font-black uppercase tracking-widest text-secondary">Usuario</span>
            <span className="text-sm font-bold">{user?.full_name || '—'}</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-[10px] font-black uppercase tracking-widest text-secondary">Estado</span>
            <span className="flex items-center gap-2 text-xs font-bold text-tertiary">
              <span className="h-2 w-2 rounded-full bg-tertiary" /> NOMINAL
            </span>
          </div>
        </div>
      </header>

      {/* Department Bento Grid */}
      <section className="grid grid-cols-2 md:grid-cols-5 gap-6 mb-16">
        {depts.map((dept) => {
          const stats = deptStats[dept] || { active: 0, closed: 0 }
          const colors = DEPT_COLORS[dept] || DEPT_COLORS.SUPPLY
          return (
            <button
              key={dept}
              onClick={() =>
                setFilters({ department: filters.department === dept ? '' : dept })
              }
              className={`bg-surface-container-lowest p-6 rounded shadow-sm border-l-4 ${colors.border} flex flex-col justify-between aspect-square text-left transition-all hover:shadow-md ${
                filters.department === dept ? 'ring-2 ring-primary' : ''
              }`}
            >
              <div>
                <span className="text-[10px] font-black tracking-widest text-slate-400 uppercase block mb-2">
                  Departamento
                </span>
                <h3 className="text-2xl font-black tracking-tight text-on-surface">{dept}</h3>
              </div>
              <div className="flex items-end justify-between">
                <div className="flex flex-col">
                  <span className={`text-4xl font-bold ${colors.count}`}>{stats.active}</span>
                  <span className="text-[10px] font-bold text-slate-500 uppercase tracking-widest">Activos</span>
                </div>
                <div className="text-right">
                  <span className="text-xl font-medium text-slate-400">{stats.closed}</span>
                  <span className="text-[10px] font-bold text-slate-400 uppercase tracking-widest block">Cerrados</span>
                </div>
              </div>
            </button>
          )
        })}
      </section>

      {/* Claims Table */}
      <section className="bg-surface-container-low rounded overflow-hidden">
        <div className="p-8 flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
          <h2 className="text-2xl font-bold text-on-surface tracking-tight">
            Alertas Críticas y Reclamos Recientes
          </h2>
          <div className="flex flex-wrap gap-3">
            {/* Search */}
            <form onSubmit={handleSearch} className="flex items-center bg-white px-4 py-2 rounded shadow-sm border border-slate-100">
              <span className="material-symbols-outlined text-slate-400 text-sm mr-2">search</span>
              <input
                className="border-none focus:ring-0 text-sm p-0 w-48 placeholder-slate-400"
                placeholder="Buscar reclamos..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </form>

            {/* Filter: SLA */}
            <select
              className="text-xs font-bold uppercase tracking-widest border border-slate-200 rounded px-3 py-2 bg-white text-on-surface focus:ring-primary"
              value={filters.sla_status}
              onChange={(e) => setFilters({ sla_status: e.target.value })}
            >
              <option value="">Todos los SLA</option>
              <option value="OVERDUE">Vencidos</option>
              <option value="WARNING">En Alerta</option>
              <option value="OK">Normal</option>
            </select>

            {/* Filter: QE Engineer */}
            <select
              className="text-xs font-bold uppercase tracking-widest border border-slate-200 rounded px-3 py-2 bg-white text-on-surface focus:ring-primary"
              value={filters.prepared_by_id}
              onChange={(e) => setFilters({ prepared_by_id: e.target.value })}
            >
              <option value="">Todos los QE</option>
              {engineers.map((eng) => (
                <option key={eng.id} value={eng.id}>{eng.full_name}</option>
              ))}
            </select>

            {/* Filter: Status */}
            <select
              className="text-xs font-bold uppercase tracking-widest border border-slate-200 rounded px-3 py-2 bg-white text-on-surface focus:ring-primary"
              value={filters.status}
              onChange={(e) => setFilters({ status: e.target.value })}
            >
              <option value="">Todos los estados</option>
              <option value="ABIERTO">Abierto</option>
              <option value="EN_PROCESO">En Proceso</option>
              <option value="CERRADO">Cerrado</option>
            </select>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-100 text-[10px] font-black uppercase tracking-[0.2em] text-slate-500">
                <th className="px-6 py-4">Estado</th>
                <th className="px-6 py-4">No. Control</th>
                <th className="px-6 py-4">Defecto</th>
                <th className="px-6 py-4">Departamento</th>
                <th className="px-6 py-4">Paso 8D</th>
                <th className="px-6 py-4">SLA</th>
                <th className="px-6 py-4">QE</th>
                <th className="px-6 py-4 text-right">Acciones</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200/50">
              {loading ? (
                <tr>
                  <td colSpan={8} className="text-center py-12 text-slate-400 text-sm">
                    <span className="material-symbols-outlined animate-spin mr-2">progress_activity</span>
                    Cargando reclamos...
                  </td>
                </tr>
              ) : claims.length === 0 ? (
                <tr>
                  <td colSpan={8} className="text-center py-12 text-slate-400 text-sm">
                    No se encontraron reclamos con los filtros actuales.
                  </td>
                </tr>
              ) : (
                claims.map((claim) => {
                  const sla = computeSlaStatus(claim)
                  const slaInfo = SLA_STATUS_LABEL[sla]
                  return (
                    <tr key={claim.id} className="bg-white hover:bg-slate-50 transition-colors">
                      <td className="px-6 py-5">
                        <span className="bg-primary-container text-on-primary-container text-[10px] font-black px-2 py-1 rounded-full uppercase tracking-widest">
                          {STATUS_LABELS[claim.status] || claim.status}
                        </span>
                      </td>
                      <td className="px-6 py-5 font-mono font-bold text-sm">
                        {claim.control_number}
                      </td>
                      <td className="px-6 py-5 text-sm text-slate-600 max-w-xs truncate">
                        {claim.defect_title}
                      </td>
                      <td className="px-6 py-5">
                        <span className="text-xs font-bold px-2 py-1 rounded bg-slate-100 uppercase">
                          {claim.department || '—'}
                        </span>
                      </td>
                      <td className="px-6 py-5 text-xs font-bold text-slate-600">
                        {claim.current_8d_step}
                      </td>
                      <td className="px-6 py-5">
                        <div className="flex items-center gap-2">
                          <div className="h-2 w-24 bg-slate-100 rounded-full overflow-hidden">
                            <div className={`h-full ${slaInfo.bar}`} />
                          </div>
                          <span className={`text-[10px] font-black uppercase ${slaInfo.text}`}>
                            {slaInfo.label}
                          </span>
                        </div>
                      </td>
                      <td className="px-6 py-5 text-xs text-slate-500">
                        {claim.prepared_by?.full_name || '—'}
                      </td>
                      <td className="px-6 py-5 text-right flex items-center justify-end gap-3">
                        <button
                          onClick={() => navigate(`/claims/${claim.id}/8d`)}
                          className="text-primary font-bold text-xs uppercase tracking-widest hover:underline"
                        >
                          Revisar 8D
                        </button>
                        <a
                          href={getPdfUrl(claim.id)}
                          target="_blank"
                          rel="noreferrer"
                          className="text-tertiary font-bold text-xs uppercase tracking-widest hover:underline"
                        >
                          PDF
                        </a>
                        <button
                          onClick={() => navigate(`/claims/${claim.id}/edit`)}
                          className="text-slate-500 font-bold text-xs uppercase tracking-widest hover:underline"
                        >
                          Editar
                        </button>
                      </td>
                    </tr>
                  )
                })
              )}
            </tbody>
          </table>
        </div>

        <div className="p-6 bg-white flex justify-between items-center border-t border-slate-100">
          <span className="text-xs text-slate-400 font-medium">
            Mostrando {claims.length} reclamos
          </span>
          <button
            onClick={() => navigate('/claims/new')}
            className="bg-primary text-white px-5 py-2 rounded text-xs font-bold uppercase tracking-widest hover:brightness-110 transition-all"
          >
            + Nuevo Reclamo
          </button>
        </div>
      </section>
    </div>
  )
}
