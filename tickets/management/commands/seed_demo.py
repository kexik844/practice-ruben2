from datetime import timedelta
from django.conf import settings
from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from tickets.models import Ticket, TicketCategory
from tickets.permissions import APPLICANT, OPERATOR, ADMIN


class Command(BaseCommand):
    help = 'Создать демонстрационные данные для локальной учебной базы'

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError('Учебные аккаунты разрешены только при DEBUG=True.')
        for username, name in [('applicant', APPLICANT), ('applicant_b', APPLICANT), ('operator', OPERATOR), ('admin_demo', ADMIN)]:
            group, _ = Group.objects.get_or_create(name=name)
            user, created = User.objects.get_or_create(username=username, defaults={'is_staff': name == ADMIN, 'is_superuser': name == ADMIN})
            if created:
                user.set_password('DemoPass123!')
                user.save()
            user.groups.add(group)
        applicant = User.objects.get(username='applicant')
        other = User.objects.get(username='applicant_b')
        operator = User.objects.get(username='operator')
        categories = [TicketCategory.objects.get_or_create(name=name)[0] for name in ['Техническая поддержка', 'Оплата', 'Доступ к аккаунту']]
        for index in range(1, 13):
            Ticket.objects.get_or_create(subject=f'Демонстрационное обращение {index}', applicant=applicant, defaults={
                'description': f'Описание учебного обращения №{index}.',
                'category': categories[(index - 1) % 3],
                'priority': ['low', 'medium', 'high'][(index - 1) % 3],
                'assignee': operator if index % 2 else None,
                'response_deadline': timezone.now() + timedelta(days=index),
            })
        Ticket.objects.get_or_create(subject='Обращение заявителя B', applicant=other, defaults={
            'description': 'Проверка доступа к чужому обращению.',
            'category': categories[0],
            'response_deadline': timezone.now() + timedelta(days=2),
        })
        self.stdout.write(self.style.SUCCESS('Учебные данные готовы. Пароль новых пользователей: DemoPass123!'))
