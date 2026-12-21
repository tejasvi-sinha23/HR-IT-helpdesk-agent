CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS employees (
  employee_id TEXT PRIMARY KEY,
  full_name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  department TEXT NOT NULL,
  manager_employee_id TEXT REFERENCES employees(employee_id),
  employment_status TEXT NOT NULL DEFAULT 'active' CHECK (employment_status IN ('active', 'inactive')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS leave_balances (
  employee_id TEXT PRIMARY KEY REFERENCES employees(employee_id) ON DELETE CASCADE,
  annual_days NUMERIC(5,2) NOT NULL DEFAULT 0 CHECK (annual_days >= 0),
  sick_days NUMERIC(5,2) NOT NULL DEFAULT 0 CHECK (sick_days >= 0),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS it_assets (
  asset_id BIGSERIAL PRIMARY KEY,
  employee_id TEXT REFERENCES employees(employee_id) ON DELETE SET NULL,
  asset_type TEXT NOT NULL,
  make_model TEXT NOT NULL,
  serial_number TEXT UNIQUE NOT NULL,
  assigned_at DATE,
  asset_status TEXT NOT NULL DEFAULT 'assigned' CHECK (asset_status IN ('assigned', 'in_stock', 'repair', 'retired'))
);

CREATE TABLE IF NOT EXISTS tickets (
  ticket_id BIGSERIAL PRIMARY KEY,
  employee_id TEXT NOT NULL REFERENCES employees(employee_id),
  category TEXT NOT NULL CHECK (category IN ('HR', 'IT', 'Facilities', 'Other')),
  priority TEXT NOT NULL DEFAULT 'normal' CHECK (priority IN ('low', 'normal', 'high', 'urgent')),
  subject TEXT NOT NULL,
  description TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'in_progress', 'waiting', 'resolved', 'closed')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO employees (employee_id, full_name, email, department, manager_employee_id) VALUES
  ('E101', 'Avery Chen', 'avery.chen@example.com', 'People Operations', NULL),
  ('E102', 'Jordan Patel', 'jordan.patel@example.com', 'Engineering', 'E101'),
  ('E103', 'Morgan Rivera', 'morgan.rivera@example.com', 'Finance', 'E101'),
  ('E104', 'Casey Thompson', 'casey.thompson@example.com', 'Customer Support', 'E101'),
  ('E105', 'Riley Okafor', 'riley.okafor@example.com', 'IT', 'E101')
ON CONFLICT (employee_id) DO NOTHING;

INSERT INTO leave_balances (employee_id, annual_days, sick_days) VALUES
  ('E101', 14.00, 8.00), ('E102', 18.50, 7.00), ('E103', 11.00, 9.00),
  ('E104', 16.00, 6.00), ('E105', 20.00, 10.00)
ON CONFLICT (employee_id) DO NOTHING;

INSERT INTO it_assets (employee_id, asset_type, make_model, serial_number, assigned_at, asset_status) VALUES
  ('E101', 'Laptop', 'Lenovo ThinkPad T14 Gen 4', 'HD-LT-0101', '2025-01-13', 'assigned'),
  ('E102', 'Laptop', 'Apple MacBook Pro 14-inch', 'HD-LT-0102', '2025-02-03', 'assigned'),
  ('E103', 'Laptop', 'Dell Latitude 5450', 'HD-LT-0103', '2024-11-18', 'assigned'),
  ('E104', 'Laptop', 'Lenovo ThinkPad T14 Gen 4', 'HD-LT-0104', '2025-03-10', 'assigned'),
  ('E105', 'Laptop', 'Dell Latitude 5450', 'HD-LT-0105', '2024-09-23', 'assigned')
ON CONFLICT (serial_number) DO NOTHING;
