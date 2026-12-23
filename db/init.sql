CREATE TABLE invoices (
    id          integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    vendor      text NOT NULL,
    description text NOT NULL,
    amount      numeric(12, 2) NOT NULL,
    currency    char(3) NOT NULL,
    due_date    date NOT NULL,
    status      text NOT NULL CHECK (status IN ('pending', 'paid', 'overdue'))
);

INSERT INTO invoices (vendor, description, amount, currency, due_date, status) VALUES
    ('Northwind Hosting', 'Cloud servers, November', 1240.50, 'USD', '2026-12-15', 'overdue'),
    ('Paper & Co', 'Office stationery', 86.20, 'USD', '2027-01-10', 'pending'),
    ('Brightline Legal', 'Contract review, 12 hours', 4200.00, 'USD', '2027-01-05', 'pending'),
    ('Acme Travel', 'Flights to Berlin, 2 people', 1130.00, 'EUR', '2026-11-30', 'paid'),
    ('Unknown Supplier', 'Consulting services', 9999.99, 'USD', '2026-12-24', 'pending');
