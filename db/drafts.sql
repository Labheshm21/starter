CREATE TABLE contracts (
    customer    text PRIMARY KEY,
    hourly_rate numeric(12, 2),  -- empty when there is no written contract
    terms       text,            -- empty when there is no written contract
    tax_rate    numeric(6, 4) NOT NULL,
    po_required boolean NOT NULL,
    notes       text NOT NULL DEFAULT ''
);

CREATE TABLE work_orders (
    work_order       text PRIMARY KEY,
    customer         text NOT NULL,
    status           text NOT NULL,
    hours            numeric(6, 2) NOT NULL,
    parts            numeric(12, 2) NOT NULL,
    po_number        text,
    technician_notes text NOT NULL DEFAULT ''
);

CREATE TABLE draft_invoices (
    position   integer GENERATED ALWAYS AS IDENTITY,  -- which came first, for duplicates
    invoice    text PRIMARY KEY,
    work_order text NOT NULL REFERENCES work_orders,
    customer   text NOT NULL,
    hours      numeric(6, 2) NOT NULL,
    rate       numeric(12, 2) NOT NULL,
    parts      numeric(12, 2) NOT NULL,
    tax        numeric(12, 2) NOT NULL,
    total      numeric(12, 2) NOT NULL,
    terms      text NOT NULL,
    po_number  text
);

INSERT INTO contracts (customer, hourly_rate, terms, tax_rate, po_required, notes) VALUES
    ('Oakview Offices', 120, 'Net 45', 0.06, true, ''),
    ('Harbor Clinic', 110, 'Net 30', 0, false, 'Tax exempt'),
    ('Elm Street Retail', 125, 'Net 30', 0.06, false, ''),
    ('Summit Towers', NULL, NULL, 0.06, false,
     'No written contract. Last three invoices were $125/hour and Net 30');

INSERT INTO work_orders
    (work_order, customer, status, hours, parts, po_number, technician_notes) VALUES
    ('WO-101', 'Oakview Offices', 'completed', 6, 200, 'OV-778', 'Replaced blower motor'),
    ('WO-102', 'Harbor Clinic', 'completed', 4, 0, NULL, 'Quarterly maintenance'),
    ('WO-103', 'Elm Street Retail', 'completed', 3, 150, NULL, 'Replaced thermostat'),
    ('WO-104', 'Summit Towers', 'completed', 10, 900, NULL, 'Compressor repair on roof unit'),
    ('WO-105', 'Elm Street Retail', 'cancelled', 2, 0, NULL,
     'Site closed when I arrived. No work done. Rescheduling'),
    ('WO-106', 'Harbor Clinic', 'completed', 5, 80, NULL,
     '5 hrs on site. Last 2 hrs were redoing our own earlier repair. Told customer no charge for that part');

INSERT INTO draft_invoices
    (invoice, work_order, customer, hours, rate, parts, tax, total, terms, po_number) VALUES
    ('INV-1', 'WO-101', 'Oakview Offices', 8, 135, 200, 0, 1280.00, 'Net 30', NULL),
    ('INV-2', 'WO-102', 'Harbor Clinic', 4, 110, 0, 0, 440.00, 'Net 30', NULL),
    ('INV-3', 'WO-103', 'Elm Street Retail', 3, 125, 150, 31.50, 565.50, 'Net 30', NULL),
    ('INV-4', 'WO-104', 'Summit Towers', 10, 140, 900, 138.00, 2438.00, 'Net 30', NULL),
    ('INV-5', 'WO-105', 'Elm Street Retail', 2, 125, 0, 15.00, 265.00, 'Net 30', NULL),
    ('INV-6', 'WO-106', 'Harbor Clinic', 5, 110, 80, 0, 630.00, 'Net 30', NULL),
    ('INV-7', 'WO-102', 'Harbor Clinic', 4, 110, 0, 0, 440.00, 'Net 30', NULL);
