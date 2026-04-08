import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { getClaim, get8DStatus, advance8DStep, uploadImage, deleteImage } from '../api/claims'
import useAppStore from '../store/useAppStore'

const STEPS = [
  { key: 'D0', label: 'D0: Preparación',    icon: 'play_circle'      },
  { key: 'D1', label: 'D1: Equipo',          icon: 'groups'           },
  { key: 'D2', label: 'D2: Problema',        icon: 'error_outline'    },
  { key: 'D3', label: 'D3: Contención',      icon: 'security'         },
  { key: 'D4', label: 'D4: Causa Raíz',      icon: 'psychology'       },
  { key: 'D5', label: 'D5: Corrección',      icon: 'build'            },
  { key: 'D6', label: 'D6: Validación',      icon: 'task_alt'         },
  { key: 'D7', label: 'D7: Prevención',      icon: 'verified_user'    },
  { key: 'D8', label: 'D8: Cierre',          icon: 'emoji_events'     },
]

const INPUT_CLS =
  'w-full bg-surface-container-low border-none rounded p-4 text-sm focus:ring-2 focus:ring-primary text-on-surface placeholder:text-slate-400'
const TEXTAREA_CLS = INPUT_CLS + ' h-32'

function Field({ label, required, children }) {
  return (
    <div className="space-y-2">
      <label className="text-[10px] font-black text-slate-500 uppercase tracking-widest block">
        {label} {required && <span className="text-error">*</span>}
      </label>
      {children}
    </div>
  )
}

function SlaWidget({ status, daysTo3d, daysTo8d }) {
  const days = daysTo3d ?? daysTo8d ?? null
  const isOverdue = days !== null && days < 0
  const isWarning = days !== null && days >= 0 && days <= 3

  const bg = isOverdue ? 'bg-error-container border-error' : isWarning ? 'bg-orange-50 border-orange-400' : 'bg-tertiary-fixed/20 border-tertiary'
  const textDays = isOverdue ? 'text-error' : isWarning ? 'text-orange-600' : 'text-tertiary'
  const label = isOverdue ? 'VENCIDO' : isWarning ? 'EN ALERTA' : 'NORMAL'

  return (
    <div className={`p-4 rounded border-l-4 ${bg}`}>
      <p className="text-[10px] font-bold uppercase text-slate-500 tracking-wider mb-1">
        Estado SLA
      </p>
      <div className="flex items-center justify-between">
        <span className={`font-extrabold text-lg ${textDays}`}>
          {days === null ? '—' : days < 0 ? `${Math.abs(days)}d vencido` : `${days}d restantes`}
        </span>
        <span className={`material-symbols-outlined ${textDays}`}>timer</span>
      </div>
      <span className={`text-[10px] font-black uppercase ${textDays}`}>{label}</span>
    </div>
  )
}

// ─── Step form panels ─────────────────────────────────────────────────────────

function D0Panel({ claim }) {
  return (
    <div className="space-y-6">
      <div className="bg-surface-container-lowest p-8 rounded shadow-sm border-l-4 border-primary">
        <h2 className="text-lg font-bold mb-4">Información del Reclamo (D0)</h2>
        <dl className="grid grid-cols-2 gap-4 text-sm">
          <div>
            <dt className="text-[10px] font-black uppercase tracking-widest text-slate-400">No. Control</dt>
            <dd className="font-mono font-bold mt-1">{claim.control_number}</dd>
          </div>
          <div>
            <dt className="text-[10px] font-black uppercase tracking-widest text-slate-400">Departamento</dt>
            <dd className="font-bold mt-1">{claim.department || '—'}</dd>
          </div>
          <div>
            <dt className="text-[10px] font-black uppercase tracking-widest text-slate-400">Título del Defecto</dt>
            <dd className="mt-1">{claim.defect_title}</dd>
          </div>
          <div>
            <dt className="text-[10px] font-black uppercase tracking-widest text-slate-400">Planta del Cliente</dt>
            <dd className="mt-1">{claim.customer_plant || '—'}</dd>
          </div>
        </dl>
      </div>
      <p className="text-sm text-slate-500 italic">
        Confirme la apertura del reclamo para avanzar al paso D1 (formación del equipo).
      </p>
    </div>
  )
}

