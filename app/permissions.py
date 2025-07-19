from rest_framework.permissions import BasePermission


class IsOwnerOrAdmin(BasePermission):
    """
    Admin foydalanuvchi barcha bookinglarni ko'ra oladi,
    oddiy foydalanuvchi esa faqat o'zining bookingini ko'ra oladi.
    """

    def has_object_permission(self, request, view, obj):
        if request.user and request.user.is_staff:
            return True
        return obj.user == request.user
