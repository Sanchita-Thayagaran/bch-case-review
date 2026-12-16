from django.shortcuts import render, get_object_or_404

from django.contrib.auth.decorators import login_required
from .models import Case

@login_required
def case_list(request):
    cases = Case.objects.filter(owner=request.user)
    return render(request, "cases/case_list.html", {"cases": cases})

@login_required
def case_detail(request, pk):
    case = get_object_or_404(Case, pk=pk, owner=request.user)
    return render(request, "cases/case_detail.html", {"case": case, "events": case.events.select_related("user")[:20]})