function D1Panel({ payload, setPayload }) {
  return (
    <div className="bg-surface-container-lowest p-8 rounded shadow-sm border-l-4 border-primary space-y-6">
      <h2 className="text-lg font-bold">D1 — Formación del Equipo</h2>
      <Field label="Líder del Equipo">
        <input
          value={payload.d1_team_leader || ''}
          onChange={(e) => setPayload((p) => ({ ...p, d1_team_leader: e.target.value }))}
          placeholder="Nombre del líder del equipo 8D"
          className={INPUT_CLS}
        />
      </Field>
      <Field label="Miembros del Equipo">
        <textarea
          value={payload.d1_team_members || ''}
          onChange={(e) => setPayload((p) => ({ ...p, d1_team_members: e.target.value }))}
          placeholder="Liste los miembros del equipo, uno por línea o separados por coma"
          className={TEXTAREA_CLS}
        />
      </Field>
    </div>
  )
}

function D2Panel({ claim }) {
  return (
    <div className="space-y-6">
      <div className="bg-surface-container-lowest p-8 rounded shadow-sm border-l-4 border-primary">
        <div className="flex items-center gap-2 mb-6">
          <span className="material-symbols-outlined text-primary">fact_check</span>
          <h2 className="text-lg font-bold">D2 — Descripción 5W2H del Problema</h2>
        </div>
        <div className="grid grid-cols-2 gap-6">
          {[
            ['¿QUÉ? (Objeto/Defecto)', claim.defect_description, ''],
            ['¿DÓNDE? (Ubicación/Proceso)', claim.customer_plant, 'Planta/Proceso donde se detectó'],
            ['¿QUIÉN? (Personal/Turno)', claim.prepared_by?.full_name, ''],
            ['¿CUÁNTOS? (Cantidad/Tendencia)', '', 'Unidades defectuosas'],
          ].map(([label, value, placeholder]) => (
            <div key={label} className="space-y-2">
              <label className="text-[10px] font-black text-slate-500 uppercase tracking-widest">
                {label}
              </label>
              <div className="bg-surface-container-low rounded p-4 text-sm text-on-surface min-h-[80px]">
                {value || (
                  <span className="text-slate-400 italic">{placeholder || 'No registrado'}</span>
                )}
              </div>
            </div>
          ))}
        </div>
        <p className="text-xs text-slate-400 mt-4 italic">
          El D2 usa la descripción del reclamo base. Puede editarla desde la pantalla "Editar Reclamo".
        </p>
      </div>
    </div>
  )
}

function D3Panel({ payload, setPayload }) {
  return (
    <div className="bg-surface-container-lowest p-8 rounded shadow-sm border-l-4 border-primary space-y-6">
      <h2 className="text-lg font-bold">D3 — Acciones de Contención</h2>
      <Field label="Acciones de Contención Inmediatas" required>
        <textarea
          value={payload.d3_containment_actions || ''}
          onChange={(e) => setPayload((p) => ({ ...p, d3_containment_actions: e.target.value }))}
          placeholder="Describa las acciones tomadas para contener el defecto inmediatamente..."
          className={TEXTAREA_CLS}
          required
        />
      </Field>
      <Field label="Fecha de Contención">
        <input
          type="datetime-local"
          value={payload.d3_containment_date || ''}
          onChange={(e) => setPayload((p) => ({ ...p, d3_containment_date: e.target.value }))}
          className={INPUT_CLS}
        />
      </Field>
    </div>
  )
}

