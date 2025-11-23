#!/usr/bin/env python3
"""
Load CSV data into SQLite database
"""
import sqlite3
import csv
import os
from werkzeug.security import generate_password_hash

db_path = 'amazon.db'
data_dir = 'db/data'

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("Loading data into SQLite database...")

# Load Users
print("\n1. Loading Users...")
with open(f'{data_dir}/Users.csv', 'r', encoding='utf-8') as f:
    first_line = f.readline().strip()
    f.seek(0)
    
    # If first line looks like data (starts with number), no header
    if first_line and (first_line[0].isdigit() or first_line.startswith('0,')):
        # No header, parse manually: id,email,password,firstname,lastname
        reader = csv.reader(f)
        for row in reader:
            if len(row) >= 5:
                user_id = row[0]
                email = row[1]
                password = row[2]
                firstname = row[3]
                lastname = row[4]
                # Hash password if it's not already hashed
                if not password.startswith('pbkdf2:'):
                    password = generate_password_hash(password)
                cursor.execute("""
                    INSERT INTO users (id, email, password, firstname, lastname)
                    VALUES (?, ?, ?, ?, ?)
                """, (user_id, email, password, firstname, lastname))
    else:
        # Has header
        reader = csv.DictReader(f)
        for row in reader:
            password = row['password']
            if not password.startswith('pbkdf2:'):
                password = generate_password_hash(password)
            if 'id' in row:
                cursor.execute("""
                    INSERT INTO users (id, email, password, firstname, lastname)
                    VALUES (?, ?, ?, ?, ?)
                """, (row['id'], row['email'], password, row['firstname'], row['lastname']))
            else:
                cursor.execute("""
                    INSERT INTO users (email, password, firstname, lastname)
                    VALUES (?, ?, ?, ?)
                """, (row['email'], password, row['firstname'], row['lastname']))
print(f"   ✓ Loaded users")

# Load Products
print("\n2. Loading Products...")
with open(f'{data_dir}/Products.csv', 'r', encoding='utf-8') as f:
    # Check if CSV has headers
    first_line = f.readline().strip()
    f.seek(0)
    
    # If first line looks like data (starts with number), no header
    if first_line and first_line[0].isdigit():
        # No header, parse manually: id,name,price,available
        reader = csv.reader(f)
        for row in reader:
            if len(row) >= 3:
                product_id = row[0]
                name = row[1]
                price = row[2]
                available = 1 if (len(row) < 4 or row[3].upper() == 'TRUE') else 0
                cursor.execute("""
                    INSERT INTO Products (id, name, price, available)
                    VALUES (?, ?, ?, ?)
                """, (product_id, name, price, available))
    else:
        # Has header
        reader = csv.DictReader(f)
        for row in reader:
            available = 1 if row.get('available', 'TRUE').upper() == 'TRUE' else 0
            if 'id' in row:
                cursor.execute("""
                    INSERT INTO Products (id, name, price, available)
                    VALUES (?, ?, ?, ?)
                """, (row['id'], row['name'], row['price'], available))
            else:
                cursor.execute("""
                    INSERT INTO Products (name, price, available)
                    VALUES (?, ?, ?)
                """, (row['name'], row['price'], available))
print(f"   ✓ Loaded products")

# Load Inventory
print("\n3. Loading Inventory...")
with open(f'{data_dir}/Inventory.csv', 'r', encoding='utf-8') as f:
    first_line = f.readline().strip()
    f.seek(0)
    
    # If first line looks like data (starts with number), no header
    if first_line and first_line[0].isdigit():
        # No header, parse manually: id,seller_id,product_id,quantity,price,created_at,updated_at
        reader = csv.reader(f)
        for row in reader:
            if len(row) >= 5:
                inv_id = row[0] if len(row) > 0 else None
                seller_id = row[1]
                product_id = row[2]
                quantity = row[3]
                price = row[4]
                cursor.execute("""
                    INSERT INTO Inventory (id, seller_id, product_id, quantity, price)
                    VALUES (?, ?, ?, ?, ?)
                """, (inv_id, seller_id, product_id, quantity, price))
    else:
        # Has header
        reader = csv.DictReader(f)
        for row in reader:
            if 'id' in row:
                cursor.execute("""
                    INSERT INTO Inventory (id, seller_id, product_id, quantity, price)
                    VALUES (?, ?, ?, ?, ?)
                """, (row['id'], row['seller_id'], row['product_id'], row['quantity'], row['price']))
            else:
                cursor.execute("""
                    INSERT INTO Inventory (seller_id, product_id, quantity, price)
                    VALUES (?, ?, ?, ?)
                """, (row['seller_id'], row['product_id'], row['quantity'], row['price']))
print(f"   ✓ Loaded inventory")

