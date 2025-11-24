-- ===================== 1. Load Users =====================
\COPY Users(id, email, password, firstname, lastname, role)FROM 'Users.csv' WITH (FORMAT csv, DELIMITER ',', NULL '');

-- 所有没有 role 的行默认设置为 buyer
UPDATE Users SET role = 'buyer' WHERE role IS NULL OR role = '';

-- 如果你想把 id=0 设为卖家，可选：UPDATE Users SET role = 'seller' WHERE id = 0;

-- 重置序列
SELECT pg_catalog.setval('public.users_id_seq',COALESCE((SELECT MAX(id) FROM Users) + 1, 1),false);


-- ===================== 2. Load Categories =====================
\COPY Categories(id, name) FROM 'Categories.csv' WITH (FORMAT csv, DELIMITER ',', NULL '');
SELECT pg_catalog.setval('public.categories_id_seq', COALESCE((SELECT MAX(id) FROM Categories) + 1, 1), false);

-- ===================== 3. Load Products (WITH image_url) =====================
\COPY Products(id, name, price, available, description, image_url, category_id) FROM 'Products.csv' WITH (FORMAT csv, DELIMITER ',', NULL '');
SELECT pg_catalog.setval('public.products_id_seq', COALESCE((SELECT MAX(id) FROM Products) + 1, 1), false);

-- ===================== 4. Load Purchases =====================
\COPY Purchases(id, uid, pid, time_purchased) FROM 'Purchases.csv' WITH (FORMAT csv, DELIMITER ',', NULL '');
SELECT pg_catalog.setval('public.purchases_id_seq', COALESCE((SELECT MAX(id) FROM Purchases) + 1, 1), false);

-- ===================== 5. Load Feedback =====================
\COPY Feedback(uid, target_type, target_id, rating, comment, time_posted) FROM 'Feedback.csv' WITH (FORMAT csv, DELIMITER ',', NULL '');

-- ===================== 6. Load Inventory =====================
\COPY Inventory(id, seller_id, product_id, quantity, price, created_at, updated_at) FROM 'Inventory.csv' WITH (FORMAT csv, DELIMITER ',', NULL '');
SELECT pg_catalog.setval('public.inventory_id_seq', COALESCE((SELECT MAX(id) FROM Inventory) + 1, 1), false);

-- ===================== 7. Load Orders =====================
\COPY Orders(id, buyer_id, total_amount, order_status, created_at, updated_at) FROM 'Orders.csv' WITH (FORMAT csv, DELIMITER ',', NULL '');
SELECT pg_catalog.setval('public.orders_id_seq', COALESCE((SELECT MAX(id) FROM Orders) + 1, 1), false);

-- ===================== 8. Load OrderItems =====================
\COPY OrderItems(id, order_id, product_id, seller_id, quantity, unit_price, fulfillment_status, fulfilled_at, created_at) FROM 'OrderItems.csv' WITH (FORMAT csv, DELIMITER ',', NULL '');
SELECT pg_catalog.setval('public.orderitems_id_seq', COALESCE((SELECT MAX(id) FROM OrderItems) + 1, 1), false);

-- ===================== 9. Temp Carts Loader =====================
\COPY Carts_Load(buyer_id, product_name, inventory_id, qty, is_saved_for_later, created_at, updated_at) FROM 'cart_load.csv' WITH (FORMAT csv, DELIMITER ',', NULL '');

INSERT INTO Carts (buyer_id, product_id, inventory_id, qty, is_saved_for_later, created_at, updated_at)
SELECT cl.buyer_id, p.id, i.id, cl.qty, cl.is_saved_for_later, cl.created_at, cl.updated_at
FROM Carts_Load cl
JOIN Products p ON p.name = cl.product_name
JOIN Inventory i ON i.product_id = p.id AND i.seller_id = 0
ON CONFLICT (buyer_id, inventory_id)
DO UPDATE SET
    qty = EXCLUDED.qty,
    is_saved_for_later = EXCLUDED.is_saved_for_later,
    updated_at = EXCLUDED.updated_at;