function D4Panel({ payload, setPayload }) {
  const isSupplier = payload.is_supplier_issue || false

  return (
    <div className="space-y-6">
      <div className="bg-surface-container-lowest p-8 rounded shadow-sm border-l-4 border-primary space-y-6">
        <h2 className="text-lg font-bold">D4 — Análisis de Causa Raíz</h2>

        <Field label="Causa Raíz Identificada" required>
          <textarea
            value={payload.root_cause || ''}
            onChange={(e) => setPayload((p) => ({ ...p, root_cause: e.target.value }))}
            placeholder="Describa la causa raíz del defecto..."
            className={TEXTAREA_CLS}
            required
          />
        </Field>

        <Field label="Diagrama Ishikawa (Espina de Pescado)">
          <textarea
            value={payload.d4_ishikawa || ''}
            onChange={(e) => setPayload((p) => ({ ...p, d4_ishikawa: e.target.value }))}
            placeholder="Describa las causas identificadas por categoría (Máquina, Método, Material, Mano de obra, Medio ambiente, Medición)..."
            className={TEXTAREA_CLS}
          />
        </Field>

        <Field label="Análisis 5 Porqués">
          <textarea
            value={payload.d4_five_why || ''}
            onChange={(e) => setPayload((p) => ({ ...p, d4_five_why: e.target.value }))}
            placeholder="¿Por qué 1? → ¿Por qué 2? → ... → ¿Por qué 5?"
            className={TEXTAREA_CLS}
          />
        </Field>
      </div>

      {/* Supplier issue toggle */}
      <div className="bg-surface-container-low p-6 rounded border-l-4 border-tertiary">
        <div className="flex items-center gap-3 mb-4">
          <input
            type="checkbox"
            id="is_supplier_issue"
            checked={isSupplier}
            onChange={(e) =>
              setPayload((p) => ({ ...p, is_supplier_issue: e.target.checked }))
            }
            className="w-4 h-4 accent-primary rounded"
          />
          <label htmlFor="is_supplier_issue" className="text-sm font-bold text-on-surface cursor-pointer">
            ¿Es un problema de proveedor?
          </label>
        </div>

        {/* SQE fields — shown only when supplier issue */}
        {isSupplier && (
          <div className="grid grid-cols-2 gap-6 mt-4 animate-[fadeIn_0.2s_ease-in]">
            <Field label="Nombre del SQE" required>
              <input
                value={payload.sqe_name || ''}
                onChange={(e) => setPayload((p) => ({ ...p, sqe_name: e.target.value }))}
                placeholder="Nombre completo del SQE responsable"
                className={INPUT_CLS}
                required
              />
            </Field>
            <Field label="Correo del SQE" required>
              <input
                type="email"
                value={payload.sqe_email || ''}
                onChange={(e) => setPayload((p) => ({ ...p, sqe_email: e.target.value }))}
                placeholder="sqe@proveedor.com"
                className={INPUT_CLS}
                required
              />
            </Field>
            <div className="col-span-2 flex items-start gap-2 text-xs text-tertiary bg-tertiary/5 p-3 rounded">
              <span className="material-symbols-outlined text-sm">info</span>
              Las alertas de SLA se enviarán automáticamente al SQE y a los supervisores correspondientes.
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

function D5Panel({ payload, setPayload }) {
  return (
    <div className="bg-surface-container-lowest p-8 rounded shadow-sm border-l-4 border-primary space-y-6">
      <h2 className="text-lg font-bold">D5 — Acciones Correctivas Permanentes</h2>
      <Field label="Acciones Correctivas" required>
        <textarea
          value={payload.corrective_actions || ''}
          onChange={(e) => setPayload((p) => ({ ...p, corrective_actions: e.target.value }))}
          placeholder="Describa las acciones correctivas permanentes propuestas e implementadas..."
          className={TEXTAREA_CLS}
          required
        />
      </Field>
    </div>
  )
}

function D6Panel({ payload, setPayload }) {
  return (
    <div className="bg-surface-container-lowest p-8 rounded shadow-sm border-l-4 border-primary space-y-6">
      <h2 className="text-lg font-bold">D6 — Implementación y Validación</h2>
      <Field label="Plan de Implementación" required>
        <textarea
          value={payload.d6_implementation || ''}
          onChange={(e) => setPayload((p) => ({ ...p, d6_implementation: e.target.value }))}
          placeholder="Describa cómo se implementaron las acciones correctivas..."
          className={TEXTAREA_CLS}
          required
        />
      </Field>
      <Field label="Resultados de Validación" required>
        <textarea
          value={payload.d6_validation_results || ''}
          onChange={(e) => setPayload((p) => ({ ...p, d6_validation_results: e.target.value }))}
          placeholder="Evidencia de que las acciones correctivas fueron efectivas..."
          className={TEXTAREA_CLS}
          required
        />
      </Field>
    </div>
  )
}

function D7Panel({ payload, setPayload }) {
  return (
    <div className="bg-surface-container-lowest p-8 rounded shadow-sm border-l-4 border-primary space-y-6">
      <h2 className="text-lg font-bold">D7 — Prevención de Recurrencia</h2>
      <Field label="Acciones Preventivas" required>
        <textarea
          value={payload.preventive_actions || ''}
          onChange={(e) => setPayload((p) => ({ ...p, preventive_actions: e.target.value }))}
          placeholder="Acciones para prevenir que el defecto se repita..."
          className={TEXTAREA_CLS}
          required
        />
      </Field>
      <Field label="Acciones Sistémicas">
        <textarea
          value={payload.d7_systemic_actions || ''}
          onChange={(e) => setPayload((p) => ({ ...p, d7_systemic_actions: e.target.value }))}
          placeholder="Cambios en procesos, procedimientos o sistemas para prevenir recurrencia..."
          className={TEXTAREA_CLS}
        />
      </Field>
    </div>
  )
}

function D8Panel({ payload, setPayload }) {
  return (
    <div className="bg-surface-container-lowest p-8 rounded shadow-sm border-l-4 border-primary space-y-6">
      <h2 className="text-lg font-bold">D8 — Reconocimiento del Equipo y Cierre</h2>
      <Field label="Lecciones Aprendidas" required>
        <textarea
          value={payload.d8_lessons_learned || ''}
          onChange={(e) => setPayload((p) => ({ ...p, d8_lessons_learned: e.target.value }))}
          placeholder="Lecciones aprendidas a lo largo del proceso 8D..."
          className={TEXTAREA_CLS}
          required
        />
      </Field>
      <Field label="Reconocimiento del Equipo">
        <textarea
          value={payload.d8_team_recognition || ''}
          onChange={(e) => setPayload((p) => ({ ...p, d8_team_recognition: e.target.value }))}
          placeholder="Reconocimiento a los miembros del equipo por su contribución..."
          className={TEXTAREA_CLS}
        />
      </Field>
    </div>
  )
}

// ─── Evidence uploader ────────────────────────────────────────────────────────

function EvidencePanel({ claim, onRefresh }) {
  const [uploading, setUploading] = useState(false)

  async function handleFileChange(e) {
    const file = e.target.files[0]
    if (!file) return
    setUploading(true)
    try {
      const fd = new FormData()
      fd.append('file', file)
      fd.append('image_type', 'DEFECTO')
      fd.append('sort_order', '0')
      await uploadImage(claim.id, fd)
      await onRefresh()
    } catch {
      alert('Error al subir imagen. Verifique el tipo y tamaño del archivo.')
    } finally {
      setUploading(false)
      e.target.value = ''
    }
  }

  async function handleDelete(imgId) {
    if (!confirm('¿Eliminar esta imagen?')) return
    await deleteImage(claim.id, imgId)
    await onRefresh()
  }

  return (
    <div className="bg-white p-8 rounded shadow-sm border-t-4 border-slate-300">
      <div className="flex items-center gap-2 mb-6">
        <span className="material-symbols-outlined text-tertiary">image</span>
        <h2 className="text-lg font-bold">Evidencia e Imágenes</h2>
      </div>

      <label className="aspect-square border-2 border-dashed border-slate-200 rounded flex flex-col items-center justify-center p-8 bg-slate-50 hover:bg-slate-100 transition-colors cursor-pointer group">
        <div className="w-16 h-16 rounded-full bg-white flex items-center justify-center shadow-sm mb-4 group-hover:scale-110 transition-transform">
          <span className="material-symbols-outlined text-3xl text-slate-400">add_a_photo</span>
        </div>
        <p className="text-sm font-bold text-on-surface text-center">
          {uploading ? 'Subiendo...' : 'Toque para subir imagen'}
        </p>
        <p className="text-[10px] text-slate-400 text-center mt-2 uppercase tracking-widest">
          JPG, PNG, WEBP — máx. 10 MB
        </p>
        <input type="file" accept="image/*" className="hidden" onChange={handleFileChange} />
      </label>

      {claim.images && claim.images.length > 0 && (
        <div className="mt-6 grid grid-cols-2 gap-4">
          {claim.images.map((img) => (
            <div key={img.id} className="relative group aspect-video rounded overflow-hidden">
              <img
                src={`/${img.file_path}`}
                alt={img.caption || 'Evidencia'}
                className="w-full h-full object-cover"
              />
              <div className="absolute inset-0 bg-black/40 opacity-0 group-hover:opacity-100 flex items-center justify-center transition-opacity">
                <button onClick={() => handleDelete(img.id)}>
                  <span className="material-symbols-outlined text-white">delete</span>
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

// ─── Main component ───────────────────────────────────────────────────────────

export default function EightDPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const setActiveClaim = useAppStore((s) => s.setActiveClaim)

  const [claim, setClaim] = useState(null)
  const [slaStatus, setSlaStatus] = useState(null)
  const [payload, setPayload] = useState({})
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  async function load() {
    const [c, s] = await Promise.all([
      getClaim(Number(id)),
      get8DStatus(Number(id)),
    ])
    setClaim(c)
    setSlaStatus(s)
    setActiveClaim(c)
  }

  useEffect(() => {
    load()
  }, [id])

  if (!claim) {
    return (
      <div className="flex items-center justify-center h-64 text-slate-400">
        <span className="material-symbols-outlined animate-spin mr-2">progress_activity</span>
        Cargando reclamo...
      </div>
    )
  }

  const currentStepKey = claim.current_8d_step
  const currentStepIdx = STEPS.findIndex((s) => s.key === currentStepKey)
  const isClosed = claim.status === 'CERRADO'

  function renderStepContent() {
    switch (currentStepKey) {
      case 'D0': return <D0Panel claim={claim} />
      case 'D1': return <D1Panel payload={payload} setPayload={setPayload} />
      case 'D2': return <D2Panel claim={claim} />
      case 'D3': return <D3Panel payload={payload} setPayload={setPayload} />
      case 'D4': return <D4Panel payload={payload} setPayload={setPayload} />
      case 'D5': return <D5Panel payload={payload} setPayload={setPayload} />
      case 'D6': return <D6Panel payload={payload} setPayload={setPayload} />
      case 'D7': return <D7Panel payload={payload} setPayload={setPayload} />
      case 'D8': return <D8Panel payload={payload} setPayload={setPayload} />
      default: return null
    }
  }

  async function handleAdvance() {
    setError('')
    setSuccess('')
    setSaving(true)
    try {
      const result = await advance8DStep(Number(id), payload)
      setSuccess(`Avanzado a ${result.current_8d_step} exitosamente.`)
      setPayload({})
      await load()
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          'Error al avanzar el paso 8D. Verifique los campos requeridos.'
      )
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="flex min-h-screen bg-surface">
      {/* Step sidebar */}
      <aside className="fixed left-64 top-16 bottom-0 w-56 bg-slate-100 flex flex-col py-6 overflow-y-auto border-r border-slate-200 z-30">
        <div className="px-4 py-2 text-slate-400 text-[10px] font-bold uppercase tracking-widest mb-2">
          Pasos del Proceso 8D
        </div>

        {STEPS.map((step, idx) => {
          const isActive = step.key === currentStepKey
          const isCompleted = idx < currentStepIdx
          return (
            <div
              key={step.key}
              className={`flex items-center gap-3 px-6 py-3 text-xs font-bold uppercase transition-all ${
                isActive
                  ? 'bg-white text-red-700 border-l-4 border-red-700 shadow-sm'
                  : isCompleted
                  ? 'text-green-600 border-l-4 border-green-500 pl-5'
                  : 'text-slate-400 hover:text-slate-700'
              }`}
            >
              <span
                className={`material-symbols-outlined text-sm ${
                  isActive ? 'icon-fill' : ''
                }`}
              >
                {isCompleted ? 'check_circle' : step.icon}
              </span>
              <span>{step.label}</span>
            </div>
          )
        })}

        {slaStatus && (
          <div className="mt-auto px-4 mb-4">
            <SlaWidget
              status={slaStatus.sla_3d_status}
              daysTo3d={slaStatus.days_to_3d}
              daysTo8d={slaStatus.days_to_8d}
            />
          </div>
        )}
      </aside>

      {/* Main content */}
      <div className="ml-56 flex-1 flex flex-col min-h-screen">
        {/* Top bar of the 8D view */}
        <header className="sticky top-16 z-20 flex justify-between items-center w-full px-8 h-16 bg-white border-b border-slate-200">
          <div className="flex items-center gap-6">
            <div className="relative w-full max-w-sm">
              <span className="absolute left-3 top-1/2 -translate-y-1/2 material-symbols-outlined text-slate-400 text-sm">
                search
              </span>
              <input
                className="w-full bg-slate-100 border-none rounded py-2 pl-10 pr-4 text-sm focus:ring-2 focus:ring-primary-container"
                placeholder="Buscar No. QIR, Parte o Lote..."
              />
            </div>
          </div>
          <div className="flex items-center gap-3">
            <span className="text-xs font-bold text-slate-500 uppercase tracking-widest">
              {claim.control_number}
            </span>
            {isClosed && (
              <span className="bg-green-100 text-green-700 text-[10px] font-black px-2 py-1 rounded-full uppercase">
                Cerrado
              </span>
            )}
          </div>
        </header>

        {/* Scrollable canvas */}
        <div className="flex-1 overflow-y-auto p-10 pb-32">
          {/* Editorial header */}
          <div className="flex justify-between items-start mb-10">
            <div className="space-y-2">
              <div className="flex items-center gap-3 mb-2">
                <span className="bg-primary-container text-on-primary-container text-[10px] font-black px-2 py-1 rounded uppercase tracking-widest">
                  {claim.department || 'RECLAMO'}
                </span>
                <span className="text-slate-400 font-bold text-sm tracking-widest">
                  {claim.control_number}
                </span>
              </div>
              <h1 className="text-4xl font-extrabold tracking-tight text-on-surface leading-tight">
                {STEPS[currentStepIdx]?.label || currentStepKey}
              </h1>
              <p className="text-slate-500 max-w-2xl font-medium text-sm">
                {claim.defect_title}
              </p>
            </div>

            <div className="bg-surface-container-high p-6 rounded w-64">
              <div className="space-y-3">
                <div>
                  <p className="text-[10px] font-black text-secondary tracking-widest uppercase">
                    Preparado por
                  </p>
                  <p className="text-sm font-bold text-on-surface mt-1">
                    {claim.prepared_by?.full_name || '—'}
                  </p>
                </div>
                <div>
                  <p className="text-[10px] font-black text-secondary tracking-widest uppercase">
                    Paso Actual
                  </p>
                  <p className="text-sm font-bold text-on-surface mt-1">{currentStepKey}</p>
                </div>
                {claim.is_supplier_issue && (
                  <div>
                    <p className="text-[10px] font-black text-secondary tracking-widest uppercase">
                      SQE Asignado
                    </p>
                    <p className="text-sm font-bold text-on-surface mt-1">
                      {claim.sqe_name || '—'}
                    </p>
                    <p className="text-xs text-slate-400">{claim.sqe_email || ''}</p>
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Feedback messages */}
          {error && (
            <div className="mb-6 p-4 bg-error-container text-error text-sm font-bold rounded border-l-4 border-error">
              {error}
            </div>
          )}
          {success && (
            <div className="mb-6 p-4 bg-green-50 text-green-700 text-sm font-bold rounded border-l-4 border-green-500">
              {success}
            </div>
          )}

          {/* Content grid */}
          <div className="grid grid-cols-12 gap-8">
            <div className="col-span-12 lg:col-span-8 space-y-8">
              {renderStepContent()}
            </div>
            <div className="col-span-12 lg:col-span-4 space-y-8">
              <EvidencePanel claim={claim} onRefresh={load} />
            </div>
          </div>
        </div>

        {/* Sticky bottom action bar */}
        <div className="fixed bottom-0 left-64 right-0 h-20 bg-white/90 backdrop-blur-md border-t border-slate-200 z-40 px-10 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <button
              onClick={() => navigate('/dashboard')}
              className="flex items-center gap-2 px-6 py-3 text-xs font-bold text-slate-600 hover:bg-slate-100 rounded transition-colors uppercase tracking-widest"
            >
              <span className="material-symbols-outlined text-sm">arrow_back</span>
              Volver al Dashboard
            </button>
            <div className="h-6 w-px bg-slate-300" />
            <div className="flex items-center gap-2 text-[10px] font-bold text-slate-400 uppercase tracking-widest">
              <span className="material-symbols-outlined text-sm">sync</span>
              Paso actual: {currentStepKey}
            </div>
          </div>

          <div className="flex items-center gap-4">
            <button
              onClick={() => navigate(`/claims/${id}/edit`)}
              className="px-8 py-3 bg-slate-200 text-slate-700 text-xs font-bold rounded hover:bg-slate-300 transition-colors uppercase tracking-widest"
            >
              Editar Datos
            </button>
            {!isClosed && (
              <button
                onClick={handleAdvance}
                disabled={saving}
                className="px-10 py-3 bg-gradient-to-r from-primary to-primary-container text-white text-xs font-black rounded shadow-lg shadow-red-700/20 hover:scale-105 active:scale-95 transition-all uppercase tracking-widest flex items-center gap-3 disabled:opacity-60"
              >
                {saving ? (
                  <>
                    <span className="material-symbols-outlined animate-spin text-sm">
                      progress_activity
                    </span>
                    Guardando...
                  </>
                ) : (
                  <>
                    Confirmar {currentStepKey}
                    <span className="material-symbols-outlined text-sm">arrow_forward</span>
                  </>
                )}
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
