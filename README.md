# Support Desk — учёт обращений

Учебная практика УП.05, задания №3–4. REST API на Django и Django REST Framework.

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
