from .models import CaseEvent

def record_event(case, user, field, old, new):
    old, new = str(old), str(new)
    if old == new:
        return None
    return CaseEvent.objects.create(
        case=case, user=user, field=field, old_value=old, new_value=new
    )