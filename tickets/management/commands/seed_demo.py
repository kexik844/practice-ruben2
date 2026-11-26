from datetime import timedelta
from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.utils import timezone
from tickets.models import Ticket, TicketCategory


class Command(BaseCommand):
    help = 'Создать демонстрационные данные для локальной учебной базы'

    def handle(self, *args, **options):
        group, _ = Group.objects.get_or_create(name='Исполнители')
        for username, staff, superuser in [('applicant', False, False), ('operator', False, False), ('admin_demo', True, True)]:
            user, created = User.objects.get_or_create(username=username, defaults={'is_staff': staff, 'is_superuser': superuser})
            if created:
                user.set_password('DemoPass123!')
                user.save()
            if username == 'operator':
                user.groups.add(group)
        applicant = User.objects.get(username='applicant')
        operator = User.objects.get(username='operator')
        categories = [TicketCategory.objects.get_or_create(name=name)[0] for name in ['Техническая поддержка', 'Оплата', 'Доступ к аккаунту']]
        for index in range(1, 13):
            Ticket.objects.get_or_create(subject=f'Демонстрационное обращение {index}', applicant=applicant, defaults={
                'description': f'Описание учебного обращения №{index}.', 'category': categories[(index - 1) % 3],
                'priority': ['low', 'medium', 'high'][(index - 1) % 3], 'assignee': operator,
                'response_deadline': timezone.now() + timedelta(days=index),
            })
        self.stdout.write(self.style.SUCCESS('Демонстрационные данные готовы. Пароль новых учебных пользователей: DemoPass123!'))
