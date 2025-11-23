\COPY Users FROM 'Users.csv' WITH DELIMITER ',' NULL '' CSV
-- since id is auto-generated; we need the next command to adjust the counter
-- for auto-generation so next INSERT will not clash with ids loaded above:
SELECT pg_catalog.setval('public.users_id_seq',
                         (SELECT MAX(id)+1 FROM Users),
                         false);

\COPY Products FROM 'Products.csv' WITH DELIMITER ',' NULL '' CSV
SELECT pg_catalog.setval('public.products_id_seq',
                         (SELECT MAX(id)+1 FROM Products),
                         false);

\COPY Purchases FROM 'Purchases.csv' WITH DELIMITER ',' NULL '' CSV
SELECT pg_catalog.setval('public.purchases_id_seq',
                         (SELECT MAX(id)+1 FROM Purchases),
                         false);
\COPY Feedback (uid, target_type, target_id, rating, comment, time_posted) FROM 'Feedback.csv' WITH DELIMITER ',' NULL '' CSV HEADER;


\COPY Inventory FROM 'Inventory.csv' WITH DELIMITER ',' NULL '' CSV
SELECT pg_catalog.setval('public.inventory_id_seq',
                         (SELECT MAX(id)+1 FROM Inventory),
                         false);

\COPY Orders FROM 'Orders.csv' WITH DELIMITER ',' NULL '' CSV 
SELECT pg_catalog.setval('public.orders_id_seq',
                         (SELECT MAX(id)+1 FROM Orders),
                         false);

\COPY OrderItems FROM 'OrderItems.csv' WITH DELIMITER ',' NULL '' CSV 
SELECT pg_catalog.setval('public.orderitems_id_seq',
                         (SELECT MAX(id)+1 FROM OrderItems),
                         false);

-- =====================
-- 6. Temporary Cart Loader (with product names)
-- =====================
\copy Carts_Load(buyer_id,product_name,inventory_id,qty,is_saved_for_later,created_at,updated_at) FROM 'cart_load.csv' DELIMITER ',' CSV HEADER;

INSERT INTO Carts (buyer_id, product_id, inventory_id, qty, is_saved_for_later, created_at, updated_at)
SELECT
  cl.buyer_id,
  p.id AS product_id,
  i.id AS inventory_id,   -- determined by real inventory id
  cl.qty,
  cl.is_saved_for_later,
  cl.created_at,
  cl.updated_at
FROM Carts_Load cl
JOIN Products  p ON p.name = cl.product_name
JOIN Inventory i ON i.product_id = p.id AND i.seller_id = 0   
ON CONFLICT (buyer_id, inventory_id) DO UPDATE
SET qty = EXCLUDED.qty,
    is_saved_for_later = EXCLUDED.is_saved_for_later,
    updated_at = EXCLUDED.updated_at;
