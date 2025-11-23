#!/usr/bin/env python3
"""
Load generated CSV data into SQLite database
This loads the larger generated dataset for comprehensive testing
"""
import sqlite3
import csv
import os
from werkzeug.security import generate_password_hash

db_path = 'amazon.db'
data_dir = 'db/generated'

# Check if generated data exists
if not os.path.exists(data_dir):
    print(f"Error: {data_dir} directory not found!")
    print("Please run: cd db/generated && python3 gen_extended.py")
    exit(1)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("=" * 60)
print("Loading GENERATED data into SQLite database...")
print("=" * 60)

# Clear existing data (optional - comment out if you want to keep existing data)
print("\nClearing existing data...")
tables = ['feedback_votes', 'Carts', 'Carts_Load', 'feedback', 'Purchases', 'Inventory', 'Products', 'users']
for table in tables:
    try:
        cursor.execute(f"DELETE FROM {table}")
        print(f"  ✓ Cleared {table}")
    except:
        pass

# Load Users
print("\n1. Loading Users...")
count = 0
with open(f'{data_dir}/Users.csv', 'r', encoding='utf-8') as f:
    reader = csv.reader(f)
    for row in reader:
        if len(row) >= 5:
            user_id = row[0]
            email = row[1]
            password = row[2]
            firstname = row[3]
            lastname = row[4]
            cursor.execute("""
                INSERT INTO users (id, email, password, firstname, lastname)
                VALUES (?, ?, ?, ?, ?)
            """, (user_id, email, password, firstname, lastname))
            count += 1
            if count % 20 == 0:
                print(f"  ... {count} users loaded", end='\r')
print(f"\n  ✓ Loaded {count} users")

# Load Products
print("\n2. Loading Products...")
count = 0
with open(f'{data_dir}/Products.csv', 'r', encoding='utf-8') as f:
    reader = csv.reader(f)
    for row in reader:
        if len(row) >= 4:
            product_id = row[0].strip('"')
            name = row[1].strip('"')
            price = row[2].strip('"')
            available = 1 if row[3].strip('"').lower() == 'true' else 0
            cursor.execute("""
                INSERT INTO Products (id, name, price, available)
                VALUES (?, ?, ?, ?)
            """, (product_id, name, price, available))
            count += 1
            if count % 200 == 0:
                print(f"  ... {count} products loaded", end='\r')
print(f"\n  ✓ Loaded {count} products")

# Load Inventory
print("\n3. Loading Inventory...")
count = 0
seen_combinations = set()
with open(f'{data_dir}/Inventory.csv', 'r', encoding='utf-8') as f:
    reader = csv.reader(f)
    for row in reader:
        if len(row) >= 5:
            inv_id = row[0]
            seller_id = row[1]
            product_id = row[2]
            quantity = row[3]
            price = row[4]
            created_at = row[5] if len(row) > 5 else None
            updated_at = row[6] if len(row) > 6 else created_at
            
            # Check for unique seller-product combination
            combo = (seller_id, product_id)
            if combo not in seen_combinations:
                try:
                    cursor.execute("""
                        INSERT INTO Inventory (id, seller_id, product_id, quantity, price, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (inv_id, seller_id, product_id, quantity, price, created_at, updated_at))
                    seen_combinations.add(combo)
                    count += 1
                    if count % 500 == 0:
                        print(f"  ... {count} inventory items loaded", end='\r')
                except sqlite3.IntegrityError:
                    # Skip duplicates
                    pass
print(f"\n  ✓ Loaded {count} inventory items")

# Load Purchases
print("\n4. Loading Purchases...")
count = 0
if os.path.exists(f'{data_dir}/Purchases.csv'):
    with open(f'{data_dir}/Purchases.csv', 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        for row in reader:
            if len(row) >= 4:
                purchase_id = row[0].strip('"')
                uid = row[1].strip('"')
                pid = row[2].strip('"')
                time_purchased = row[3].strip('"') if len(row) > 3 else None
                cursor.execute("""
                    INSERT INTO Purchases (id, uid, pid, time_purchased)
                    VALUES (?, ?, ?, ?)
                """, (purchase_id, uid, pid, time_purchased))
                count += 1
                if count % 200 == 0:
                    print(f"  ... {count} purchases loaded", end='\r')
    print(f"\n  ✓ Loaded {count} purchases")

# Load Feedback
print("\n5. Loading Feedback...")
count = 0
if os.path.exists(f'{data_dir}/Feedback.csv'):
    with open(f'{data_dir}/Feedback.csv', 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        for row in reader:
            if len(row) >= 4:
                uid = row[0]
                target_type = row[1]
                target_id = row[2]
                rating = row[3]
                comment = row[4] if len(row) > 4 and row[4] else None
                time_posted = row[5] if len(row) > 5 and row[5] else None
                if not time_posted:
                    cursor.execute("""
                        INSERT INTO feedback (uid, target_type, target_id, rating, comment, time_posted, time_updated)
                        VALUES (?, ?, ?, ?, ?, datetime('now'), datetime('now'))
                    """, (uid, target_type, target_id, rating, comment))
                else:
                    cursor.execute("""
                        INSERT INTO feedback (uid, target_type, target_id, rating, comment, time_posted, time_updated)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (uid, target_type, target_id, rating, comment, time_posted, time_posted))
                count += 1
                if count % 100 == 0:
                    print(f"  ... {count} feedback entries loaded", end='\r')
    print(f"\n  ✓ Loaded {count} feedback entries")

