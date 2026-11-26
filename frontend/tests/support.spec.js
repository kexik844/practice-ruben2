import { test, expect } from '@playwright/test'

const PASSWORD = 'DemoPass123!'
const TOKEN_KEY = 'support-desk.tokens'
const screenshotDir = 'test-results/screenshots'

async function login(page, name = 'applicant') {
  await page.goto('/login')
  await page.getByLabel('Логин').fill(name)
  await page.getByLabel('Пароль').fill(PASSWORD)
  await page.getByRole('button', { name: 'Войти', exact: true }).click()
  await expect(page.getByRole('heading', { name: name.startsWith('applicant') ? 'Мои обращения' : 'Очередь обработки' })).toBeVisible()
}

async function logout(page) {
  await page.getByRole('button', { name: 'Выйти', exact: true }).click()
  await expect(page).toHaveURL(/\/login$/)
}

async function firstTicket(page) {
  const link = page.locator('.ticket-row').first()
  await expect(link).toBeVisible()
  await link.click()
  await expect(page.getByRole('heading', { name: 'История обращения' })).toBeVisible()
}

async function fillTicket(page, subject) {
  await page.getByRole('link', { name: 'Новое обращение' }).click()
  await page.getByLabel('Тема *').fill(subject)
  await expect(page.locator('select[name="category"] option').nth(1)).toBeAttached()
  await page.getByLabel('Категория *').selectOption({ index: 1 })
  await page.getByLabel('Описание *').fill('Проверка полного цикла обработки.')
}

async function search(page, value) {
  await page.getByRole('searchbox').fill(value)
  await expect(page.locator('.ticket-row').first()).toBeVisible()
}

test('01 — анонимный пользователь не видит защищённые страницы', async ({ page }) => {
  await page.goto('/tickets/new')
  await expect(page).toHaveURL(/\/login$/)
  await expect(page.getByRole('heading', { name: 'Вход в систему' })).toBeVisible()
})

test('02 — вход, восстановление профиля и выход', async ({ page }) => {
  await login(page)
  await page.reload()
  await expect(page.getByRole('heading', { name: 'Мои обращения' })).toBeVisible()
  await expect(page.locator('.account')).toContainText('applicant')
  await logout(page)
  expect(await page.evaluate(key => sessionStorage.getItem(key), TOKEN_KEY)).toBeNull()
})

test('03 — пагинация, поиск, фильтры и сводка', async ({ page }) => {
  await login(page)
  await expect(page.locator('.metric')).toHaveCount(4)
  await expect(page.locator('.ticket-row')).toHaveCount(5)
  await page.getByRole('button', { name: 'Далее' }).click()
  await expect(page).toHaveURL(/page=2/)
  await expect(page.locator('.ticket-row')).toHaveCount(5)
  await page.getByLabel('Статус', { exact: true }).selectOption('new')
  await page.getByLabel('Приоритет', { exact: true }).selectOption('high')
  await search(page, 'Демонстрационное')
  await expect(page.locator('.ticket-row .status-new').first()).toBeVisible()
  await expect(page.locator('.ticket-row .priority-high').first()).toBeVisible()
  await expect(page).not.toHaveURL(/page=2/)
  await page.reload()
  await expect(page.getByLabel('Приоритет', { exact: true })).toHaveValue('high')
  await expect(page.getByRole('searchbox')).toHaveValue('Демонстрационное')
})

test('04 — пустая форма не отправляется', async ({ page }) => {
  await login(page)
  await page.getByRole('link', { name: 'Новое обращение' }).click()
  await expect(page.locator('select[name="category"] option').nth(1)).toBeAttached()
  let count = 0
  page.on('request', request => {
    if (request.method() === 'POST' && new URL(request.url()).pathname === '/api/tickets/') count++
  })
  await page.getByRole('button', { name: 'Создать обращение', exact: true }).click()
  await expect(page).toHaveURL(/\/tickets\/new$/)
  expect(await page.locator('form').evaluate(form => form.checkValidity())).toBe(false)
  expect(count).toBe(0)
})

test('05 — полный цикл A → администратор → исполнитель → A, скриншоты', async ({ page }) => {
  const subject = 'Проверка полного цикла ' + Date.now()
  await page.goto('/login')
  await page.screenshot({ path: screenshotDir + '/01-login.png', fullPage: true })
  await login(page)
  await expect(page.locator('.ticket-row').first()).toBeVisible()
  await page.screenshot({ path: screenshotDir + '/02-my-tickets.png', fullPage: true })
  await fillTicket(page, subject)
  await page.screenshot({ path: screenshotDir + '/03-create.png', fullPage: true })
  await page.getByRole('button', { name: 'Создать обращение', exact: true }).click()
  await expect(page.getByRole('heading', { name: subject })).toBeVisible()
  const url = page.url()
  await page.reload()
  await expect(page.getByRole('heading', { name: subject })).toBeVisible()
  await page.getByLabel('Ваш комментарий').fill('Сообщение от заявителя')
  await page.getByRole('button', { name: 'Отправить комментарий' }).click()
  await expect(page.getByText('Сообщение от заявителя', { exact: true })).toBeVisible()
  await logout(page)
  await login(page, 'admin_demo')
  await search(page, subject)
  await page.screenshot({ path: screenshotDir + '/05-queue.png', fullPage: true })
  await page.getByRole('link').filter({ hasText: subject }).click()
  await page.getByLabel('Исполнитель', { exact: true }).selectOption({ label: 'operator' })
  await page.getByRole('button', { name: 'Назначить исполнителя' }).click()
  await expect(page.getByText('Назначение: не назначен → operator')).toBeVisible()
  await page.reload()
  await expect(page.getByText('Назначение: не назначен → operator')).toBeVisible()
  await logout(page)
  await login(page, 'operator')
  await search(page, subject)
  await page.getByRole('link').filter({ hasText: subject }).click()
  await expect(page.getByRole('button', { name: 'Назначить исполнителя' })).toHaveCount(0)
  await page.getByRole('button', { name: 'Взять в работу' }).click()
  await expect(page.getByText('Новая → В работе')).toBeVisible()
  await page.reload()
  await expect(page.getByRole('button', { name: 'Закрыть обращение' })).toBeVisible()
  await page.getByRole('button', { name: 'Закрыть обращение' }).click()
  await expect(page.getByText('В работе → Закрыта')).toBeVisible()
  await page.reload()
  await expect(page.getByText('Обращение закрыто. Новые комментарии недоступны.')).toBeVisible()
  await logout(page)
  await login(page)
  await page.goto(url)
  await expect(page.getByText('В работе → Закрыта')).toBeVisible()
  await expect(page.getByText('Сообщение от заявителя', { exact: true })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Отправить комментарий' })).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Редактировать' })).toHaveCount(0)
  await page.reload()
  await expect(page.getByText('Назначение: не назначен → operator')).toBeVisible()
  await expect(page.getByText('В работе → Закрыта')).toBeVisible()
  await page.screenshot({ path: screenshotDir + '/04-ticket.png', fullPage: true })
})

