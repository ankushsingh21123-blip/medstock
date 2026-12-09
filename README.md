# MedStock

Medicine inventory API with expiry and low-stock tracking, built as a Django full-stack project.

Add medicines with batch, quantity, reorder level and expiry. Dispense units against a medicine (rejected if stock would go negative) and keep a dispense log per item. The list view flags anything at or below its reorder level and anything already expired.

## Stack

- Django 5 (no DRF, plain JSON views) with SQLite
- Server-rendered single page at `/` talking to the JSON API
- 9 Django tests covering add, duplicate conflict, validation, dispense, over-stock rejection, flags, 404s and method handling

## API

- `GET /api/health`
- `GET|POST /api/medicines`
- `POST /api/medicines/<name>/dispense`
- `GET /api/medicines/<name>/history`

## Run locally

```
pip install django
python manage.py test inventory     # 9 tests
python manage.py runserver
```

Synthetic demo data only, no accounts. AI-assisted project.
