import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { ErrorMessage, Loading, PageTitle, Priority, Status, statuses, formatDate } from '../ui'

export function TicketPage() {
  const { id } = useParams()
  return <TicketDetail key={id} id={id} />
}

function TicketDetail({ id }) {
  const { user } = useAuth()
  const admin = user.role === 'Администратор'
  const applicant = user.role === 'Заявитель'
  const [ticket, setTicket] = useState(null)
  const [comments, setComments] = useState([])
  const [events, setEvents] = useState([])
  const [operators, setOperators] = useState([])
  const [operatorId, setOperatorId] = useState('')
  const [text, setText] = useState('')
  const [subject, setSubject] = useState('')
  const [description, setDescription] = useState('')
  const [editing, setEditing] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [loading, setLoading] = useState(true)
  const [revision, setRevision] = useState(0)
  const path = '/tickets/' + id + '/'

  useEffect(() => {
    let active = true
    setLoading(true)
    setError('')
    Promise.all([api(path), api(path + 'comments/'), api(path + 'events/'), admin ? api('/tickets/operators/') : Promise.resolve([])])
      .then(([item, notes, history, staff]) => {
        if (!active) return
        setTicket(item); setComments(notes); setEvents(history); setOperators(staff)
        setOperatorId(item.assignee ? String(item.assignee) : '')
        setSubject(item.subject); setDescription(item.description)
      }).catch(err => { if (active) { setError(err.message); setTicket(null) } })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [id, admin, revision])

  async function mutate(url, method, body, done) {
    setBusy(true); setError('')
    try {
      await api(url, { method, body })
      done?.()
      setRevision(x => x + 1)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const back = applicant ? '/tickets' : '/queue'
  if (loading) return <Loading />
  if (!ticket) return <><Link className="secondary" to={back}>← К списку</Link><ErrorMessage message={error} retry={() => setRevision(x => x + 1)} /></>

  const canManage = admin || (user.role === 'Исполнитель' && ticket.assignee === user.id)
  const canEdit = applicant && ticket.applicant === user.id && ticket.status === 'new'
  const closed = ticket.status === 'closed'
  const nextStatus = canManage ? ticket.status === 'new' ? 'in_progress' : ticket.status === 'in_progress' ? 'closed' : admin ? 'in_progress' : null : null

  return <>
    <PageTitle eyebrow={'ОБРАЩЕНИЕ #' + ticket.id} title={ticket.subject} description={ticket.category_name + ' · Создано ' + formatDate(ticket.created_at)} action={<Link className="secondary" to={back}>← К списку</Link>} />
    <ErrorMessage message={error} />
    <div className="detail-grid">
      <div className="detail-main">
        <section className="panel">
          <div className="panel-heading"><h2>Описание обращения</h2>{canEdit && <button className="secondary" onClick={() => setEditing(!editing)}>{editing ? 'Отмена' : 'Редактировать'}</button>}</div>
          {editing && canEdit ? <form className="form" onSubmit={e => { e.preventDefault(); if (!subject.trim() || !description.trim()) { setError('Заполните тему и описание.'); return } mutate(path, 'PATCH', { subject: subject.trim(), description: description.trim() }, () => setEditing(false)) }}>
            <label>Тема<input value={subject} onChange={e => setSubject(e.target.value)} maxLength={200} required /></label>
            <label>Описание<textarea value={description} onChange={e => setDescription(e.target.value)} required rows={5} /></label>
            <button className="primary" disabled={busy}>Сохранить</button>
          </form> : <p className="description">{ticket.description}</p>}
        </section>
        <section className="panel">
          <div className="panel-heading"><h2>Комментарии <span className="count">{comments.length}</span></h2></div>
          {comments.length ? comments.map(note => <article className="comment" key={note.id}><div className="comment-head"><strong>{note.author_name}</strong><time>{formatDate(note.created_at)}</time></div><p>{note.text}</p></article>) : <p className="muted">Комментариев пока нет.</p>}
          {closed ? <div className="notice">Обращение закрыто. Новые комментарии недоступны.</div> : <form className="form" onSubmit={e => { e.preventDefault(); if (text.trim()) mutate(path + 'comments/', 'POST', { text: text.trim() }, () => setText('')) }}>
            <label>Ваш комментарий<textarea rows={3} value={text} onChange={e => setText(e.target.value)} required placeholder="Напишите сообщение…" /></label>
            <button className="primary" disabled={busy || !text.trim()}>Отправить комментарий</button>
          </form>}
        </section>
        <section className="panel">
          <div className="panel-heading"><h2>История обращения</h2></div>
          <div className="timeline">
            <article><strong>Обращение создано</strong><p>{ticket.applicant_name} · {formatDate(ticket.created_at)}</p></article>
            {events.map(event => <article key={event.id}><strong>{event.event_type === 'assignment' ? 'Назначение: ' + (event.old_assignee_name || 'не назначен') + ' → ' + (event.new_assignee_name || 'не назначен') : statuses[event.old_status] + ' → ' + statuses[event.new_status]}</strong><p>{event.actor_name} · {formatDate(event.created_at)}</p></article>)}
          </div>
        </section>
      </div>
      <div className="detail-side">
        <section className="panel"><h2>Сведения</h2><dl className="details">
          <dt>Статус</dt><dd><Status value={ticket.status} /></dd><dt>Приоритет</dt><dd><Priority value={ticket.priority} /></dd>
          <dt>Заявитель</dt><dd>{ticket.applicant_name}</dd><dt>Исполнитель</dt><dd>{ticket.assignee_name || 'Не назначен'}</dd>
          <dt>Срок реакции</dt><dd>{formatDate(ticket.response_deadline)} {ticket.is_overdue && <span className="overdue">Просрочено</span>}</dd>
        </dl></section>
        {canManage && (nextStatus || (admin && !closed)) && <section className="panel form">
          <h2>Управление</h2>
          {admin && !closed && <form className="form" onSubmit={e => { e.preventDefault(); mutate(path + 'assign/', 'POST', { assignee: Number(operatorId) }) }}>
            <label>Исполнитель<select value={operatorId} onChange={e => setOperatorId(e.target.value)} required><option value="">Выберите сотрудника</option>{operators.map(person => <option key={person.id} value={person.id}>{person.username}</option>)}</select></label>
            <button className="secondary" disabled={busy || !operatorId || Number(operatorId) === ticket.assignee}>Назначить исполнителя</button>
          </form>}
          {nextStatus && <button className="primary" disabled={busy} onClick={() => mutate(path, 'PATCH', { status: nextStatus })}>{closed ? 'Открыть повторно' : nextStatus === 'closed' ? 'Закрыть обращение' : 'Взять в работу'}</button>}
        </section>}
      </div>
    </div>
  </>
}
