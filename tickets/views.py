from django.db import transaction
from django.db.models import Count, Q
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django_filters import rest_framework as filters
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import Ticket, TicketCategory, TicketEvent
from .permissions import APPLICANT, OPERATOR, ADMIN, TicketPermission, role
from .serializers import (
    AssignmentSerializer, CategorySerializer, CommentSerializer, EventSerializer,
    StatusSerializer, TicketSerializer, TicketTextSerializer,
)


class TicketFilter(filters.FilterSet):
    overdue = filters.BooleanFilter(method='filter_overdue')

    class Meta:
        model = Ticket
        fields = ['status', 'category', 'priority', 'assignee']

    def filter_overdue(self, queryset, name, value):
        overdue = Q(status=Ticket.Status.NEW, response_deadline__lt=timezone.now())
        return queryset.filter(overdue if value else ~overdue)


class TicketCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = TicketCategory.objects.all().order_by('name')
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticated]


class TicketViewSet(viewsets.ModelViewSet):
    serializer_class = TicketSerializer
    permission_classes = [TicketPermission]
    filterset_class = TicketFilter
    search_fields = ['subject']
    http_method_names = ['get', 'post', 'put', 'patch', 'head', 'options']

    def scoped_queryset(self):
        current = role(self.request.user)
        qs = Ticket.objects.all()
        if current == ADMIN:
            return qs
        if current == OPERATOR:
            return qs.filter(assignee=self.request.user)
        if current == APPLICANT:
            return qs.filter(applicant=self.request.user)
        return qs.none()

    def get_queryset(self):
        return self.scoped_queryset().select_related('category', 'applicant', 'assignee')

    def locked_ticket(self):
        qs = self.filter_queryset(self.scoped_queryset()).select_for_update()
        ticket = get_object_or_404(qs, pk=self.kwargs['pk'])
        self.check_object_permissions(self.request, ticket)
        return ticket

    def require_fields(self, allowed):
        if set(self.request.data) - set(allowed):
            raise PermissionDenied('Переданы поля, которые нельзя изменять этим действием.')

    def create(self, request, *args, **kwargs):
        if role(request.user) != APPLICANT:
            raise PermissionDenied('Создавать обращения может только заявитель.')
        self.require_fields(['category', 'subject', 'description', 'priority', 'response_deadline'])
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save(applicant=self.request.user)

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        ticket = self.locked_ticket()
        current = role(request.user)
        if 'status' in request.data:
            if current not in (OPERATOR, ADMIN):
                raise PermissionDenied('Менять статус может только исполнитель или администратор.')
            self.require_fields(['status'])
            return self.change_status(ticket)
        if current != APPLICANT or ticket.status != Ticket.Status.NEW:
            raise PermissionDenied('Тему и описание может изменить заявитель только в статусе «Новая».')
        self.require_fields(['subject', 'description'])
        serializer = TicketTextSerializer(ticket, data=request.data, partial=kwargs.pop('partial', False))
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(self.get_serializer(ticket).data)

    def change_status(self, ticket):
        serializer = StatusSerializer(data=self.request.data)
        serializer.is_valid(raise_exception=True)
        target = serializer.validated_data['status']
        current = role(self.request.user)
        transitions = {
            Ticket.Status.NEW: {Ticket.Status.IN_PROGRESS},
            Ticket.Status.IN_PROGRESS: {Ticket.Status.CLOSED},
            Ticket.Status.CLOSED: {Ticket.Status.IN_PROGRESS} if current == ADMIN else set(),
        }
        if ticket.status == Ticket.Status.CLOSED and current != ADMIN:
            raise PermissionDenied('Повторно открыть обращение может только администратор.')
        if target not in transitions[ticket.status]:
            raise ValidationError({'status': 'Недопустимый переход статуса.'})
        old = ticket.status
        ticket.status = target
        ticket.save(update_fields=['status', 'updated_at'])
        TicketEvent.objects.create(ticket=ticket, actor=self.request.user, old_status=old, new_status=target)
        return Response(self.get_serializer(ticket).data)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def assign(self, request, pk=None):
        if role(request.user) != ADMIN:
            raise PermissionDenied('Назначать исполнителя может только администратор.')
        ticket = self.locked_ticket()
        self.require_fields(['assignee'])
        if ticket.status == Ticket.Status.CLOSED:
            raise ValidationError('Закрытое обращение нельзя назначить.')
        serializer = AssignmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        assignee = serializer.validated_data['assignee']
        old = ticket.assignee_id
        ticket.assignee = assignee
        ticket.save(update_fields=['assignee', 'updated_at'])
        TicketEvent.objects.create(
            ticket=ticket, actor=request.user, event_type=TicketEvent.Type.ASSIGNMENT,
            old_status=ticket.status, new_status=ticket.status,
            old_assignee_id=old, new_assignee=assignee,
        )
        return Response(self.get_serializer(ticket).data)

    @action(detail=True, methods=['get', 'post'])
    @transaction.atomic
    def comments(self, request, pk=None):
        if request.method == 'GET':
            ticket = self.get_object()
            return Response(CommentSerializer(ticket.comments.select_related('author'), many=True).data)
        ticket = self.locked_ticket()
        self.require_fields(['text'])
        if ticket.status == Ticket.Status.CLOSED:
            raise ValidationError('Нельзя добавить комментарий к закрытому обращению.')
        serializer = CommentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(ticket=ticket, author=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'])
    def operators(self, request):
        if role(request.user) != ADMIN:
            raise PermissionDenied('Список исполнителей доступен только администратору.')
        users = get_user_model().objects.filter(is_active=True, groups__name=OPERATOR).distinct().order_by('username')
        return Response([{'id': user.pk, 'username': user.username} for user in users if role(user) == OPERATOR])

    @action(detail=False, methods=['get'])
    def summary(self, request):
        qs = self.scoped_queryset()
        def counts(field, choices):
            result = dict(qs.values_list(field).annotate(total=Count('pk')).order_by())
            return {key: result.get(key, 0) for key, label in choices}
        return Response({
            'total': qs.count(),
            'status': counts('status', Ticket.Status.choices),
            'priority': counts('priority', Ticket.Priority.choices),
        })

    @action(detail=True, methods=['get'])
    def events(self, request, pk=None):
        ticket = self.get_object()
        return Response(EventSerializer(ticket.events.select_related('actor', 'old_assignee', 'new_assignee'), many=True).data)
