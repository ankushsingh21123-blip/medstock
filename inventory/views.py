import json
from datetime import date

from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .models import Dispense, Medicine
from .page import PAGE


def index(request):
    return HttpResponse(PAGE, content_type="text/html")


def health(request):
    return JsonResponse({"status": "ok", "service": "medstock"})


@csrf_exempt
def medicines(request):
    if request.method == "GET":
        rows = [m.as_dict() for m in Medicine.objects.order_by("name")]
        low = [r["name"] for r in rows if r["low_stock"]]
        expiring = [r["name"] for r in rows if r["expiry"] and r["expiry"] <= str(date.today())]
        return JsonResponse({"medicines": rows, "low_stock": low, "expired": expiring})
    if request.method != "POST":
        return JsonResponse({"error": "method not allowed"}, status=405)
    try:
        data = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "invalid json"}, status=400)
    name = str(data.get("name", "")).strip()
    if not name or len(name) > 80:
        return JsonResponse({"error": "name is required (max 80 chars)"}, status=400)
    qty = data.get("quantity", 0)
    if not isinstance(qty, int) or isinstance(qty, bool) or qty < 0:
        return JsonResponse({"error": "quantity must be a whole number >= 0"}, status=400)
    level = data.get("reorder_level", 10)
    if not isinstance(level, int) or isinstance(level, bool) or level < 0:
        return JsonResponse({"error": "reorder_level must be a whole number >= 0"}, status=400)
    expiry = data.get("expiry") or None
    if expiry:
        try:
            expiry = date.fromisoformat(expiry)
        except ValueError:
            return JsonResponse({"error": "expiry must be YYYY-MM-DD"}, status=400)
    if Medicine.objects.filter(name__iexact=name).exists():
        return JsonResponse({"error": "medicine already exists"}, status=409)
    m = Medicine.objects.create(name=name, batch=str(data.get("batch", ""))[:40],
                                quantity=qty, reorder_level=level, expiry=expiry)
    return JsonResponse(m.as_dict(), status=201)


@csrf_exempt
def dispense(request, name):
    m = Medicine.objects.filter(name__iexact=name).first()
    if not m:
        return JsonResponse({"error": "not found"}, status=404)
    if request.method != "POST":
        return JsonResponse({"error": "method not allowed"}, status=405)
    try:
        data = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "invalid json"}, status=400)
    units = data.get("units")
    if not isinstance(units, int) or isinstance(units, bool) or units <= 0:
        return JsonResponse({"error": "units must be a whole number > 0"}, status=400)
    if units > m.quantity:
        return JsonResponse({"error": "not enough stock"}, status=409)
    m.quantity -= units
    m.save()
    Dispense.objects.create(medicine=m, units=units, note=str(data.get("note", ""))[:120])
    return JsonResponse({"medicine": m.as_dict(), "dispensed": units}, status=201)


def history(request, name):
    m = Medicine.objects.filter(name__iexact=name).first()
    if not m:
        return JsonResponse({"error": "not found"}, status=404)
    rows = [{"units": d.units, "note": d.note, "at": d.created.isoformat()} for d in m.dispenses.all()[:10]]
    return JsonResponse({"medicine": m.name, "dispenses": rows})
