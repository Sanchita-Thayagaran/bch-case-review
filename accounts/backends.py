from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend


class EmailBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        if not username or not password or "@" not in username:
            return None
        users = get_user_model().objects.filter(email__iexact=username)
        if users.count() != 1:
            get_user_model()().set_password(password)
            return None
        user = users.get()
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None