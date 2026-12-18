from django.shortcuts import render, get_object_or_404, redirect
from django.db import transaction
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import Case, Marker
from .forms import CaseReviewForm
from .history import record_event

import json
import math

from django.http import JsonResponse
from django.views.decorators.http import require_http_methods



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
            messages.success(request, "Saved.")
            return redirect("case_detail", pk=case.pk)
    else:
        form = CaseReviewForm(instance=case)
    events = list(case.events.exclude(field="markers").select_related("user")[:20])
    labels = dict(Case._meta.get_field("status").choices)
    for e in events:
        if e.field == "status":
            e.old_value = labels.get(e.old_value, e.old_value)
            e.new_value = labels.get(e.new_value, e.new_value)
    return render(
        request,
        "cases/case_detail.html",
        {"case": case, "form": form, "events": events},
    )

ALLOWED_PARTS = {"", "Femur", "Tibia", "Fibula", "Patella", "Cartilage"}
MAX_MARKERS = 100
def marker_json(marker):
    return {
        "id": marker.id,
        "part": marker.part,
        "x": marker.x,
        "y": marker.y,
        "z": marker.z,
    }

@login_required
@require_http_methods(["GET", "POST", "DELETE"])
def case_markers(request, pk):
    case = get_object_or_404(Case, pk=pk, owner=request.user)

    if request.method == "POST":
        try:
            data = json.loads(request.body)
            x, y, z = (float(data[key]) for key in ("x", "y", "z"))
            part = str(data.get("part", ""))[:50]
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
            return JsonResponse({"error": "Send x, y and z as numbers."}, status=400)
        if part not in ALLOWED_PARTS:
            return JsonResponse({"error": "Unknown part."}, status=400)
        if not all(math.isfinite(value) for value in (x, y, z)):
            return JsonResponse({"error": "Send x, y and z as numbers."}, status=400)
        if case.markers.count() >= MAX_MARKERS:
            return JsonResponse({"error": "Too many markers on this case."}, status=400)
        with transaction.atomic():
            marker = Marker.objects.create(
                case=case, created_by=request.user, part=part, x=x, y=y, z=z
            )
            record_event(case, request.user, "markers", "", f"added on {part or 'model'}")
        return JsonResponse(marker_json(marker), status=201)

    if request.method == "DELETE":
        with transaction.atomic():
            deleted, _ = case.markers.all().delete()
            if deleted:
                record_event(case, request.user, "markers", f"{deleted} markers", "cleared")
        return JsonResponse({"deleted": deleted})

    return JsonResponse({"markers": [marker_json(m) for m in case.markers.all()]})