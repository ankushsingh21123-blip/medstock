import json
from datetime import date

from django.db import IntegrityError, transaction
from django.db.models import F
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .models import Dispense, Medicine
from .page import PAGE


def read_object(request):
    try:
        data = json.loads(request.body or b"{}")
    except (ValueError, RecursionError):
        return None
    return data if isinstance(data, dict) else None


def valid_count(value):
    # The web client must also be able to represent every unit exactly.
    return type(value) is int and 0 <= value <= 2**53 - 1


def valid_text(value, limit):
    return (isinstance(value, str) and len(value) <= limit
            and all(char.isprintable() for char in value))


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
    data = read_object(request)
    if data is None:
        return JsonResponse({"error": "expected a JSON object"}, status=400)
    name = data.get("name")
    if (not valid_text(name, 80) or name.strip() in {"", ".", ".."} or "/" in name):
        return JsonResponse({"error": "use a name up to 80 characters without slashes"}, status=400)
    name = name.strip()
    batch = data.get("batch", "")
    if not valid_text(batch, 40):
        return JsonResponse({"error": "batch must be text up to 40 characters"}, status=400)
    qty = data.get("quantity", 0)
    level = data.get("reorder_level", 10)
    if not valid_count(qty) or not valid_count(level):
        return JsonResponse({"error": "use nonnegative whole numbers for quantity and reorder level"}, status=400)
    expiry = data.get("expiry")
    if expiry is None or expiry == "":
        expiry = None
    else:
        try:
            parsed = date.fromisoformat(expiry)
            if expiry != parsed.isoformat():
                raise ValueError
            expiry = parsed
        except (TypeError, ValueError):
            return JsonResponse({"error": "expiry must be YYYY-MM-DD"}, status=400)
    if Medicine.objects.filter(name__iexact=name).exists():
        return JsonResponse({"error": "medicine already exists"}, status=409)
    try:
        with transaction.atomic():
            m = Medicine.objects.create(name=name, batch=batch, quantity=qty,
                                        reorder_level=level, expiry=expiry)
    except IntegrityError:
        if Medicine.objects.filter(name__iexact=name).exists():
            return JsonResponse({"error": "medicine already exists"}, status=409)
        raise
    return JsonResponse(m.as_dict(), status=201)


@csrf_exempt
def dispense(request, name):
    m = Medicine.objects.filter(name__iexact=name).first()
    if not m:
        return JsonResponse({"error": "not found"}, status=404)
    if request.method != "POST":
        return JsonResponse({"error": "method not allowed"}, status=405)
    data = read_object(request)
    if data is None:
        return JsonResponse({"error": "expected a JSON object"}, status=400)
    units = data.get("units")
    if not valid_count(units) or units == 0:
        return JsonResponse({"error": "units must be a positive whole number"}, status=400)
    note = data.get("note", "")
    if not valid_text(note, 120):
        return JsonResponse({"error": "note must be text up to 120 characters"}, status=400)
    with transaction.atomic():
        updated = Medicine.objects.filter(pk=m.pk, quantity__gte=units).update(
            quantity=F("quantity") - units
        )
        if not updated:
            return JsonResponse({"error": "not enough stock"}, status=409)
        Dispense.objects.create(medicine=m, units=units, note=note)
        m.refresh_from_db()
    return JsonResponse({"medicine": m.as_dict(), "dispensed": units}, status=201)


def history(request, name):
    if request.method != "GET":
        return JsonResponse({"error": "method not allowed"}, status=405)
    m = Medicine.objects.filter(name__iexact=name).first()
    if not m:
        return JsonResponse({"error": "not found"}, status=404)
    rows = [{"units": d.units, "note": d.note, "at": d.created.isoformat()} for d in m.dispenses.order_by("-created", "-pk")[:10]]
    return JsonResponse({"medicine": m.name, "dispenses": rows})
