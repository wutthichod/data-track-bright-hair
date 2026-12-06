-- What would DuckDB guess for each CSV?
SELECT 'bills' AS f, * FROM (DESCRIBE SELECT * FROM 'data/raw/bills.csv');
SELECT 'bill_items' AS f, * FROM (DESCRIBE SELECT * FROM 'data/raw/bill_items.csv');
SELECT 'promotions' AS f, * FROM (DESCRIBE SELECT * FROM 'data/raw/promotions.csv');
SELECT 'customers' AS f, * FROM (DESCRIBE SELECT * FROM 'data/raw/customers.csv');
SELECT 'monthly_summary' AS f, * FROM (DESCRIBE SELECT * FROM 'data/raw/monthly_summary.csv');
SELECT 'channels' AS f, * FROM (DESCRIBE SELECT * FROM 'data/raw/channels.csv');