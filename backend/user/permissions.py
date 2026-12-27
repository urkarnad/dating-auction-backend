from rest_framework.permissions import BasePermission


class NotBanned(BasePermission):
    message = 'Вас забанено, тому ця дія недоступна.'

    def has_permission(self, request, view):
        user = request.user
        return not getattr(user, 'is_banned', False)