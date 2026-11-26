from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import serializers
from .models import Comment, Ticket, TicketCategory, TicketEvent


def is_operator(user):
    return user.is_superuser or user.groups.filter(name='Исполнители').exists()


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = TicketCategory
        fields = ['id', 'name']


class TicketSerializer(serializers.ModelSerializer):
    applicant = serializers.PrimaryKeyRelatedField(read_only=True)
    assignee = serializers.PrimaryKeyRelatedField(queryset=get_user_model().objects.filter(is_active=True), allow_null=True, required=False)
    is_overdue = serializers.BooleanField(read_only=True)

    class Meta:
        model = Ticket
        fields = ['id', 'category', 'subject', 'description', 'priority', 'status', 'applicant', 'assignee', 'response_deadline', 'created_at', 'updated_at', 'is_overdue']
        read_only_fields = ['created_at', 'updated_at']

    def validate_assignee(self, value):
        if value and not is_operator(value):
            raise serializers.ValidationError('Исполнителем может быть только сотрудник из группы «Исполнители» или администратор.')
        return value

    def validate(self, attrs):
        user = self.context['request'].user
        ticket = self.instance
        if not ticket:
            if attrs.get('status', Ticket.Status.NEW) != Ticket.Status.NEW:
                raise serializers.ValidationError({'status': 'Новое обращение должно иметь статус new.'})
            if attrs.get('assignee') and not is_operator(user):
                raise serializers.ValidationError({'assignee': 'Назначать исполнителя может только сотрудник.'})
        else:
            status = attrs.get('status', ticket.status)
            if ticket.status == Ticket.Status.CLOSED:
                if not (user.is_superuser and status == Ticket.Status.IN_PROGRESS and set(attrs) == {'status'}):
                    raise serializers.ValidationError('Закрытое обращение может повторно открыть только администратор отдельным запросом.')
            if status != ticket.status:
                allowed = {Ticket.Status.NEW: Ticket.Status.IN_PROGRESS, Ticket.Status.IN_PROGRESS: Ticket.Status.CLOSED, Ticket.Status.CLOSED: Ticket.Status.IN_PROGRESS}
                if allowed.get(ticket.status) != status:
                    raise serializers.ValidationError({'status': 'Недопустимый переход статуса.'})
                if not is_operator(user):
                    raise serializers.ValidationError({'status': 'Менять статус может только исполнитель или администратор.'})
            if 'assignee' in attrs and not is_operator(user):
                raise serializers.ValidationError({'assignee': 'Назначать исполнителя может только сотрудник.'})
        deadline = attrs.get('response_deadline', ticket.response_deadline if ticket else None)
        if deadline and deadline < (ticket.created_at if ticket else timezone.now()):
            raise serializers.ValidationError({'response_deadline': 'Срок реакции не может быть раньше создания обращения.'})
        return attrs


class CommentSerializer(serializers.ModelSerializer):
    author = serializers.PrimaryKeyRelatedField(read_only=True)
    class Meta:
        model = Comment
        fields = ['id', 'ticket', 'author', 'text', 'created_at']
        read_only_fields = ['id', 'ticket', 'author', 'created_at']


class EventSerializer(serializers.ModelSerializer):
    class Meta:
        model = TicketEvent
        fields = ['id', 'ticket', 'actor', 'old_status', 'new_status', 'created_at']
        read_only_fields = fields
