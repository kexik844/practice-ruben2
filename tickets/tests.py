from datetime import timedelta
from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from .models import Comment, Ticket, TicketCategory, TicketEvent


class TicketAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.applicant = User.objects.create_user('applicant', password='test')
        self.other = User.objects.create_user('other', password='test')
        self.operator = User.objects.create_user('operator', password='test')
        self.operator.groups.add(Group.objects.create(name='Исполнители'))
        self.admin = User.objects.create_superuser('admin', password='test')
        self.category = TicketCategory.objects.create(name='Доступ')
        self.ticket = Ticket.objects.create(category=self.category, subject='Не работает вход', description='Описание', applicant=self.applicant, response_deadline=timezone.now()+timedelta(days=1))
        self.url = f'/api/tickets/{self.ticket.pk}/'

    def test_login_required(self):
        self.assertEqual(self.client.get('/api/tickets/').status_code, 401)

    def test_create_uses_authenticated_applicant(self):
        self.client.force_authenticate(self.applicant)
        response = self.client.post('/api/tickets/', {'category': self.category.pk, 'subject': 'Ошибка', 'description': 'Текст', 'response_deadline': (timezone.now()+timedelta(days=1)).isoformat(), 'applicant': self.other.pk}, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['applicant'], self.applicant.pk)

    def test_required_fields(self):
        self.client.force_authenticate(self.applicant)
        self.assertEqual(self.client.post('/api/tickets/', {}, format='json').status_code, 400)

    def test_status_history(self):
        self.client.force_authenticate(self.operator)
        self.assertEqual(self.client.patch(self.url, {'status': 'in_progress'}, format='json').status_code, 200)
        self.assertEqual(self.client.patch(self.url, {'status': 'closed'}, format='json').status_code, 200)
        events = self.client.get(self.url + 'events/').data
        self.assertEqual([(x['old_status'], x['new_status'], x['actor']) for x in events], [('new', 'in_progress', self.operator.pk), ('in_progress', 'closed', self.operator.pk)])

    def test_cannot_skip_status(self):
        self.client.force_authenticate(self.operator)
        self.assertEqual(self.client.patch(self.url, {'status': 'closed'}, format='json').status_code, 400)
        self.assertEqual(TicketEvent.objects.count(), 0)

    def test_no_comment_on_closed(self):
        self.ticket.status = 'closed'
        self.ticket.save()
        self.client.force_authenticate(self.applicant)
        self.assertEqual(self.client.post(self.url + 'comments/', {'text': 'Текст'}, format='json').status_code, 400)
        self.assertFalse(Comment.objects.exists())

    def test_comment_author_and_access(self):
        self.client.force_authenticate(self.applicant)
        result = self.client.post(self.url + 'comments/', {'text': 'Текст', 'author': self.other.pk}, format='json')
        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.data['author'], self.applicant.pk)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_closed_reopen_admin_only(self):
        self.ticket.status = 'closed'
        self.ticket.save()
        self.client.force_authenticate(self.operator)
        self.assertEqual(self.client.patch(self.url, {'status': 'in_progress'}, format='json').status_code, 400)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.patch(self.url, {'status': 'in_progress', 'subject': 'Изменение'}, format='json').status_code, 400)
        self.assertEqual(self.client.patch(self.url, {'status': 'in_progress'}, format='json').status_code, 200)
        self.assertEqual(TicketEvent.objects.get().actor, self.admin)

    def test_deadline_before_creation_rejected(self):
        self.client.force_authenticate(self.operator)
        response = self.client.patch(self.url, {'response_deadline': (self.ticket.created_at-timedelta(days=1)).isoformat()}, format='json')
        self.assertEqual(response.status_code, 400)

    def test_filter_search_and_overdue(self):
        Ticket.objects.filter(pk=self.ticket.pk).update(created_at=timezone.now()-timedelta(days=2), response_deadline=timezone.now()-timedelta(days=1))
        self.client.force_authenticate(self.operator)
        response = self.client.get('/api/tickets/', {'status': 'new', 'category': self.category.pk, 'priority': 'medium', 'search': 'вход', 'overdue': 'true'})
        self.assertEqual(response.data['count'], 1)
        self.assertTrue(response.data['results'][0]['is_overdue'])
        self.assertEqual(self.client.get('/api/tickets/', {'assignee': self.operator.pk}).data['count'], 0)


class JWTAuthenticationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        User.objects.create_user(username='jwt_user', password='test-password')

    def test_token_access_and_refresh(self):
        response = self.client.post('/api/token/', {'username': 'jwt_user', 'password': 'test-password'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        refresh = response.data['refresh']
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + response.data['access'])
        self.assertEqual(self.client.get('/api/tickets/').status_code, 200)
        self.client.credentials()
        response = self.client.post('/api/token/refresh/', {'refresh': refresh}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)

    def test_wrong_password_and_invalid_token(self):
        response = self.client.post('/api/token/', {'username': 'jwt_user', 'password': 'wrong'}, format='json')
        self.assertEqual(response.status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION='Bearer invalid')
        self.assertEqual(self.client.get('/api/tickets/').status_code, 401)
