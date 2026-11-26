import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { allCategories, api } from '../api'
import { ErrorMessage, Loading, PageTitle, priorities } from '../ui'

function defaultDeadline() {
  const date = new Date(Date.now() + 86400000)
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16)
}

export function CreatePage() {
  const navigate = useNavigate()
  const [categories, setCategories] = useState(null)
  const [form, setForm] = useState({ category: '', subject: '', description: '', priority: 'medium', response_deadline: defaultDeadline() })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [revision, setRevision] = useState(0)

  useEffect(() => {
    let active = true
    setError('')
    allCategories().then(items => { if (active) setCategories(items) }).catch(err => { if (active) setError(err.message) })
    return () => { active = false }
  }, [revision])

  function change(event) {
    setForm(old => ({ ...old, [event.target.name]: event.target.value }))
  }

  async function submit(event) {
    event.preventDefault()
    setError('')
    if (!form.subject.trim() || !form.description.trim() || !form.category) { setError('Заполните обязательные поля.'); return }
    const deadline = new Date(form.response_deadline)
    if (!Number.isFinite(deadline.getTime()) || deadline <= new Date()) { setError('Укажите срок реакции в будущем.'); return }
    setBusy(true)
    try {
      const ticket = await api('/tickets/', { method: 'POST', body: { ...form, category: Number(form.category), subject: form.subject.trim(), description: form.description.trim(), response_deadline: deadline.toISOString() } })
      navigate('/tickets/' + ticket.id, { replace: true })
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return <>
    <PageTitle eyebrow="ОБРАЩЕНИЯ / СОЗДАНИЕ" title="Новое обращение" description="Опишите проблему, чтобы команда могла быстрее её решить." action={<Link className="secondary" to="/tickets">← К списку</Link>} />
    <section className="panel form-panel">
      <div className="panel-heading"><h2>Данные обращения</h2><span className="muted">* обязательные поля</span></div>
      <ErrorMessage message={error} retry={!categories ? () => setRevision(x => x + 1) : undefined} />
      {!categories && !error ? <Loading /> : <form className="form" onSubmit={submit}>
        <label>Тема *<input name="subject" value={form.subject} onChange={change} placeholder="Кратко опишите вопрос" maxLength={200} required /></label>
        <div className="form-grid"><label>Категория *<select name="category" value={form.category} onChange={change} required><option value="">Выберите категорию</option>{categories?.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
        <label>Приоритет<select name="priority" value={form.priority} onChange={change}>{Object.entries(priorities).map(([key, label]) => <option key={key} value={key}>{label}</option>)}</select></label></div>
        <label>Описание *<textarea name="description" value={form.description} onChange={change} rows={7} placeholder="Что произошло? Какой результат ожидали?" required /></label>
        <label>Срок реакции *<input name="response_deadline" type="datetime-local" value={form.response_deadline} onChange={change} required /></label>
        <div className="form-actions"><Link className="secondary" to="/tickets">Отмена</Link><button className="primary" disabled={busy || !categories?.length}>{busy ? 'Отправка…' : 'Создать обращение'}</button></div>
      </form>}
    </section>
  </>
}
