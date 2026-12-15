from django.shortcuts import render

from django.contrib.auth.decorators import login_required
from .models import Case

@login_required
def case_list(request):
    cases = Case.objects.filter(owner=request.user)
    return render(request, "cases/case_list.html", {"cases": cases})