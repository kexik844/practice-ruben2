from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import Group, User
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from .models import Comment, Ticket, TicketCategory, TicketEvent
from .permissions import APPLICANT, OPERATOR, ADMIN


class TicketAPITests(TestCase):
    @classmethod
    def setUpTestData(cls):
        def user(username, name):
            group, _ = Group.objects.get_or_create(name=name)
            account = User.objects.create_user(username, password='TestPass123!')
            account.groups.add(group)
            return account

        cls.a = user('applicant', APPLICANT)
        cls.b = user('applicant_b', APPLICANT)
        cls.operator = user('operator', OPERATOR)
        cls.admin = user('admin_demo', ADMIN)
        cls.category = TicketCategory.objects.create(name='Доступ')

        def ticket(owner, assignee=None):
            return Ticket.objects.create(
                category=cls.category, subject='Не работает вход',
                description='Описание', applicant=owner, assignee=assignee,
                response_deadline=timezone.now() + timedelta(days=1),
            )

        cls.ticket = ticket(cls.a, cls.operator)
        cls.other_ticket = ticket(cls.b)
        cls.url = f'/api/tickets/{cls.ticket.pk}/'
        cls.other_url = f'/api/tickets/{cls.other_ticket.pk}/'

    def setUp(self):
        self.client = APIClient()
        cache.clear()

    def login(self, user):
        self.client.credentials()
        result = self.client.post('/api/token/', {'username': user.username, 'password': 'TestPass123!'}, format='json')
        self.assertEqual(result.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + result.data['access'])
        return result.data

    def snapshot(self):
        return (
            list(Ticket.objects.order_by('pk').values()),
            list(Comment.objects.order_by('pk').values()),
            list(TicketEvent.objects.order_by('pk').values()),
        )

    def denied(self, method, url, code, data=None):
        before = self.snapshot()
        request = getattr(self.client, method)
        response = request(url, data, format='json')
        self.assertEqual(response.status_code, code, response.data)
        self.assertEqual(before, self.snapshot())

    def payload(self):
        return {
            'category': self.category.pk, 'subject': 'Ошибка',
            'description': 'Текст',
            'response_deadline': (timezone.now() + timedelta(days=1)).isoformat(),
        }

    def test_anonymous_get(self):
        self.denied('get', '/api/tickets/', 401)

    def test_anonymous_post(self):
        self.denied('post', '/api/tickets/', 401, self.payload())

    def test_applicant_list_only_own(self):
        self.login(self.a)
        response = self.client.get('/api/tickets/')
        self.assertEqual([x['id'] for x in response.data['results']], [self.ticket.pk])

    def test_applicant_b_list_only_own(self):
        self.login(self.b)
        response = self.client.get('/api/tickets/')
        self.assertEqual([x['id'] for x in response.data['results']], [self.other_ticket.pk])

    def test_foreign_get(self):
        self.login(self.b)
        self.denied('get', self.url, 404)

    def test_foreign_patch(self):
        self.login(self.b)
        self.denied('patch', self.url, 404, {'subject': 'Чужое'})

    def test_foreign_put(self):
        self.login(self.b)
        self.denied('put', self.url, 404, {'subject': 'Чужое', 'description': 'Текст'})

    def test_foreign_comments(self):
        self.login(self.b)
        self.denied('get', self.url + 'comments/', 404)
        self.denied('post', self.url + 'comments/', 404, {'text': 'Чужое'})

    def test_foreign_history(self):
        self.login(self.b)
        self.denied('get', self.url + 'events/', 404)

    def test_create_as_self(self):
        self.login(self.a)
        response = self.client.post('/api/tickets/', self.payload(), format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['applicant'], self.a.pk)
        self.assertEqual(response.data['status'], 'new')

    def test_forged_applicant(self):
        self.login(self.a)
        self.denied('post', '/api/tickets/', 403, {**self.payload(), 'applicant': self.b.pk})

    def test_forged_author(self):
        self.login(self.a)
        self.denied('post', self.url + 'comments/', 403, {'text': 'Текст', 'author': self.b.pk})

    def test_comment_uses_authenticated_author(self):
        self.login(self.a)
        response = self.client.post(self.url + 'comments/', {'text': 'Текст'}, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Comment.objects.get().author, self.a)

    def test_edit_own_new(self):
        self.login(self.a)
        response = self.client.patch(self.url, {'subject': 'Новая тема'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.subject, 'Новая тема')

    def test_edit_after_start_forbidden(self):
        Ticket.objects.filter(pk=self.ticket.pk).update(status='in_progress')
        self.login(self.a)
        self.denied('patch', self.url, 403, {'description': 'Новый текст'})

    def test_applicant_cannot_change_status(self):
        self.login(self.a)
        self.denied('patch', self.url, 403, {'status': 'in_progress'})

    def test_applicant_cannot_change_owner(self):
        self.login(self.a)
        self.denied('patch', self.url, 403, {'applicant': self.b.pk})

    def test_applicant_cannot_assign(self):
        self.login(self.a)
        self.denied('post', self.url + 'assign/', 403, {'assignee': self.operator.pk})

    def test_operator_list_only_assigned(self):
        self.login(self.operator)
        result = self.client.get('/api/tickets/')
        self.assertEqual([x['id'] for x in result.data['results']], [self.ticket.pk])

    def test_operator_cannot_read_unassigned(self):
        self.login(self.operator)
        self.denied('get', self.other_url, 404)

    def test_operator_cannot_close_unassigned(self):
        Ticket.objects.filter(pk=self.other_ticket.pk).update(status='in_progress')
        self.login(self.operator)
        self.denied('patch', self.other_url, 404, {'status': 'closed'})

    def test_operator_cannot_assign_self(self):
        self.login(self.operator)
        self.denied('post', self.other_url + 'assign/', 403, {'assignee': self.operator.pk})
        self.denied('patch', self.url, 403, {'assignee': self.operator.pk})

    def test_operator_cannot_change_text(self):
        self.login(self.operator)
        self.denied('patch', self.url, 403, {'subject': 'Новая тема'})

    def test_operator_status_history(self):
        self.login(self.operator)
        for target in ('in_progress', 'closed'):
            self.assertEqual(self.client.patch(self.url, {'status': target}, format='json').status_code, 200)
        events = self.client.get(self.url + 'events/').data
        self.assertEqual([(x['old_status'], x['new_status'], x['actor']) for x in events], [
            ('new', 'in_progress', self.operator.pk), ('in_progress', 'closed', self.operator.pk),
        ])

    def test_invalid_transition(self):
        self.login(self.operator)
        self.denied('patch', self.url, 400, {'status': 'closed'})

    def test_operator_cannot_reopen(self):
        Ticket.objects.filter(pk=self.ticket.pk).update(status='closed')
        self.login(self.operator)
        self.denied('patch', self.url, 403, {'status': 'in_progress'})

    def test_admin_sees_all(self):
        self.login(self.admin)
        self.assertEqual(self.client.get('/api/tickets/').data['count'], 2)

    def test_admin_assigns_and_audits(self):
        self.login(self.admin)
        result = self.client.post(self.other_url + 'assign/', {'assignee': self.operator.pk}, format='json')
        self.assertEqual(result.status_code, 200)
        self.other_ticket.refresh_from_db()
        self.assertEqual(self.other_ticket.assignee, self.operator)
        event = TicketEvent.objects.get()
        self.assertEqual(event.event_type, 'assignment')
        self.assertIsNone(event.old_assignee_id)
        self.assertEqual(event.new_assignee, self.operator)
        self.assertEqual(event.actor, self.admin)
        self.login(self.operator)
        self.assertEqual(self.client.get(self.other_url).status_code, 200)

    def test_admin_rejects_non_operator_assignment(self):
        self.login(self.admin)
        self.denied('post', self.url + 'assign/', 400, {'assignee': self.b.pk})

    def test_admin_cannot_assign_through_patch(self):
        self.login(self.admin)
        self.denied('patch', self.url, 403, {'assignee': self.operator.pk})

    def test_admin_can_close_and_reopen(self):
        self.login(self.admin)
        for target in ('in_progress', 'closed', 'in_progress'):
            self.assertEqual(self.client.patch(self.url, {'status': target}, format='json').status_code, 200)
        self.assertEqual(TicketEvent.objects.filter(actor=self.admin).count(), 3)

    def test_no_comment_on_closed(self):
        Ticket.objects.filter(pk=self.ticket.pk).update(status='closed')
        self.login(self.a)
        self.denied('post', self.url + 'comments/', 400, {'text': 'Текст'})

    def test_assignment_rollback_on_event_failure(self):
        self.login(self.admin)
        before = self.snapshot()
        with patch('tickets.views.TicketEvent.objects.create', side_effect=RuntimeError('history failure')):
            with self.assertRaises(RuntimeError):
                self.client.post(self.other_url + 'assign/', {'assignee': self.operator.pk}, format='json')
        self.assertEqual(before, self.snapshot())

    def test_status_rollback_on_event_failure(self):
        self.login(self.operator)
        before = self.snapshot()
        with patch('tickets.views.TicketEvent.objects.create', side_effect=RuntimeError('history failure')):
            with self.assertRaises(RuntimeError):
                self.client.patch(self.url, {'status': 'in_progress'}, format='json')
        self.assertEqual(before, self.snapshot())

    def test_filter_search_overdue(self):
        Ticket.objects.filter(pk=self.ticket.pk).update(
            created_at=timezone.now() - timedelta(days=2),
            response_deadline=timezone.now() - timedelta(days=1),
        )
        self.login(self.operator)
        response = self.client.get('/api/tickets/', {'status': 'new', 'category': self.category.pk, 'search': 'вход', 'overdue': 'true'})
        self.assertEqual(response.data['count'], 1)
        self.assertTrue(response.data['results'][0]['is_overdue'])
        self.assertEqual(self.client.get('/api/tickets/', {'assignee': self.operator.pk}).data['count'], 1)

    def test_invalid_create_fields(self):
        self.login(self.a)
        self.denied('post', '/api/tickets/', 400, {})
        self.denied('post', '/api/tickets/', 400, {**self.payload(), 'response_deadline': '2000-01-01T00:00:00Z'})

    def test_category_detail_for_all_roles(self):
        for user in (self.a, self.operator, self.admin):
            self.login(user)
            self.assertEqual(self.client.get(f'/api/categories/{self.category.pk}/').status_code, 200)


class JWTAuthenticationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.password = 'TestPass123!'
        self.user = User.objects.create_user('jwt_user', password=self.password)
        self.user.groups.add(Group.objects.get_or_create(name=APPLICANT)[0])

    def token(self):
        response = self.client.post('/api/token/', {'username': self.user.username, 'password': self.password}, format='json')
        self.assertEqual(response.status_code, 200)
        return response.data

    def test_register_hash_and_role(self):
        response = self.client.post('/api/register/', {'username': 'new_applicant', 'password': 'StrongDemo987!'}, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertNotIn('password', response.data)
        account = User.objects.get(username='new_applicant')
        self.assertNotEqual(account.password, 'StrongDemo987!')
        self.assertTrue(account.check_password('StrongDemo987!'))
        self.assertEqual(list(account.groups.values_list('name', flat=True)), [APPLICANT])

    def test_registration_cannot_escalate(self):
        before = User.objects.count()
        response = self.client.post('/api/register/', {'username': 'intruder', 'password': 'StrongDemo987!', 'is_superuser': True, 'role': ADMIN}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(User.objects.count(), before)

    def test_registration_rejects_weak_password(self):
        response = self.client.post('/api/register/', {'username': 'weak', 'password': '123'}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.filter(username='weak').exists())

    def test_me_requires_token(self):
        self.assertEqual(self.client.get('/api/me/').status_code, 401)

    def test_login_profile(self):
        token = self.token()
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + token['access'])
        response = self.client.get('/api/me/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['role'], APPLICANT)
        self.assertEqual(response.data['username'], self.user.username)

    def test_refresh_rotation_and_replay(self):
        token = self.token()
        response = self.client.post('/api/token/refresh/', {'refresh': token['refresh']}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertNotEqual(token['refresh'], response.data['refresh'])
        from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
        before = (BlacklistedToken.objects.count(), OutstandingToken.objects.count())
        self.assertEqual(self.client.post('/api/token/refresh/', {'refresh': token['refresh']}, format='json').status_code, 401)
        self.assertEqual(before, (BlacklistedToken.objects.count(), OutstandingToken.objects.count()))

    def test_invalid_token(self):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer invalid')
        self.assertEqual(self.client.get('/api/me/').status_code, 401)

    def test_wrong_password(self):
        self.assertEqual(self.client.post('/api/token/', {'username': self.user.username, 'password': 'wrong'}, format='json').status_code, 401)

    def test_login_throttle(self):
        for _ in range(10):
            self.assertEqual(self.client.post('/api/token/', {'username': self.user.username, 'password': 'wrong'}, format='json').status_code, 401)
        self.assertEqual(self.client.post('/api/token/', {'username': self.user.username, 'password': 'wrong'}, format='json').status_code, 429)


class InterfaceAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.a = User.objects.create_user('a')
        self.b = User.objects.create_user('b')
        self.operator = User.objects.create_user('worker')
        self.admin = User.objects.create_user('administrator')
        for user, name in ((self.a, APPLICANT), (self.b, APPLICANT), (self.operator, OPERATOR), (self.admin, ADMIN)):
            user.groups.add(Group.objects.get_or_create(name=name)[0])
        category = TicketCategory.objects.create(name='Поддержка')
        for applicant, assignee, priority in ((self.a, self.operator, 'high'), (self.b, None, 'low')):
            Ticket.objects.create(category=category, applicant=applicant, assignee=assignee, priority=priority,
                                  subject='Тест', description='Текст', response_deadline=timezone.now()+timedelta(days=1))

    def test_summary_is_scoped(self):
        for user, total in ((self.a, 1), (self.b, 1), (self.operator, 1), (self.admin, 2)):
            self.client.force_authenticate(user)
            data = self.client.get('/api/tickets/summary/').data
            self.assertEqual(data['total'], total)
            self.assertEqual(data['status']['new'], total)
            self.assertEqual(sum(data['priority'].values()), total)
            self.assertEqual(data['priority']['high'], 0 if user == self.b else 1)

    def test_operator_directory_admin_only(self):
        for user in (self.a, self.operator):
            self.client.force_authenticate(user)
            self.assertEqual(self.client.get('/api/tickets/operators/').status_code, 403)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get('/api/tickets/operators/').data, [{'id': self.operator.pk, 'username': 'worker'}])

    def test_new_routes_require_authentication(self):
        for url in ('summary', 'operators'):
            self.assertEqual(self.client.get(f'/api/tickets/{url}/').status_code, 401)
