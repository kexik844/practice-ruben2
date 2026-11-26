export const statuses = { new: 'Новая', in_progress: 'В работе', closed: 'Закрыта' }
export const priorities = { low: 'Низкий', medium: 'Средний', high: 'Высокий' }

export function formatDate(value) {
  return value ? new Intl.DateTimeFormat('ru-RU', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value)) : '—'
}

export function Status({ value }) {
  return <span className={'pill status-' + value}>{statuses[value] || value}</span>
}

export function Priority({ value }) {
  return <span className={'pill priority-' + value}>{priorities[value] || value}</span>
}

export function ErrorMessage({ message, retry }) {
  return message ? <div className="error" role="alert">{message}{retry && <button className="secondary" onClick={retry}>Повторить</button>}</div> : null
}

export function Loading() {
  return <div className="loading" role="status">Загрузка данных…</div>
}

export function PageTitle({ eyebrow, title, description, action }) {
  return <header className="page-title">
    <div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div>
    {action}
  </header>
}
