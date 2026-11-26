from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def create_roles(apps, schema_editor):
    Group = apps.get_model('auth', 'Group')
    User = apps.get_model('auth', 'User')
    applicant, _ = Group.objects.get_or_create(name='Заявитель')
    operator, _ = Group.objects.get_or_create(name='Исполнитель')
    administrator, _ = Group.objects.get_or_create(name='Администратор')
    for user in User.objects.all():
        if user.is_superuser:
            user.groups.add(administrator)
        elif user.groups.filter(name='Исполнители').exists():
            user.groups.add(operator)
        elif not user.groups.filter(name__in=['Заявитель', 'Исполнитель', 'Администратор']).exists():
            user.groups.add(applicant)


class Migration(migrations.Migration):
    dependencies = [
        ('tickets', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.AddField(
            model_name='ticketevent', name='event_type',
            field=models.CharField(choices=[('status', 'Статус'), ('assignment', 'Назначение')], default='status', max_length=12),
        ),
        migrations.AddField(
            model_name='ticketevent', name='old_assignee',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name='ticketevent', name='new_assignee',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to=settings.AUTH_USER_MODEL),
        ),
        migrations.RunPython(create_roles, migrations.RunPython.noop),
    ]
