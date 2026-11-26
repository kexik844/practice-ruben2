from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import serializers
from .models import Comment, Ticket, TicketCategory, TicketEvent
from .permissions import OPERATOR, role


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = TicketCategory
        fields = ['id', 'name']


class TicketSerializer(serializers.ModelSerializer):
    is_overdue = serializers.BooleanField(read_only=True)

    class Meta:
        model = Ticket
        fields = ['id', 'category', 'subject', 'description', 'priority', 'status', 'applicant', 'assignee', 'response_deadline', 'created_at', 'updated_at', 'is_overdue']
        read_only_fields = ['id', 'applicant', 'assignee', 'status', 'created_at', 'updated_at']

    def validate_response_deadline(self, value):
        if value <= timezone.now():
            raise serializers.ValidationError('Срок реакции должен быть в будущем.')
        return value


class TicketTextSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ticket
        fields = ['subject', 'description']


class StatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Ticket.Status.choices)


class AssignmentSerializer(serializers.Serializer):
    assignee = serializers.PrimaryKeyRelatedField(queryset=get_user_model().objects.filter(is_active=True))

    def validate_assignee(self, value):
        if role(value) != OPERATOR:
            raise serializers.ValidationError('Назначать можно только исполнителя.')
        return value


class CommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ['id', 'ticket', 'author', 'text', 'created_at']
        read_only_fields = ['id', 'ticket', 'author', 'created_at']


class EventSerializer(serializers.ModelSerializer):
    class Meta:
        model = TicketEvent
        fields = ['id', 'ticket', 'actor', 'event_type', 'old_status', 'new_status', 'old_assignee', 'new_assignee', 'created_at']
        read_only_fields = fields
