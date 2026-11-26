# Support Desk — учёт обращений

Учебная практика УП.05, задания №3–5. REST API на Django и Django REST Framework.

## Запуск в Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

В Linux/macOS вместо второй команды: `source .venv/bin/activate`.
Если проект уже установлен, достаточно обновить код, выполнить migrate и seed_demo.

## Учебные аккаунты

| Логин | Роль |
| --- | --- |
| applicant | Заявитель A |
| applicant_b | Заявитель B |
| operator | Исполнитель |
| admin_demo | Администратор |

Пароль вновь созданных учебных аккаунтов: `DemoPass123!`. Повторный seed_demo не сбрасывает существующие пароли. Данные предназначены только для локальной разработки (DEBUG=True).

API: http://127.0.0.1:8000/api/
Django admin: http://127.0.0.1:8000/admin/

Для API используйте JWT Bearer Token, не Basic Auth. Описание маршрутов, матрица ролей и сценарии проверки — [API.md](API.md).

## Тесты

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test tickets -v 2
```

Тесты используют отдельную временную БД и реальные JWT. Проверяют 401/403/404, отсутствие изменений БД, переходы, атомарность истории, refresh и ограничение входа.

Для развёртывания задайте случайный DJANGO_SECRET_KEY, DJANGO_DEBUG=0, DJANGO_ALLOWED_HOSTS, HTTPS и общий кеш для лимита запросов. Учебные аккаунты не используйте на публичном сервере.


## React-клиент (задание №5)

Требуется Node.js 20+ (рекомендуется 22) и npm. После установки Python-зависимостей, миграций и seed_demo откройте два терминала.

Терминал 1 (корень репозитория):
```powershell
python manage.py runserver 127.0.0.1:8000
```

Терминал 2 (корень репозитория):
```powershell
cd frontend
npm install
npm run dev
```

Откройте http://127.0.0.1:5173. Vite проксирует /api на Django, дополнительная настройка CORS для локального запуска не нужна. Фронтенд использует React, JSX и React Router. Пароль не записывается в хранилище; JWT хранится в sessionStorage и обновляется с ротацией refresh.

Страницы: /login, /tickets, /tickets/new, /tickets/:id, /queue. Очередь доступна администратору и исполнителю. Назначение производится из карточки, открываемой из очереди. Сводка поступает из отдельного API и ограничена правами текущего пользователя.

### Демонстрация преподавателю

Войдите как applicant, создайте обращение, добавьте комментарий, обновите страницу. Выйдите, войдите как admin_demo, найдите обращение в очереди и назначьте operator. Обновите страницу. Войдите как operator, возьмите обращение в работу, обновите страницу, закройте его и ещё раз обновите. Войдите как applicant и проверьте историю: назначение и оба перехода. Для проверки чужого ID войдите как applicant_b.

### Проверка фронтенда

Остановите оба запущенных сервера перед запуском Playwright (порты 8000 и 5173 должны быть свободны). В активированном Python-окружении из корня проекта:
```powershell
cd frontend
npm install
npm run build
npx playwright install chromium
npm test
```

Playwright автоматически поднимает оба процесса, создаёт отдельную тестовую базу frontend/.playwright/e2e.sqlite3 и не меняет db.sqlite3. Лимит входа повышен только в тестовых настройках. После выполнения:
```powershell
npx playwright show-report
```

Сценарии и ожидаемые результаты: [TEST_CASES.md](TEST_CASES.md). Скриншоты пяти экранов и мобильной карточки генерируются в frontend/test-results/screenshots. Фактический отчёт и изображения появятся после выполнения тестов.

Второй учебный проект («Каталог услуг») хранится отдельно; эта ветка содержит только «Учёт обращений».
