-- Migration 0003: Add Clubhouse owner Kanban fulfillment stages, shipping/tracking fields,
-- internal studio notes, inquiry pipeline fields, and an owner audit log.
-- Note: SQLite ALTER TABLE ADD COLUMN requires constant defaults; updated_at/shipped_at/
-- delivered_at are populated explicitly on write.

ALTER TABLE orders ADD COLUMN fulfillment_stage TEXT NOT NULL DEFAULT 'new'
  CHECK (fulfillment_stage IN ('new', 'printing', 'finishing', 'ready', 'shipped', 'delivered', 'cancelled'));
ALTER TABLE orders ADD COLUMN shipping_carrier TEXT NOT NULL DEFAULT '';
ALTER TABLE orders ADD COLUMN tracking_number TEXT NOT NULL DEFAULT '';
ALTER TABLE orders ADD COLUMN tracking_url TEXT NOT NULL DEFAULT '';
ALTER TABLE orders ADD COLUMN internal_notes TEXT NOT NULL DEFAULT '';
ALTER TABLE orders ADD COLUMN shipped_at TEXT;
ALTER TABLE orders ADD COLUMN delivered_at TEXT;
ALTER TABLE orders ADD COLUMN updated_at TEXT;

UPDATE orders
SET fulfillment_stage = 'delivered'
WHERE status = 'fulfilled' AND fulfillment_stage = 'new';

CREATE INDEX IF NOT EXISTS idx_orders_stage_created ON orders (fulfillment_stage, created_at DESC);

ALTER TABLE inquiries ADD COLUMN status TEXT NOT NULL DEFAULT 'new'
  CHECK (status IN ('new', 'quoted', 'won', 'archived'));
ALTER TABLE inquiries ADD COLUMN quoted_inr INTEGER CHECK (quoted_inr IS NULL OR quoted_inr >= 0);
ALTER TABLE inquiries ADD COLUMN internal_notes TEXT NOT NULL DEFAULT '';
ALTER TABLE inquiries ADD COLUMN updated_at TEXT;

CREATE INDEX IF NOT EXISTS idx_inquiries_status_created ON inquiries (status, created_at DESC);

CREATE TABLE IF NOT EXISTS clubhouse_audit_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  timestamp_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
  actor_email TEXT NOT NULL,
  action TEXT NOT NULL,
  target TEXT NOT NULL DEFAULT '',
  detail TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_clubhouse_audit_ts ON clubhouse_audit_log (timestamp_utc DESC);
