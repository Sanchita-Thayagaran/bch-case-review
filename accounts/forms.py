from django import forms
from django.contrib.auth.forms import AuthenticationForm
from .models import User


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name"]

class LoginForm(AuthenticationForm):
    error_messages = { 
        **AuthenticationForm.error_messages, 
        "invalid_login": "Wrong username/email or password. Please try again.",
    }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Username or email"