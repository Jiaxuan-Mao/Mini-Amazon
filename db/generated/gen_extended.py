from werkzeug.security import generate_password_hash
import csv
from faker import Faker
import random
from datetime import datetime, timedelta

num_users = 100
num_products = 2000
num_purchases = 2500
num_inventory_items = 5000  # Multiple sellers per product
num_feedback = 1500  # Product and seller feedback
num_carts = 300  # Active carts

Faker.seed(0)
fake = Faker()

def get_csv_writer(f):
    return csv.writer(f, dialect='unix')


def gen_users(num_users):
    with open('Users.csv', 'w') as f:
        writer = get_csv_writer(f)
        print('Users...', end=' ', flush=True)
        for uid in range(num_users):
            if uid % 10 == 0:
                print(f'{uid}', end=' ', flush=True)
            profile = fake.profile()
            email = profile['mail']
            plain_password = f'pass{uid}'
            password = generate_password_hash(plain_password)
            name_components = profile['name'].split(' ')
            firstname = name_components[0]
            lastname = name_components[-1]
            writer.writerow([uid, email, password, firstname, lastname])
        print(f'{num_users} generated')
    return


def gen_products(num_products):
    available_pids = []
    with open('Products.csv', 'w') as f:
        writer = get_csv_writer(f)
        print('Products...', end=' ', flush=True)
        for pid in range(num_products):
            if pid % 100 == 0:
                print(f'{pid}', end=' ', flush=True)
            name = fake.sentence(nb_words=4)[:-1]
            price = f'{str(fake.random_int(max=500))}.{fake.random_int(max=99):02}'
            available = fake.random_element(elements=('true', 'false'))
            if available == 'true':
                available_pids.append(pid)
            writer.writerow([pid, name, price, available])
        print(f'{num_products} generated; {len(available_pids)} available')
    return available_pids


def gen_inventory(num_inventory_items, available_pids):
    """Generate inventory items - multiple sellers can sell the same product"""
    inventory_items = []
    with open('Inventory.csv', 'w') as f:
        writer = get_csv_writer(f)
        print('Inventory...', end=' ', flush=True)
        for inv_id in range(num_inventory_items):
            if inv_id % 500 == 0:
                print(f'{inv_id}', end=' ', flush=True)
            seller_id = fake.random_int(min=0, max=num_users-1)
            product_id = fake.random_element(elements=available_pids)
            quantity = fake.random_int(min=0, max=1000)
            # Price can vary by seller (same product, different prices)
            base_price = float(fake.random_int(min=1, max=500)) + fake.random_int(max=99) / 100
            price = f'{base_price:.2f}'
            created_at = fake.date_time_between(start_date='-1y', end_date='now')
            updated_at = fake.date_time_between(start_date=created_at, end_date='now')
            writer.writerow([inv_id, seller_id, product_id, quantity, price, created_at, updated_at])
            inventory_items.append({
                'id': inv_id,
                'seller_id': seller_id,
                'product_id': product_id,
                'quantity': quantity
            })
        print(f'{num_inventory_items} generated')
    return inventory_items


def gen_purchases(num_purchases, available_pids):
    purchases = []
    with open('Purchases.csv', 'w') as f:
        writer = get_csv_writer(f)
        print('Purchases...', end=' ', flush=True)
        for id in range(num_purchases):
            if id % 100 == 0:
                print(f'{id}', end=' ', flush=True)
            uid = fake.random_int(min=0, max=num_users-1)
            pid = fake.random_element(elements=available_pids)
            time_purchased = fake.date_time_between(start_date='-6m', end_date='now')
            writer.writerow([id, uid, pid, time_purchased])
            purchases.append({'uid': uid, 'pid': pid})
        print(f'{num_purchases} generated')
    return purchases


