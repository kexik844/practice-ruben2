from rest_framework.permissions import BasePermission

APPLICANT = 'Заявитель'
OPERATOR = 'Исполнитель'
ADMIN = 'Администратор'


def role(user):
    if not user.is_authenticated or not user.is_active:
        return None
    if user.is_superuser:
        return ADMIN
    names = set(user.groups.values_list('name', flat=True))
    for name in (ADMIN, OPERATOR, APPLICANT):
        if name in names:
            return name
    return None


class TicketPermission(BasePermission):
    def has_permission(self, request, view):
        return role(request.user) is not None

    def has_object_permission(self, request, view, obj):
        current = role(request.user)
        return (
            current == ADMIN
            or (current == OPERATOR and obj.assignee_id == request.user.pk)
            or (current == APPLICANT and obj.applicant_id == request.user.pk)
        )