test('06 — чужая карточка недоступна по прямому URL', async ({ page }) => {
  await login(page)
  await firstTicket(page)
  const url = page.url()
  await logout(page)
  await login(page, 'applicant_b')
  await page.goto(url)
  await expect(page.getByRole('alert')).toContainText('не найдено или недоступно')
  await expect(page.getByRole('heading', { name: 'История обращения' })).toHaveCount(0)
})

test('07 — заявителю недоступна административная очередь', async ({ page }) => {
  await login(page)
  await page.goto('/queue')
  await expect(page).toHaveURL(/\/tickets$/)
  await expect(page.getByRole('link', { name: 'Очередь обработки' })).toHaveCount(0)
  await firstTicket(page)
  await expect(page.getByRole('button', { name: 'Назначить исполнителя' })).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Взять в работу' })).toHaveCount(0)
})

test('08 — недопустимый переход статуса отклоняется сервером', async ({ page, request }) => {
  await login(page, 'admin_demo')
  await page.getByLabel('Статус', { exact: true }).selectOption('new')
  await firstTicket(page)
  const id = new URL(page.url()).pathname.split('/').pop()
  const token = await page.evaluate(key => JSON.parse(sessionStorage.getItem(key)).access, TOKEN_KEY)
  const headers = { Authorization: 'Bearer ' + token }
  const before = await request.get('/api/tickets/' + id + '/events/', { headers })
  const response = await request.patch('/api/tickets/' + id + '/', { headers, data: { status: 'closed' } })
  expect(response.status()).toBe(400)
  const after = await request.get('/api/tickets/' + id + '/events/', { headers })
  expect(await after.json()).toEqual(await before.json())
  await page.reload()
  await expect(page.getByRole('button', { name: 'Взять в работу' })).toBeVisible()
})

test('09 — недействительный access обновляется автоматически', async ({ page }) => {
  await login(page)
  const previous = await page.evaluate(key => {
    const pair = JSON.parse(sessionStorage.getItem(key))
    sessionStorage.setItem(key, JSON.stringify({ ...pair, access: 'expired-access' }))
    return pair.refresh
  }, TOKEN_KEY)
  await page.reload()
  await expect(page.getByRole('heading', { name: 'Мои обращения' })).toBeVisible()
  await expect(page.locator('.ticket-row').first()).toBeVisible()
  expect(await page.evaluate(key => JSON.parse(sessionStorage.getItem(key)).refresh, TOKEN_KEY)).not.toBe(previous)
})

test('10 — истёкшая сессия возвращает на страницу входа', async ({ page }) => {
  await login(page)
  await page.evaluate(key => sessionStorage.setItem(key, JSON.stringify({ access: 'expired', refresh: 'expired' })), TOKEN_KEY)
  await page.reload()
  await expect(page).toHaveURL(/\/login$/)
  expect(await page.evaluate(key => sessionStorage.getItem(key), TOKEN_KEY)).toBeNull()
})

test('11 — ошибка API, сообщение и повторная загрузка', async ({ page }) => {
  await login(page)
  await page.route('**/api/tickets/?*', route => route.fulfill({ status: 500, contentType: 'application/json', body: '{}' }))
  await page.getByRole('button', { name: 'Обновить' }).click()
  await expect(page.getByRole('alert')).toContainText('Ошибка сервера')
  await page.unroute('**/api/tickets/?*')
  await page.getByRole('button', { name: 'Повторить' }).click()
  await expect(page.locator('.ticket-row').first()).toBeVisible()
})

test('12 — ширина 390 px, отсутствие горизонтальной прокрутки', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  async function fits() {
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  }
  await page.goto('/login')
  await expect(page.getByRole('heading', { name: 'Вход в систему' })).toBeVisible()
  await fits()
  await login(page)
  await expect(page.locator('.ticket-row').first()).toBeVisible()
  await fits()
  await page.getByRole('link', { name: 'Новое обращение' }).click()
  await expect(page.getByLabel('Тема *')).toBeVisible()
  await fits()
  await page.goto('/tickets')
  await firstTicket(page)
  await fits()
  await page.screenshot({ path: screenshotDir + '/06-mobile-390.png', fullPage: true })
  await logout(page)
  await login(page, 'admin_demo')
  await expect(page.locator('.ticket-row').first()).toBeVisible()
  await fits()
})