# Load Carts
print("\n6. Loading Carts...")
count = 0
if os.path.exists(f'{data_dir}/cart_load.csv'):
    # First load into Carts_Load
    with open(f'{data_dir}/cart_load.csv', 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        for row in reader:
            if len(row) >= 4:
                buyer_id = row[0]
                product_name_placeholder = row[1]  # e.g., "product_123"
                inventory_id = row[2]
                qty = row[3]
                is_saved = 1 if (len(row) > 4 and row[4].lower() == 'true') else 0
                created_at = row[5] if len(row) > 5 else None
                updated_at = row[6] if len(row) > 6 else created_at
                
                # Extract product_id from placeholder or get from inventory
                if product_name_placeholder.startswith('product_'):
                    product_id = product_name_placeholder.replace('product_', '')
                    # Get actual product name
                    cursor.execute("SELECT name FROM Products WHERE id = ?", (product_id,))
                    product_row = cursor.fetchone()
                    if product_row:
                        product_name = product_row[0]
                    else:
                        product_name = f"Product {product_id}"
                else:
                    product_name = product_name_placeholder
                
                cursor.execute("""
                    INSERT INTO Carts_Load (buyer_id, product_name, inventory_id, qty, is_saved_for_later, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (buyer_id, product_name, inventory_id, qty, is_saved, created_at, updated_at))
                count += 1
                if count % 50 == 0:
                    print(f"  ... {count} cart items loaded", end='\r')
    
    # Then migrate from Carts_Load to Carts
    print("\n  Migrating carts to Carts table...")
    cursor.execute("""
        INSERT INTO Carts (buyer_id, product_id, inventory_id, qty, is_saved_for_later, created_at, updated_at)
        SELECT
            cl.buyer_id,
            p.id AS product_id,
            i.id AS inventory_id,
            cl.qty,
            cl.is_saved_for_later,
            cl.created_at,
            cl.updated_at
        FROM Carts_Load cl
        JOIN Products p ON p.name = cl.product_name
        JOIN Inventory i ON i.product_id = p.id AND i.id = cl.inventory_id
        ON CONFLICT (buyer_id, inventory_id) DO UPDATE
        SET qty = EXCLUDED.qty,
            is_saved_for_later = EXCLUDED.is_saved_for_later,
            updated_at = EXCLUDED.updated_at
    """)
    print(f"  ✓ Loaded {count} cart items")

conn.commit()
conn.close()

print("\n" + "=" * 60)
print("✓ All generated data loaded successfully!")
print("=" * 60)

# Show summary
conn = sqlite3.connect(db_path)
cursor = conn.cursor()
print("\nDatabase Summary:")
for table in ['users', 'Products', 'Inventory', 'Purchases', 'feedback', 'Carts']:
    cursor.execute(f"SELECT COUNT(*) FROM {table}")
    count = cursor.fetchone()[0]
    print(f"  - {table}: {count} rows")
conn.close()

