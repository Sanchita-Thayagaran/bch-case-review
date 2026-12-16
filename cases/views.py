from django.shortcuts import render, get_object_or_404, redirect
from django.db import transaction

from django.contrib.auth.decorators import login_required
from .models import Case
from .forms import CaseReviewForm
from .history import record_event

@login_required
def case_list(request):
    cases = Case.objects.filter(owner=request.user)
    return render(request, "cases/case_list.html", {"cases": cases})

@login_required
def case_detail(request, pk):
    case = get_object_or_404(Case, pk=pk, owner=request.user)
    if request.method == "POST":
        old = {"status": case.status, "note": case.note}
        form = CaseReviewForm(request.POST, instance=case)
        if form.is_valid():
            with transaction.atomic():
                form.save()
                for field in ("status", "note"):
                    record_event(case, request.user, field, old[field], getattr(case, field))
            return redirect("case_detail", pk=case.pk)
    else:
        form = CaseReviewForm(instance=case)
    events = case.events.select_related("user")[:20]
    return render(
        request,
        "cases/case_detail.html",
        {"case": case, "form": form, "events": events},
    )