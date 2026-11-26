import { useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth'
import { publicApi } from '../api'
import { ErrorMessage, Loading } from '../ui'

export function LoginPage() {
  const { user, loading, login } = useAuth()
  const navigate = useNavigate()
  const [register, setRegister] = useState(false)
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (loading) return <main className="center"><Loading /></main>
  if (user) return <Navigate to="/" replace />

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      if (register) await publicApi('/register/', { method: 'POST', body: { username: username.trim(), password } })
      const profile = await login(username.trim(), password)
      setPassword('')
      navigate(profile.role === 'Заявитель' ? '/tickets' : '/queue', { replace: true })
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return <main className="login-layout">
    <section className="login-intro">
      <div className="brand"><span className="brand-mark">S</span> Support Desk</div>
      <div><div className="eyebrow">ЕДИНЫЙ ЦЕНТР ПОДДЕРЖКИ</div><h1>Каждое обращение под контролем.</h1><p>Создавайте заявки, следите за их статусом и общайтесь с командой поддержки в одном месте.</p></div>
      <div className="intro-foot">Учебная практика УП.05 · 2026</div>
    </section>
    <section className="login-panel">
      <form className="login-form" onSubmit={submit}>
        <div className="eyebrow">ЛИЧНЫЙ КАБИНЕТ</div>
        <h1>{register ? 'Регистрация' : 'Вход в систему'}</h1>
        <p className="muted">{register ? 'Создайте учётную запись заявителя.' : 'Введите данные своей учётной записи.'}</p>
        <ErrorMessage message={error} />
        <label>Логин<input name="username" autoComplete="username" value={username} onChange={e => setUsername(e.target.value)} required maxLength={150} /></label>
        <label>Пароль<input name="password" type="password" autoComplete={register ? 'new-password' : 'current-password'} value={password} onChange={e => setPassword(e.target.value)} required /></label>
        <button className="primary" disabled={busy}>{busy ? 'Подождите…' : register ? 'Создать аккаунт' : 'Войти'}</button>
        <button type="button" className="text-button" disabled={busy} onClick={() => { setRegister(!register); setError(''); setPassword('') }}>{register ? 'Уже есть аккаунт? Войти' : 'Нет аккаунта? Зарегистрироваться'}</button>
      </form>
    </section>
  </main>
}
