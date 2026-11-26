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
    category_name = serializers.CharField(source='category.name', read_only=True)
    applicant_name = serializers.CharField(source='applicant.username', read_only=True)
    assignee_name = serializers.CharField(source='assignee.username', read_only=True, default=None)

    class Meta:
        model = Ticket
        fields = ['id', 'category', 'subject', 'description', 'priority', 'status', 'applicant', 'assignee', 'response_deadline', 'created_at', 'updated_at', 'is_overdue', 'category_name', 'applicant_name', 'assignee_name']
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
    author_name = serializers.CharField(source='author.username', read_only=True)
    class Meta:
        model = Comment
        fields = ['id', 'ticket', 'author', 'text', 'created_at', 'author_name']
        read_only_fields = ['id', 'ticket', 'author', 'created_at']


class EventSerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source='actor.username', read_only=True)
    old_assignee_name = serializers.CharField(source='old_assignee.username', read_only=True, default=None)
    new_assignee_name = serializers.CharField(source='new_assignee.username', read_only=True, default=None)
    class Meta:
        model = TicketEvent
        fields = ['id', 'ticket', 'actor', 'event_type', 'old_status', 'new_status', 'old_assignee', 'new_assignee', 'created_at', 'actor_name', 'old_assignee_name', 'new_assignee_name']
        read_only_fields = fields
