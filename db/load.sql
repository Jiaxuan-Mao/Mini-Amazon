-- ===================== 1. Load Users =====================
-- Create temp table to handle optional role column
CREATE TEMP TABLE Users_Load (
    id INT,
    email VARCHAR,
    password VARCHAR(255),
    firstname VARCHAR(255),
    lastname VARCHAR(255),
    role VARCHAR(10)
);

\COPY Users_Load(id, email, password, firstname, lastname, role) FROM 'Users.csv' WITH (FORMAT csv, DELIMITER ',', NULL '');

-- Insert into Users table, using default 'buyer' if role is NULL
INSERT INTO Users(id, email, password, firstname, lastname, role)
SELECT id, email, password, firstname, lastname, COALESCE(role, 'buyer')
FROM Users_Load;

DROP TABLE Users_Load;
SELECT pg_catalog.setval('public.users_id_seq', COALESCE((SELECT MAX(id) FROM Users) + 1, 1), false);

-- ===================== 2. Load Categories =====================
\COPY Categories(id, name) FROM 'Categories.csv' WITH (FORMAT csv, DELIMITER ',', NULL '');
SELECT pg_catalog.setval('public.categories_id_seq', COALESCE((SELECT MAX(id) FROM Categories) + 1, 1), false);

-- ===================== 3. Load Products (WITH image_url) =====================
\COPY Products(id, name, price, available, description, image_url, category_id) FROM 'Products.csv' WITH (FORMAT csv, DELIMITER ',', NULL '');
SELECT pg_catalog.setval('public.products_id_seq', COALESCE((SELECT MAX(id) FROM Products) + 1, 1), false);

-- ===================== 4. Load Purchases =====================
\COPY Purchases(id, user_id, product_id, time_purchased) FROM 'Purchases.csv' WITH (FORMAT csv, DELIMITER ',', NULL '');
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
-- Create temp table to load CSV data
CREATE TEMP TABLE OrderItems_Load (
    id INT,
    order_id INT,
    product_id INT,
    seller_id INT,
    quantity INT,
    unit_price DECIMAL(12,2),
    fulfillment_status VARCHAR(50),
    fulfilled_at TIMESTAMP WITHOUT TIME ZONE,
    created_at TIMESTAMP WITHOUT TIME ZONE
);

\COPY OrderItems_Load(id, order_id, product_id, seller_id, quantity, unit_price, fulfillment_status, fulfilled_at, created_at) FROM 'OrderItems.csv' WITH (FORMAT csv, DELIMITER ',', NULL '');

-- Insert into OrderItems with inventory_id and subtotal calculated
INSERT INTO OrderItems (id, order_id, inventory_id, product_id, seller_id, quantity, unit_price, subtotal, fulfillment_status, fulfilled_at, created_at)
SELECT 
    oi.id,
    oi.order_id,
    i.id AS inventory_id,
    oi.product_id,
    oi.seller_id,
    oi.quantity,
    oi.unit_price,
    oi.quantity * oi.unit_price AS subtotal,
    COALESCE(oi.fulfillment_status, 'pending') AS fulfillment_status,
    oi.fulfilled_at,
    oi.created_at
FROM OrderItems_Load oi
JOIN Inventory i ON i.product_id = oi.product_id AND i.seller_id = oi.seller_id;

DROP TABLE OrderItems_Load;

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
