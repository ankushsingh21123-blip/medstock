import json
from unittest.mock import patch

from django.db.models import QuerySet

from django.test import Client, TestCase

from .models import Dispense, Medicine


class MedStockTests(TestCase):
    def setUp(self):
        self.c = Client()

    def post(self, url, payload):
        return self.c.post(url, data=json.dumps(payload), content_type="application/json")

    def test_health_and_page(self):
        self.assertEqual(self.c.get("/api/health").json()["service"], "medstock")
        self.assertContains(self.c.get("/"), "MedStock")

    def test_add_and_list(self):
        r = self.post("/api/medicines", {"name": "Paracetamol", "quantity": 40, "reorder_level": 10})
        self.assertEqual(r.status_code, 201)
        body = self.c.get("/api/medicines").json()
        self.assertEqual(len(body["medicines"]), 1)
        self.assertEqual(body["low_stock"], [])

    def test_duplicate_name_conflict(self):
        self.post("/api/medicines", {"name": "Aspirin"})
        r = self.post("/api/medicines", {"name": "aspirin"})
        self.assertEqual(r.status_code, 409)

    def test_validation(self):
        self.assertEqual(self.post("/api/medicines", {"name": ""}).status_code, 400)
        self.assertEqual(self.post("/api/medicines", {"name": "X", "quantity": -5}).status_code, 400)
        self.assertEqual(self.post("/api/medicines", {"name": "X", "expiry": "31-12-2027"}).status_code, 400)

    def test_dispense_reduces_stock_and_logs(self):
        self.post("/api/medicines", {"name": "Insulin", "quantity": 5, "reorder_level": 2})
        r = self.post("/api/medicines/Insulin/dispense", {"units": 3, "note": "ward"})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Medicine.objects.get(name="Insulin").quantity, 2)
        hist = self.c.get("/api/medicines/insulin/history").json()
        self.assertEqual(hist["dispenses"][0]["units"], 3)

    def test_dispense_over_stock_rejected(self):
        self.post("/api/medicines", {"name": "Saline", "quantity": 1})
        self.assertEqual(self.post("/api/medicines/Saline/dispense", {"units": 2}).status_code, 409)

    def test_low_stock_and_expired_flags(self):
        self.post("/api/medicines", {"name": "Bandage", "quantity": 1, "reorder_level": 5})
        self.post("/api/medicines", {"name": "OldSyrup", "quantity": 9, "expiry": "2020-01-01"})
        body = self.c.get("/api/medicines").json()
        self.assertIn("Bandage", body["low_stock"])
        self.assertIn("OldSyrup", body["expired"])

    def test_missing_medicine_404(self):
        self.assertEqual(self.post("/api/medicines/Ghost/dispense", {"units": 1}).status_code, 404)
        self.assertEqual(self.c.get("/api/medicines/Ghost/history").status_code, 404)

    def test_method_not_allowed(self):
        self.assertEqual(self.c.delete("/api/medicines").status_code, 405)

    def test_reject_bad_payloads_without_writing_stock(self):
        for body in [[], None, {"name": None}, {"name": "A/B"}, {"name": ".", "quantity": 2},
                     {"name": "A", "expiry": 123}, {"name": "A", "quantity": 2**70},
                     {"name": "A", "reorder_level": True}, {"name": "A", "batch": []}]:
            with self.subTest(body=body):
                self.assertEqual(self.post("/api/medicines", body).status_code, 400)
        self.assertFalse(Medicine.objects.exists())

    def test_invalid_dispense_does_not_change_stock(self):
        m = Medicine.objects.create(name="Item", quantity=5)
        for body in [None, [], {"units": True}, {"units": 1.5}, {"units": 1, "note": {}}]:
            with self.subTest(body=body):
                self.assertEqual(self.post("/api/medicines/Item/dispense", body).status_code, 400)
        m.refresh_from_db()
        self.assertEqual(m.quantity, 5)
        self.assertFalse(m.dispenses.exists())

    def test_dispense_rolls_back_when_log_fails(self):
        m = Medicine.objects.create(name="Item", quantity=5)
        with patch.object(Dispense.objects, "create", side_effect=RuntimeError("write failed")):
            with self.assertRaisesRegex(RuntimeError, "write failed"):
                self.post("/api/medicines/Item/dispense", {"units": 2})
        m.refresh_from_db()
        self.assertEqual(m.quantity, 5)
        self.assertFalse(m.dispenses.exists())

    def test_stale_read_cannot_overdraw(self):
        m = Medicine.objects.create(name="Item", quantity=5)
        # Another writer consumed four units after the initial lookup.
        Medicine.objects.filter(pk=m.pk).update(quantity=1)
        with patch.object(QuerySet, "first", return_value=m):
            response = self.post("/api/medicines/Item/dispense", {"units": 2})
        self.assertEqual(response.status_code, 409)
        m.refresh_from_db()
        self.assertEqual(m.quantity, 1)
        self.assertFalse(m.dispenses.exists())

    def test_latest_ten_dispenses(self):
        m = Medicine.objects.create(name="Item", quantity=12)
        for i in range(12):
            Dispense.objects.create(medicine=m, units=1, note=str(i))
        rows = self.c.get("/api/medicines/Item/history").json()["dispenses"]
        self.assertEqual([row["note"] for row in rows], [str(i) for i in range(11, 1, -1)])
        self.assertEqual(self.c.post("/api/medicines/Item/history").status_code, 405)
