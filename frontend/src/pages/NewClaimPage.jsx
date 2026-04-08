import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { createClaim, updateClaim, getClaim } from '../api/claims'
import { listUsers } from '../api/auth'

const DEPARTMENTS = ['JBD', 'EMD', 'SUPPLY', 'MMD', 'STAMP']
const Claims = ['Oficial', 'No Oficial', 'Informativa', 'Garantia']

const EMPTY_FORM = {
  control_number: '',
  department: '',
  defect_title: '',
  defect_description: '',
  is_official: false,
  customer_qir_number: '',
  yazaki_part_number: '',
  label_part_number: '',
  product_line: '',
  plant_sequence: '',
  customer_plant: '',
  customer_complaint: '',
  manufacturing_date: '',
  defect_detected_date: '',
  reviewed_by_id: '',
  approved_by_id: '',
}

function Field({ label, required, children }) {
  return (
    <div className="space-y-2">
      <label className="text-[10px] font-black text-slate-500 uppercase tracking-widest">
        {label} {required && <span className="text-error">*</span>}
      </label>
      {children}
    </div>
  )
}

const INPUT_CLS =
  'w-full bg-surface-container-low border-none rounded p-4 text-sm focus:ring-2 focus:ring-primary text-on-surface placeholder:text-slate-400'

