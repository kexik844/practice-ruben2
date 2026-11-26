from django.contrib import admin
from .models import Comment, Ticket, TicketCategory, TicketEvent

admin.site.register(TicketCategory)
# Changes to tickets and history are performed through the API so that transitions are audited.
@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ('subject', 'status', 'priority', 'applicant', 'assignee', 'response_deadline')
    readonly_fields = tuple(field.name for field in Ticket._meta.fields)
    def has_add_permission(self, request):
        return False
    def has_delete_permission(self, request, obj=None):
        return False

@admin.register(Comment, TicketEvent)
class HistoryAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False
