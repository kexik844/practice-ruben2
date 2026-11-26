import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { ErrorMessage, Loading, PageTitle, Status, Priority, statuses, priorities, formatDate } from '../ui'

export function TicketsPage({ queue = false }) {
  const { user } = useAuth()
  const [params, setParams] = useSearchParams()
  const query = params.toString()
  const [data, setData] = useState(null)
  const [summary, setSummary] = useState(null)
  const [error, setError] = useState('')
  const [summaryError, setSummaryError] = useState('')
  const [loading, setLoading] = useState(true)
  const [revision, setRevision] = useState(0)

  useEffect(() => {
    let active = true
    setLoading(true)
    setError('')
    api('/tickets/?' + query).then(result => { if (active) setData(result) })
      .catch(err => { if (active) { setError(err.message); setData(null) } })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [query, revision])

  useEffect(() => {
    let active = true
    setSummaryError('')
    api('/tickets/summary/').then(result => { if (active) setSummary(result) })
      .catch(err => { if (active) setSummaryError(err.message) })
    return () => { active = false }
  }, [revision])

  function change(key, value) {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    if (key !== 'page') next.delete('page')
    setParams(next, { replace: key === 'search' })
  }

  const page = Number(params.get('page') || 1)
  return <>
    <PageTitle eyebrow="ОБРАЩЕНИЯ / ОБЗОР" title={queue ? 'Очередь обработки' : 'Мои обращения'}
      description={queue ? user.role === 'Администратор' ? 'Распределяйте заявки и управляйте обработкой.' : 'Работайте с назначенными вам заявками.' : 'Отслеживайте ход решения ваших вопросов.'}
      action={!queue && <Link className="primary" to="/tickets/new">＋ Новое обращение</Link>} />
    <ErrorMessage message={summaryError} retry={() => setRevision(x => x + 1)} />
    {summary && <section className="metrics" aria-label="Сводка обращений">
      {[['Всего', summary.total], ...Object.entries(statuses).map(([key, label]) => [label, summary.status[key]])].map(([label, value]) =>
        <div className="metric" key={label}><span>{label}</span><strong>{value}</strong></div>)}
    </section>}
    {summary && <section className="priority-summary"><strong>По приоритету</strong>{Object.entries(priorities).map(([key, label]) => <span key={key}>{label}: <b>{summary.priority[key]}</b></span>)}</section>}
    <section className="panel">
      <div className="panel-heading"><h2>Список обращений</h2><button className="secondary" onClick={() => setRevision(x => x + 1)}>Обновить</button></div>
      <div className="filters">
        <label>Поиск<input type="search" placeholder="По теме обращения" value={params.get('search') || ''} onChange={e => change('search', e.target.value)} /></label>
        <label>Статус<select value={params.get('status') || ''} onChange={e => change('status', e.target.value)}><option value="">Все статусы</option>{Object.entries(statuses).map(([key, value]) => <option key={key} value={key}>{value}</option>)}</select></label>
        <label>Приоритет<select value={params.get('priority') || ''} onChange={e => change('priority', e.target.value)}><option value="">Все приоритеты</option>{Object.entries(priorities).map(([key, value]) => <option key={key} value={key}>{value}</option>)}</select></label>
        <button className="secondary" onClick={() => setParams({})}>Сбросить</button>
      </div>
      <ErrorMessage message={error} retry={() => setRevision(x => x + 1)} />
      {loading ? <Loading /> : data && <>
        {data.results.length === 0 ? <div className="empty">Обращения не найдены. Измените фильтры или создайте новое обращение.</div> : <div className="ticket-list">
          {data.results.map(ticket => <Link className="ticket-row" key={ticket.id} to={'/tickets/' + ticket.id}>
            <div className="ticket-main"><span className="ticket-number">#{ticket.id} · {ticket.category_name}</span><strong>{ticket.subject}</strong><span>{queue ? 'Заявитель: ' + ticket.applicant_name : 'Исполнитель: ' + (ticket.assignee_name || 'не назначен')}</span></div>
            <div className="ticket-badges"><Status value={ticket.status} /><Priority value={ticket.priority} /></div>
            <div className="ticket-date">{formatDate(ticket.created_at)} {ticket.is_overdue && <span className="overdue">Просрочено</span>}</div>
            <span className="row-arrow">→</span>
          </Link>)}
        </div>}
        <footer className="pagination"><span>Найдено: {data.count} · Страница {page} из {Math.max(1, Math.ceil(data.count / 5))}</span><div><button className="secondary" disabled={!data.previous} onClick={() => change('page', String(page - 1))}>Назад</button><button className="secondary" disabled={!data.next} onClick={() => change('page', String(page + 1))}>Далее</button></div></footer>
      </>}
    </section>
  </>
}
