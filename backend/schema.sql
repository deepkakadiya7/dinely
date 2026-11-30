-- RestroAI schema for Neon / Supabase Postgres.
-- The app also auto-creates these on first boot (db.init_models), but this file
-- lets you provision the database manually, e.g. in the Neon SQL editor.

CREATE TABLE IF NOT EXISTS restaurants (
  id                  SERIAL PRIMARY KEY,
  slug                VARCHAR(64) UNIQUE NOT NULL,
  name                VARCHAR(160) NOT NULL,
  city                VARCHAR(80) DEFAULT '',
  gst_rate            DOUBLE PRECISION DEFAULT 0.05,
  delivery_fee        INTEGER DEFAULT 30,
  free_delivery_above INTEGER DEFAULT 299,
  created_at          TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS menu_items (
  pk            SERIAL PRIMARY KEY,
  restaurant_id INTEGER NOT NULL REFERENCES restaurants(id),
  id            VARCHAR(64) NOT NULL,
  name_en       VARCHAR(120) NOT NULL,
  name_hi       VARCHAR(120) DEFAULT '',
  name_gu       VARCHAR(120) DEFAULT '',
  price         INTEGER NOT NULL,
  veg           BOOLEAN DEFAULT TRUE,
  jain          BOOLEAN DEFAULT FALSE,
  category      VARCHAR(40) DEFAULT '',
  emoji         VARCHAR(8) DEFAULT '',
  sold30d       INTEGER DEFAULT 0,
  available     BOOLEAN DEFAULT TRUE
);
CREATE INDEX IF NOT EXISTS ix_menu_restaurant ON menu_items(restaurant_id);

CREATE TABLE IF NOT EXISTS orders (
  id            SERIAL PRIMARY KEY,
  code          VARCHAR(16) NOT NULL,
  restaurant_id INTEGER NOT NULL REFERENCES restaurants(id),
  customer_name VARCHAR(120) DEFAULT '',
  customer_phone VARCHAR(24) DEFAULT '',
  address       TEXT DEFAULT '',
  order_type    VARCHAR(16) DEFAULT 'delivery',
  source        VARCHAR(16) DEFAULT 'website',
  status        VARCHAR(16) DEFAULT 'new',
  lang          VARCHAR(4) DEFAULT 'en',
  subtotal      INTEGER DEFAULT 0,
  gst           INTEGER DEFAULT 0,
  delivery      INTEGER DEFAULT 0,
  total         INTEGER DEFAULT 0,
  created_at    TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_orders_restaurant ON orders(restaurant_id);
CREATE INDEX IF NOT EXISTS ix_orders_code ON orders(code);

CREATE TABLE IF NOT EXISTS order_items (
  id         SERIAL PRIMARY KEY,
  order_id   INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
  item_id    VARCHAR(64) NOT NULL,
  name       VARCHAR(160) NOT NULL,
  unit_price INTEGER NOT NULL,
  qty        INTEGER DEFAULT 1,
  is_combo   BOOLEAN DEFAULT FALSE
);
CREATE INDEX IF NOT EXISTS ix_order_items_order ON order_items(order_id);

CREATE TABLE IF NOT EXISTS calls (
  id            SERIAL PRIMARY KEY,
  restaurant_id INTEGER NOT NULL REFERENCES restaurants(id),
  caller        VARCHAR(24) DEFAULT '',
  lang          VARCHAR(12) DEFAULT '',
  duration_s    INTEGER DEFAULT 0,
  outcome       VARCHAR(32) DEFAULT '',
  sentiment     VARCHAR(12) DEFAULT '',
  order_value   INTEGER DEFAULT 0,
  transcript    TEXT DEFAULT '',
  created_at    TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_calls_restaurant ON calls(restaurant_id);
