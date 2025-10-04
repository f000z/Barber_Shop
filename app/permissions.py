from rest_framework.permissions import BasePermission

class IsOwnerOrAdmin(BasePermission):
    """
    Admin foydalanuvchi hamma bookingni ko'ra oladi,
    oddiy foydalanuvchi esa faqat o'z bookingini ko'ra oladi.
    """

    def has_object_permission(self, request, view, obj):
        return request.user.is_staff or obj.user == request.user
