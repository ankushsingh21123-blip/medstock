# MedStock

Medicine inventory API with expiry and low-stock tracking, built as a Django full-stack project.

Add medicines with batch, quantity, reorder level and expiry. Dispense units against a medicine (rejected if stock would go negative) and keep a dispense log per item. The list view flags anything at or below its reorder level and anything already expired.

## Stack

- Django 5 (no DRF, plain JSON views) with SQLite
- Server-rendered single page at `/` talking to the JSON API
- 14 Django tests including rollback on log failure, competing stock changes, validation and recent history

## API

- `GET /api/health`
- `GET|POST /api/medicines`
- `POST /api/medicines/<name>/dispense`
- `GET /api/medicines/<name>/history`

## Try the inventory flow

Use fictional items only. Add an item with quantity 2 and leave the reorder level blank. The default threshold is 10, so the item shows **Low stock**. Choose **Dispense 1** and **History** to check the latest entry. After a second dispense the stock reaches zero and the control is disabled. The history endpoint returns the latest ten entries, newest first.

A single transaction records the dispense and subtracts stock only when enough units remain. A conflict returns HTTP 409. If a request is interrupted, refresh the stock and check history before submitting again. Separate successful requests each count as a dispense.

The demo uses one row per name. Batch identifies that row, and expiry is an inventory flag for dates on or before today. There are no user accounts. The serverless demo uses temporary SQLite storage, so entries may disappear on restart or differ between instances.

## Run locally

```
python -m pip install -r requirements.txt
python manage.py migrate --run-syncdb
python manage.py test inventory     # 14 tests
python manage.py runserver
```

Synthetic demo data only, no accounts. AI-assisted project.
