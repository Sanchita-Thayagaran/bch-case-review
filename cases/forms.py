from django import forms

from .models import Case
class CaseReviewForm(forms.ModelForm):
    note = forms.CharField(max_length=2000, required=False, widget=forms.Textarea)
    class Meta:
        model = Case
        fields = ["status", "note"]
        widgets = { "note": forms.Textarea(attrs={"rows":4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["note"].required = False