def gen_feedback(num_feedback, purchases, inventory_items):
    """Generate feedback for products and sellers"""
    # Create a map of user-product purchases and user-seller purchases
    user_product_purchases = {}
    user_seller_purchases = {}
    
    # Map purchases to inventory to find sellers
    product_to_sellers = {}
    for inv in inventory_items:
        pid = inv['product_id']
        if pid not in product_to_sellers:
            product_to_sellers[pid] = []
        product_to_sellers[pid].append(inv['seller_id'])
    
    # Track purchases
    for purchase in purchases:
        uid = purchase['uid']
        pid = purchase['pid']
        if uid not in user_product_purchases:
            user_product_purchases[uid] = set()
        user_product_purchases[uid].add(pid)
        
        # Find sellers for this product
        if pid in product_to_sellers:
            for seller_id in product_to_sellers[pid]:
                if uid not in user_seller_purchases:
                    user_seller_purchases[uid] = set()
                user_seller_purchases[uid].add(seller_id)
    
    with open('Feedback.csv', 'w') as f:
        writer = get_csv_writer(f)
        print('Feedback...', end=' ', flush=True)
        fid = 0
        feedback_count = 0
        
        # Generate product feedback
        for uid, products in list(user_product_purchases.items())[:num_feedback//2]:
            if feedback_count >= num_feedback:
                break
            for pid in list(products)[:3]:  # Max 3 feedback per user for products
                if feedback_count >= num_feedback:
                    break
                rating = fake.random_int(min=1, max=5)
                comment = fake.text(max_nb_chars=200) if fake.boolean(chance_of_getting_true=70) else ''
                time_posted = fake.date_time_between(start_date='-3m', end_date='now')
                writer.writerow([uid, 'product', pid, rating, comment, time_posted])
                fid += 1
                feedback_count += 1
                if fid % 100 == 0:
                    print(f'{fid}', end=' ', flush=True)
        
        # Generate seller feedback
        for uid, sellers in list(user_seller_purchases.items())[:num_feedback//2]:
            if feedback_count >= num_feedback:
                break
            for sid in list(sellers)[:2]:  # Max 2 feedback per user for sellers
                if feedback_count >= num_feedback:
                    break
                rating = fake.random_int(min=1, max=5)
                comment = fake.text(max_nb_chars=200) if fake.boolean(chance_of_getting_true=70) else ''
                time_posted = fake.date_time_between(start_date='-3m', end_date='now')
                writer.writerow([uid, 'seller', sid, rating, comment, time_posted])
                fid += 1
                feedback_count += 1
                if fid % 100 == 0:
                    print(f'{fid}', end=' ', flush=True)
        
        print(f'{feedback_count} generated')
    return


def gen_carts(num_carts, inventory_items):
    """Generate cart items"""
    with open('cart_load.csv', 'w') as f:
        writer = get_csv_writer(f)
        print('Carts...', end=' ', flush=True)
        
        # Group inventory by product name (we'll need to map product_id to name)
        # For simplicity, we'll use product_id as product_name placeholder
        # In real load, this will be resolved
        
        cart_items = []
        for cart_id in range(num_carts):
            if cart_id % 50 == 0:
                print(f'{cart_id}', end=' ', flush=True)
            buyer_id = fake.random_int(min=0, max=num_users-1)
            # Pick a random inventory item
            inv = fake.random_element(elements=inventory_items)
            product_id = inv['product_id']
            inventory_id = inv['id']
            qty = fake.random_int(min=1, max=min(10, inv['quantity']))
            is_saved = 'true' if fake.boolean(chance_of_getting_true=20) else 'false'
            created_at = fake.date_time_between(start_date='-1m', end_date='now')
            updated_at = fake.date_time_between(start_date=created_at, end_date='now')
            # Use product_id as placeholder for product_name (will be resolved during load)
            writer.writerow([buyer_id, f'product_{product_id}', inventory_id, qty, is_saved, created_at, updated_at])
        
        print(f'{num_carts} generated')
    return


if __name__ == '__main__':
    print("=" * 60)
    print("Generating extended test database...")
    print("=" * 60)
    
    gen_users(num_users)
    available_pids = gen_products(num_products)
    inventory_items = gen_inventory(num_inventory_items, available_pids)
    purchases = gen_purchases(num_purchases, available_pids)
    gen_feedback(num_feedback, purchases, inventory_items)
    gen_carts(num_carts, inventory_items)
    
    print("=" * 60)
    print("✓ All data generated successfully!")
    print("=" * 60)
    print(f"\nGenerated:")
    print(f"  - {num_users} users")
    print(f"  - {num_products} products")
    print(f"  - {num_inventory_items} inventory items")
    print(f"  - {num_purchases} purchases")
    print(f"  - ~{num_feedback} feedback entries")
    print(f"  - {num_carts} cart items")

