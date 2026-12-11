INSERT INTO customers (id, full_name, email) VALUES
    (1, 'Amina Moyo', 'amina@example.test'),
    (2, 'Tariro Ncube', 'tariro@example.test'),
    (3, 'Kuda Dube', 'kuda@example.test');

INSERT INTO recipients (id, customer_id, full_name, phone_number) VALUES
    (1, 1, 'Tendai Moyo', '+263770000001'),
    (2, 1, 'Rudo Moyo', '+263770000002'),
    (3, 2, 'Nyasha Ncube', '+263770000003'),
    (4, 2, 'Tafadzwa Ncube', '+263770000004');

INSERT INTO transfers
    (id, customer_id, recipient_id, amount, fee, total, status, created_at)
VALUES
    (1, 1, 1,  50.00,  2.00,   52.00, 'PENDING',   CURRENT_TIMESTAMP - INTERVAL '4 hours'),
    (2, 1, 2, 100.00,  3.00,  103.00, 'PENDING',   CURRENT_TIMESTAMP - INTERVAL '2 hours'),
    (3, 1, 1,  75.00,  2.25,   77.25, 'PENDING',   CURRENT_TIMESTAMP - INTERVAL '15 minutes'),
    (4, 1, 2,  20.00,  2.00,   22.00, 'PAID',      CURRENT_TIMESTAMP - INTERVAL '3 days'),
    (5, 1, 1,  25.00,  2.00,   27.00, 'FAILED',    CURRENT_TIMESTAMP - INTERVAL '5 days'),
    (6, 1, 2,  40.00,  2.00,   42.00, 'CANCELLED', CURRENT_TIMESTAMP - INTERVAL '2 days'),
    (7, 2, 3, 1000.00, 30.00, 1030.00, 'PAID',      CURRENT_TIMESTAMP - INTERVAL '4 days'),
    (8, 2, 4,  66.67,  2.00,   68.67, 'PENDING',   CURRENT_TIMESTAMP - INTERVAL '5 hours'),
    (9, 2, 3,  10.00,  2.00,   12.00, 'PAID',      CURRENT_TIMESTAMP - INTERVAL '10 days'),
    (10, 2, 4, 500.00, 15.00,  515.00, 'PENDING',   CURRENT_TIMESTAMP - INTERVAL '30 minutes');

SELECT setval(pg_get_serial_sequence('customers', 'id'), (SELECT MAX(id) FROM customers), true);
SELECT setval(pg_get_serial_sequence('recipients', 'id'), (SELECT MAX(id) FROM recipients), true);
SELECT setval(pg_get_serial_sequence('transfers', 'id'), (SELECT MAX(id) FROM transfers), true);