from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django_filters import rest_framework as filters
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from .models import Ticket, TicketCategory, TicketEvent
from .serializers import CategorySerializer, CommentSerializer, EventSerializer, TicketSerializer, is_operator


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


class TicketViewSet(viewsets.ModelViewSet):
    serializer_class = TicketSerializer
    filterset_class = TicketFilter
    search_fields = ['subject']
    http_method_names = ['get', 'post', 'put', 'patch', 'head', 'options']

    def get_queryset(self):
        qs = Ticket.objects.select_related('category', 'applicant', 'assignee')
        if not is_operator(self.request.user):
            qs = qs.filter(applicant=self.request.user)
        return qs

    def perform_create(self, serializer):
        serializer.save(applicant=self.request.user)

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        ticket = self.get_queryset().select_for_update().get(pk=self.get_object().pk)
        serializer = self.get_serializer(ticket, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        old_status = ticket.status
        ticket = serializer.save()
        if ticket.status != old_status:
            TicketEvent.objects.create(ticket=ticket, actor=request.user, old_status=old_status, new_status=ticket.status)
        return Response(serializer.data)

    @action(detail=True, methods=['get', 'post'])
    def comments(self, request, pk=None):
        if request.method == 'GET':
            ticket = self.get_object()
            return Response(CommentSerializer(ticket.comments.select_related('author'), many=True).data)
        with transaction.atomic():
            ticket = self.get_queryset().select_for_update().get(pk=self.get_object().pk)
            if ticket.status == Ticket.Status.CLOSED:
                raise ValidationError('Нельзя добавить комментарий к закрытому обращению.')
            serializer = CommentSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save(ticket=ticket, author=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get'])
    def events(self, request, pk=None):
        ticket = self.get_object()
        return Response(EventSerializer(ticket.events.select_related('actor'), many=True).data)
