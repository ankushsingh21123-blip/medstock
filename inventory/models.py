from django.db import models


class Medicine(models.Model):
    name = models.CharField(max_length=80, unique=True)
    batch = models.CharField(max_length=40, blank=True)
    quantity = models.IntegerField(default=0)
    reorder_level = models.IntegerField(default=10)
    expiry = models.DateField(null=True, blank=True)

    def as_dict(self):
        return {"name": self.name, "batch": self.batch, "quantity": self.quantity,
                "reorder_level": self.reorder_level,
                "expiry": self.expiry.isoformat() if self.expiry else None,
                "low_stock": self.quantity <= self.reorder_level}


class Dispense(models.Model):
    medicine = models.ForeignKey(Medicine, on_delete=models.CASCADE, related_name="dispenses")
    units = models.IntegerField()
    note = models.CharField(max_length=120, blank=True)
    created = models.DateTimeField(auto_now_add=True)
