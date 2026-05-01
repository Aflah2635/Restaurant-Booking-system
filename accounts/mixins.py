from django.contrib.auth.mixins import UserPassesTestMixin

class RoleRequiredMixin(UserPassesTestMixin):
    """
    Mixin for class-based views to enforce role accessibility.
    Usage: Inherit from this mixin and specify `allowed_roles = ['Admin', 'Staff']`.
    """
    allowed_roles = []

    def test_func(self):
        if not self.request.user.is_authenticated:
            return False
        return self.request.user.role in self.allowed_roles