# Load Purchases
print("\n4. Loading Purchases...")
if os.path.exists(f'{data_dir}/Purchases.csv'):
    with open(f'{data_dir}/Purchases.csv', 'r', encoding='utf-8') as f:
        first_line = f.readline().strip()
        f.seek(0)
        
        if first_line and first_line[0].isdigit():
            # No header: id,uid,pid,time_purchased
            reader = csv.reader(f)
            for row in reader:
                if len(row) >= 3:
                    purchase_id = row[0] if len(row) > 0 else None
                    uid = row[1]
                    pid = row[2]
                    time_purchased = row[3] if len(row) > 3 else None
                    cursor.execute("""
                        INSERT INTO Purchases (id, uid, pid, time_purchased)
                        VALUES (?, ?, ?, ?)
                    """, (purchase_id, uid, pid, time_purchased))
        else:
            reader = csv.DictReader(f)
            for row in reader:
                if 'id' in row:
                    cursor.execute("""
                        INSERT INTO Purchases (id, uid, pid, time_purchased)
                        VALUES (?, ?, ?, ?)
                    """, (row['id'], row['uid'], row['pid'], row.get('time_purchased', None)))
                else:
                    cursor.execute("""
                        INSERT INTO Purchases (uid, pid, time_purchased)
                        VALUES (?, ?, ?)
                    """, (row['uid'], row['pid'], row.get('time_purchased', None)))
    print(f"   ✓ Loaded purchases")

# Load Feedback
print("\n5. Loading Feedback...")
if os.path.exists(f'{data_dir}/Feedback.csv'):
    with open(f'{data_dir}/Feedback.csv', 'r', encoding='utf-8') as f:
        first_line = f.readline().strip()
        f.seek(0)
        
        if first_line and (first_line[0].isdigit() or 'fid' not in first_line.lower()):
            # No header or different format: uid,target_type,target_id,rating,comment,time_posted
            reader = csv.reader(f)
            for row in reader:
                if len(row) >= 4:
                    uid = row[0]
                    target_type = row[1]
                    target_id = row[2]
                    rating = row[3]
                    comment = row[4] if len(row) > 4 and row[4] else None
                    time_posted = row[5] if len(row) > 5 and row[5] else "datetime('now')"
                    time_updated = row[6] if len(row) > 6 else time_posted
                    # Use datetime('now') if time_posted is empty
                    if not time_posted or time_posted == '':
                        cursor.execute("""
                            INSERT INTO feedback (uid, target_type, target_id, rating, comment, time_posted, time_updated)
                            VALUES (?, ?, ?, ?, ?, datetime('now'), datetime('now'))
                        """, (uid, target_type, target_id, rating, comment))
                    else:
                        cursor.execute("""
                            INSERT INTO feedback (uid, target_type, target_id, rating, comment, time_posted, time_updated)
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                        """, (uid, target_type, target_id, rating, comment, time_posted, time_updated))
        else:
            reader = csv.DictReader(f)
            for row in reader:
                if 'fid' in row:
                    cursor.execute("""
                        INSERT INTO feedback (fid, uid, target_type, target_id, rating, comment, time_posted, time_updated)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        row['fid'],
                        row['uid'],
                        row['target_type'],
                        row['target_id'],
                        row['rating'],
                        row.get('comment', None),
                        row.get('time_posted', None),
                        row.get('time_updated', None)
                    ))
                else:
                    cursor.execute("""
                        INSERT INTO feedback (uid, target_type, target_id, rating, comment, time_posted, time_updated)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        row['uid'],
                        row['target_type'],
                        row['target_id'],
                        row['rating'],
                        row.get('comment', None),
                        row.get('time_posted', None),
                        row.get('time_updated', None)
                    ))
    print(f"   ✓ Loaded feedback")

# Load Carts (if cart_load.csv exists)
print("\n6. Loading Carts...")
if os.path.exists(f'{data_dir}/cart_load.csv'):
    # First load into Carts_Load
    with open(f'{data_dir}/cart_load.csv', 'r', encoding='utf-8') as f:
        first_line = f.readline().strip()
        f.seek(0)
        
        if first_line and (first_line[0].isdigit() or 'buyer_id' not in first_line.lower()):
            # No header: buyer_id,product_name,inventory_id,qty,is_saved_for_later,created_at,updated_at
            reader = csv.reader(f)
            for row in reader:
                if len(row) >= 4:
                    buyer_id = row[0]
                    product_name = row[1]
                    inventory_id = row[2]
                    qty = row[3]
                    is_saved = 1 if (len(row) > 4 and row[4].upper() == 'TRUE') else 0
                    created_at = row[5] if len(row) > 5 else None
                    updated_at = row[6] if len(row) > 6 else created_at
                    cursor.execute("""
                        INSERT INTO Carts_Load (buyer_id, product_name, inventory_id, qty, is_saved_for_later, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (buyer_id, product_name, inventory_id, qty, is_saved, created_at, updated_at))
        else:
            reader = csv.DictReader(f)
            for row in reader:
                is_saved = 1 if row.get('is_saved_for_later', 'FALSE').upper() == 'TRUE' else 0
                cursor.execute("""
                    INSERT INTO Carts_Load (buyer_id, product_name, inventory_id, qty, is_saved_for_later, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    row['buyer_id'],
                    row['product_name'],
                    row['inventory_id'],
                    row['qty'],
                    is_saved,
                    row.get('created_at', None),
                    row.get('updated_at', None)
                ))
    
    # Then migrate from Carts_Load to Carts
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
        JOIN Inventory i ON i.product_id = p.id AND i.seller_id = 0
        ON CONFLICT (buyer_id, inventory_id) DO UPDATE
        SET qty = EXCLUDED.qty,
            is_saved_for_later = EXCLUDED.is_saved_for_later,
            updated_at = EXCLUDED.updated_at
    """)
    print(f"   ✓ Loaded carts")

conn.commit()
conn.close()

print("\n" + "="*50)
print("✓ 所有数据加载完成！")
print("="*50)

