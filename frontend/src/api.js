const KEY = 'support-desk.tokens'
let refreshPromise = null
let generation = 0

export function tokens() {
  try {
    return JSON.parse(sessionStorage.getItem(KEY)) || null
  } catch {
    return null
  }
}

export function setSession(pair) {
  generation++
  refreshPromise = null
  sessionStorage.setItem(KEY, JSON.stringify(pair))
}

export function clearSession() {
  generation++
  refreshPromise = null
  sessionStorage.removeItem(KEY)
  window.dispatchEvent(new Event('session-ended'))
}

export class ApiError extends Error {
  constructor(status, data) {
    const message = typeof data === 'string' ? data : Object.entries(data || {})
      .map(([key, value]) => (key === 'detail' || key === 'non_field_errors' ? '' : key + ': ') +
        (Array.isArray(value) ? value.join(', ') : String(value))).join(' · ')
    super(message || 'Ошибка сервера (' + status + ')')
    this.status = status
  }
}

async function send(path, options = {}, access = null) {
  let response
  try {
    response = await fetch('/api' + path, {
      method: options.method || 'GET',
      signal: options.signal,
      headers: {
        Accept: 'application/json',
        ...(options.body !== undefined ? { 'Content-Type': 'application/json' } : {}),
        ...(access ? { Authorization: 'Bearer ' + access } : {})
      },
      body: options.body === undefined ? undefined : JSON.stringify(options.body)
    })
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new ApiError(0, 'Нет связи с сервером. Проверьте подключение и повторите.')
  }
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const friendly = { 401: 'Не удалось подтвердить авторизацию.', 403: 'Недостаточно прав.', 404: 'Обращение не найдено или недоступно.', 429: 'Слишком много попыток. Повторите позже.', 500: 'Ошибка сервера. Повторите позже.' }
    throw new ApiError(response.status, response.status >= 500 || response.status === 404 ? friendly[response.status] || 'Ошибка сервера.' : data || friendly[response.status])
  }
  return data
}

async function refresh() {
  if (refreshPromise) return refreshPromise
  const current = generation
  const pair = tokens()
  if (!pair?.refresh) {
    clearSession()
    throw new ApiError(401, 'Сессия закончилась. Войдите снова.')
  }
  const pending = send('/token/refresh/', { method: 'POST', body: { refresh: pair.refresh } })
    .then(next => {
      if (current !== generation) throw new ApiError(401, 'Сессия изменилась.')
      sessionStorage.setItem(KEY, JSON.stringify({ access: next.access, refresh: next.refresh || pair.refresh }))
      return next.access
    })
    .catch(error => {
      if (current === generation && [400, 401, 403].includes(error.status)) clearSession()
      throw error
    })
    .finally(() => {
      if (refreshPromise === pending) refreshPromise = null
    })
  refreshPromise = pending
  return pending
}

export function publicApi(path, options) {
  return send(path, options)
}

export async function api(path, options = {}) {
  const current = generation
  const access = tokens()?.access
  try {
    return await send(path, options, access)
  } catch (error) {
    if (error.status !== 401 || current !== generation) throw error
    const latest = tokens()?.access
    const next = latest && latest !== access ? latest : await refresh()
    if (current !== generation) throw new ApiError(401, 'Сессия изменилась.')
    try {
      return await send(path, options, next)
    } catch (retryError) {
      if (retryError.status === 401 && current === generation) clearSession()
      throw retryError
    }
  }
}

export async function allCategories() {
  const result = []
  let page = 1
  while (true) {
    const data = await api('/categories/?page=' + page)
    result.push(...data.results)
    if (!data.next) return result
    page++
  }
}
