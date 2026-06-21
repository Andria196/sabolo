from rest_framework import permissions


class IsOwnerOrReadOnly(permissions.BasePermission):
    """Only the member who created a Loan/Review can edit or delete it."""

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.member.user == request.user


class IsStaffOrReadOnly(permissions.BasePermission):
    """
    Anyone authenticated can read (list/retrieve) catalogue resources
    (Author, Genre, Book) but only staff/admin users can create/update/delete.
    """

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return request.user and request.user.is_authenticated
        return request.user and request.user.is_authenticated and request.user.is_staff
