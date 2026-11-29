from rest_framework.permissions import BasePermission, SAFE_METHODS

class IsPortfolioOwnerOrReadOnly(BasePermission):
    message = "Only the portfolio owner can change projects."

    def has_permission(self, request, view):
        return (
            request.method in SAFE_METHODS
            or request.user.is_superuser
        )

class IsEducationOwnerOrReadOnly(IsPortfolioOwnerOrReadOnly):
    message = "Hanya pemilik portofolio dapat menambah data edukasi."


class IsPortfolioOwnerOrEditorOrReadOnly(BasePermission):
    """Izin edit mengikuti permission model yang juga dipakai view HTML."""

    message = "Hanya pemilik dapat menambah/menghapus; Editor dapat mengubah penghargaan."
    edit_permission = "main.change_award"

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        if not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        return (
            request.method in ("PUT", "PATCH")
            and request.user.has_perm(self.edit_permission)
        )


class IsExperienceOwnerOrEditorOrReadOnly(IsPortfolioOwnerOrEditorOrReadOnly):
    edit_permission = "main.change_experience"
    message = "Hanya pemilik dapat menambah/menghapus; Editor dapat mengubah pengalaman."
