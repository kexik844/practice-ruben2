from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.utils import timezone


class TicketCategory(models.Model):
    name = models.CharField('Название', max_length=100, unique=True)

    def __str__(self):
        return self.name


class Ticket(models.Model):
    class Priority(models.TextChoices):
        LOW = 'low', 'Низкий'
        MEDIUM = 'medium', 'Средний'
        HIGH = 'high', 'Высокий'

    class Status(models.TextChoices):
        NEW = 'new', 'Новая'
        IN_PROGRESS = 'in_progress', 'В работе'
        CLOSED = 'closed', 'Закрыта'

    category = models.ForeignKey(TicketCategory, on_delete=models.PROTECT, related_name='tickets')
    subject = models.CharField('Тема', max_length=200)
    description = models.TextField('Описание')
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.MEDIUM, db_index=True)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.NEW, db_index=True)
    applicant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='submitted_tickets')
    assignee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='assigned_tickets', null=True, blank=True)
    response_deadline = models.DateTimeField('Срок реакции')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at', '-id']
        constraints = [
            models.CheckConstraint(condition=Q(priority__in=['low', 'medium', 'high']), name='ticket_valid_priority'),
            models.CheckConstraint(condition=Q(status__in=['new', 'in_progress', 'closed']), name='ticket_valid_status'),
            models.CheckConstraint(condition=Q(response_deadline__gte=F('created_at')), name='ticket_deadline_after_creation'),
        ]

    @property
    def is_overdue(self):
        return self.status == self.Status.NEW and self.response_deadline < timezone.now()

    def __str__(self):
        return self.subject


class Comment(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='ticket_comments')
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']


class TicketEvent(models.Model):
    class Type(models.TextChoices):
        STATUS = 'status', 'Статус'
        ASSIGNMENT = 'assignment', 'Назначение'

    event_type = models.CharField(max_length=12, choices=Type.choices, default=Type.STATUS)
    old_assignee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='+', null=True, blank=True)
    new_assignee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='+', null=True, blank=True)
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='events')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='ticket_events')
    old_status = models.CharField(max_length=15, choices=Ticket.Status.choices)
    new_status = models.CharField(max_length=15, choices=Ticket.Status.choices)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']
        constraints = [
            models.CheckConstraint(condition=Q(old_status__in=['new', 'in_progress', 'closed']), name='event_valid_old_status'),
            models.CheckConstraint(condition=Q(new_status__in=['new', 'in_progress', 'closed']), name='event_valid_new_status'),
        ]