export default function NewClaimPage() {
  const navigate = useNavigate()
  const { id } = useParams()
  const isEdit = Boolean(id)

  const [form, setForm] = useState(EMPTY_FORM)
  const [supervisors, setSupervisors] = useState([])
  const [gerentes, setGerentes] = useState([])
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    listUsers().then((users) => {
      setSupervisors(users.filter((u) => ['SUPERVISOR', 'GERENTE'].includes(u.role)))
      setGerentes(users.filter((u) => u.role === 'GERENTE'))
    })

    if (isEdit) {
      getClaim(Number(id)).then((claim) => {
        setForm({
          control_number: claim.control_number || '',
          department: claim.department || '',
          defect_title: claim.defect_title || '',
          defect_description: claim.defect_description || '',
          is_official: claim.is_official || false,
          customer_qir_number: claim.customer_qir_number || '',
          yazaki_part_number: claim.yazaki_part_number || '',
          label_part_number: claim.label_part_number || '',
          product_line: claim.product_line || '',
          plant_sequence: claim.plant_sequence || '',
          customer_plant: claim.customer_plant || '',
          customer_complaint: claim.customer_complaint || '',
          manufacturing_date: claim.manufacturing_date
            ? claim.manufacturing_date.substring(0, 16)
            : '',
          defect_detected_date: claim.defect_detected_date
            ? claim.defect_detected_date.substring(0, 16)
            : '',
          reviewed_by_id: claim.reviewed_by?.id || '',
          approved_by_id: claim.approved_by?.id || '',
        })
      })
    }
  }, [id, isEdit])

  function set(field, value) {
    setForm((f) => ({ ...f, [field]: value }))
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')

    if (!form.department) {
      setError('El campo Departamento es obligatorio.')
      return
    }

    setSaving(true)
    try {
      const payload = {
        ...form,
        is_official: form.is_official,
        reviewed_by_id: form.reviewed_by_id ? Number(form.reviewed_by_id) : null,
        approved_by_id: form.approved_by_id ? Number(form.approved_by_id) : null,
        manufacturing_date: form.manufacturing_date || null,
        defect_detected_date: form.defect_detected_date || null,
        improvement_actions: [],
      }

      if (isEdit) {
        await updateClaim(Number(id), payload)
      } else {
        await createClaim(payload)
      }
      navigate('/dashboard')
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          'Error al guardar el reclamo. Verifique los datos e intente de nuevo.'
      )
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="px-10 py-10 pb-32">
      {/* Page Header */}
      <div className="mb-10">
        <button
          onClick={() => navigate('/dashboard')}
          className="flex items-center gap-2 text-xs font-bold text-slate-500 hover:text-slate-900 uppercase tracking-widest mb-6 transition-colors"
        >
          <span className="material-symbols-outlined text-sm">arrow_back</span>
          Volver al Dashboard
        </button>
        <h1 className="text-4xl font-extrabold tracking-tight text-on-surface">
          {isEdit ? 'Editar Reclamo QIR' : 'Nuevo Reclamo QIR'}
        </h1>
        <p className="text-slate-500 mt-2">
          Complete todos los campos requeridos para registrar el incidente de calidad.
        </p>
      </div>

      {error && (
        <div className="mb-6 p-4 bg-error-container text-error text-sm font-bold rounded border-l-4 border-error">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit}>
        <div className="grid grid-cols-12 gap-8">
          {/* Left column */}
          <div className="col-span-12 lg:col-span-8 space-y-8">

            {/* Identification */}
            <div className="bg-surface-container-lowest p-8 rounded shadow-sm border-l-4 border-primary">
              <div className="flex items-center gap-2 mb-6">
                <span className="material-symbols-outlined text-primary">badge</span>
                <h2 className="text-lg font-bold text-on-surface">Identificación del Reclamo</h2>
              </div>
              <div className="grid grid-cols-2 gap-6">
                <Field label="Número de Control" required>
                  <input
                    required
                    disabled={isEdit}
                    value={form.control_number}
                    onChange={(e) => set('control_number', e.target.value)}
                    placeholder="Ej. QIR-2024-001"
                    className={INPUT_CLS + (isEdit ? ' opacity-60 cursor-not-allowed' : '')}
                  />
                </Field>
                 <Field label="Tipo de Queja" required>
                  <select
                    required
                    value={form.Claims}
                    onChange={(e) => set('claims', e.target.value)}
                    className={INPUT_CLS}
                  >
                    <option value="">Seleccione un tipo de queja</option>
                    {Claims.map((claim) => (
                      <option key={claim} value={claim}>{claim}</option>
                    ))}
                  </select>
                </Field>

                <Field label="Departamento" required>
                  <select
                    required
                    value={form.department}
                    onChange={(e) => set('department', e.target.value)}
                    className={INPUT_CLS}
                  >
                    <option value="">Seleccione un departamento</option>
                    {DEPARTMENTS.map((d) => (
                      <option key={d} value={d}>{d}</option>
                    ))}
                  </select>
                </Field>
                

                <Field label="No. QIR del Cliente">
                  <input
                    value={form.customer_qir_number}
                    onChange={(e) => set('customer_qir_number', e.target.value)}
                    placeholder="Número de QIR del cliente"
                    className={INPUT_CLS}
                  />
                </Field>

                <Field label="Planta del Cliente">
                  <input
                    value={form.customer_plant}
                    onChange={(e) => set('customer_plant', e.target.value)}
                    placeholder="Nombre de la planta"
                    className={INPUT_CLS}
                  />
                </Field>

                <Field label="No. Parte Yazaki">
                  <input
                    value={form.yazaki_part_number}
                    onChange={(e) => set('yazaki_part_number', e.target.value)}
                    placeholder="Número de parte Yazaki"
                    className={INPUT_CLS}
                  />
                </Field>

                <Field label="No. Parte Cliente">
                  <input
                    value={form.label_part_number}
                    onChange={(e) => set('label_part_number', e.target.value)}
                    placeholder="Número de etiqueta"
                    className={INPUT_CLS}
                  />
                </Field>

                <Field label="Línea de Producto">
                  <input
                    value={form.product_line}
                    onChange={(e) => set('product_line', e.target.value)}
                    placeholder="Línea de producción"
                    className={INPUT_CLS}
                  />
                </Field>

                <Field label="Fecha de Fabricación">
                  <input
                    type="datetime-local"
                    value={form.manufacturing_date}
                    onChange={(e) => set('manufacturing_date', e.target.value)}
                    className={INPUT_CLS}
                  />
                </Field>

                <Field label="Fecha de Detección del Defecto">
                  <input
                    type="datetime-local"
                    value={form.defect_detected_date}
                    onChange={(e) => set('defect_detected_date', e.target.value)}
                    className={INPUT_CLS}
                  />
                </Field>
              </div>

              {/* Official toggle */}
              <div className="mt-6 flex items-center gap-3">
                <input
                  type="checkbox"
                  id="is_official"
                  checked={form.is_official}
                  onChange={(e) => set('is_official', e.target.checked)}
                  className="w-4 h-4 accent-primary rounded"
                />
                <label htmlFor="is_official" className="text-sm font-bold text-on-surface cursor-pointer">
                  Reclamo oficial (requiere aprobación de Gerente)
                </label>
              </div>
            </div>

            {/* Problem description */}
            <div className="bg-surface-container-lowest p-8 rounded shadow-sm border-l-4 border-error">
              <div className="flex items-center gap-2 mb-6">
                <span className="material-symbols-outlined text-error">error_outline</span>
                <h2 className="text-lg font-bold text-on-surface">Descripción del Defecto</h2>
              </div>
              <div className="space-y-6">
                <Field label="Título del Defecto" required>
                  <input
                    required
                    value={form.defect_title}
                    onChange={(e) => set('defect_title', e.target.value)}
                    placeholder="Resumen breve del defecto encontrado"
                    className={INPUT_CLS}
                  />
                </Field>
                <Field label="Descripción Detallada del Defecto" required>
                  <textarea
                    required
                    rows={5}
                    value={form.defect_description}
                    onChange={(e) => set('defect_description', e.target.value)}
                    placeholder="Describa el defecto en detalle: síntomas, condiciones, impacto observado..."
                    className={INPUT_CLS}
                  />
                </Field>
                <Field label="Queja del Cliente">
                  <textarea
                    rows={3}
                    value={form.customer_complaint}
                    onChange={(e) => set('customer_complaint', e.target.value)}
                    placeholder="Descripción de la queja tal como la reportó el cliente"
                    className={INPUT_CLS}
                  />
                </Field>
              </div>
            </div>
          </div>

          {/* Right column — signatories */}
          <div className="col-span-12 lg:col-span-4 space-y-8">
            <div className="bg-white p-8 rounded shadow-sm border-t-4 border-slate-300">
              <div className="flex items-center gap-2 mb-6">
                <span className="material-symbols-outlined text-tertiary">people</span>
                <h2 className="text-lg font-bold text-on-surface">Firmantes</h2>
              </div>
              <div className="space-y-6">
                <Field label="Revisado por">
                  <select
                    value={form.reviewed_by_id}
                    onChange={(e) => set('reviewed_by_id', e.target.value)}
                    className={INPUT_CLS}
                  >
                    <option value="">— Sin asignar —</option>
                    {supervisors.map((u) => (
                      <option key={u.id} value={u.id}>{u.full_name} ({u.role})</option>
                    ))}
                  </select>
                </Field>
                <Field label="Aprobado por">
                  <select
                    value={form.approved_by_id}
                    onChange={(e) => set('approved_by_id', e.target.value)}
                    className={INPUT_CLS}
                  >
                    <option value="">— Sin asignar —</option>
                    {gerentes.map((u) => (
                      <option key={u.id} value={u.id}>{u.full_name}</option>
                    ))}
                  </select>
                </Field>
              </div>
            </div>

            {/* Info panel */}
            <div className="bg-surface-container-low p-6 rounded">
              <div className="flex items-center gap-2 mb-4">
                <span className="material-symbols-outlined text-slate-500 icon-fill">info</span>
                <h3 className="text-xs font-black text-on-surface uppercase tracking-widest">
                  Información SLA
                </h3>
              </div>
              <ul className="space-y-3">
                <li className="flex items-start gap-3 text-xs text-slate-600 leading-relaxed">
                  <span className="material-symbols-outlined text-sm text-green-600 icon-fill">check_circle</span>
                  Al crear el reclamo se calculan automáticamente las fechas SLA:
                  3D (24 horas) y 8D (15 días).
                </li>
                <li className="flex items-start gap-3 text-xs text-slate-600 leading-relaxed">
                  <span className="material-symbols-outlined text-sm text-green-600 icon-fill">check_circle</span>
                  El campo <strong>Departamento</strong> es obligatorio para la clasificación
                  y los filtros del dashboard.
                </li>
                <li className="flex items-start gap-3 text-xs text-slate-600 leading-relaxed">
                  <span className="material-symbols-outlined text-sm text-slate-300">radio_button_unchecked</span>
                  Las alertas SLA se envían automáticamente cuando el plazo está a ≤3 días.
                </li>
              </ul>
            </div>
          </div>
        </div>

        {/* Sticky bottom action bar */}
        <div className="fixed bottom-0 left-64 right-0 h-20 bg-white/90 backdrop-blur-md border-t border-slate-200 z-40 px-10 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <button
              type="button"
              onClick={() => navigate('/dashboard')}
              className="flex items-center gap-2 px-6 py-3 text-xs font-bold text-slate-600 hover:bg-slate-100 rounded transition-colors uppercase tracking-widest"
            >
              <span className="material-symbols-outlined text-sm">arrow_back</span>
              Cancelar
            </button>
          </div>
          <div className="flex items-center gap-4">
            <button
              type="submit"
              disabled={saving}
              className="px-10 py-3 bg-gradient-to-r from-primary to-primary-container text-white text-xs font-black rounded shadow-lg shadow-red-700/20 hover:scale-105 active:scale-95 transition-all uppercase tracking-widest flex items-center gap-3 disabled:opacity-60"
            >
              {saving ? (
                <>
                  <span className="material-symbols-outlined animate-spin text-sm">progress_activity</span>
                  Guardando...
                </>
              ) : (
                <>
                  {isEdit ? 'Actualizar Reclamo' : 'Crear Reclamo'}
                  <span className="material-symbols-outlined text-sm">arrow_forward</span>
                </>
              )}
            </button>
          </div>
        </div>
      </form>
    </div>
  )
}
