from werkzeug.security import generate_password_hash
import csv
from faker import Faker
import random

num_users = 100
num_products = 1000
num_purchases = 2500

Faker.seed(0)
fake = Faker()

def get_csv_writer(f):
    return csv.writer(f, dialect='unix')

##############################################
# 1. Generate Users (buyer + seller)
##############################################
def gen_users(num_users, seller_ratio=0.10):
    seller_count = int(num_users * seller_ratio)

    with open("Users.csv", "w") as f:
        writer = get_csv_writer(f)
        print("Users...", end=" ", flush=True)

        for uid in range(num_users):
            if uid % 10 == 0:
                print(f"{uid}", end=" ", flush=True)

            profile = fake.profile()
            email = profile["mail"]
            password = generate_password_hash(f"pass{uid}")
            firstname = profile["name"].split()[0]
            lastname = profile["name"].split()[-1]

            # seller 前 seller_count 个
            role = "seller" if uid < seller_count else "buyer"

            if role == "buyer":
                address = fake.address().replace("\n", ", ")
            else:
                address = f"Seller Warehouse #{uid}"

            balance = round(fake.random_number(digits=4) / 100, 2) if role == "buyer" else 0.00

            writer.writerow([
                uid,
                email,
                password,
                firstname,
                lastname,
                role,
                address,
                balance
            ])

        print(f"{num_users} generated. Sellers: {seller_count}, Buyers: {num_users - seller_count}")

    return list(range(seller_count))  # seller UID list


##############################################
# 2. Product Categories (fixed 12)
##############################################
CATEGORIES = {
    1: "Food & Grocery",
    2: "Drinks & Beverages",
    3: "Beauty & Personal Care",
    4: "Electronics",
    5: "Home & Kitchen",
    6: "Clothing & Accessories",
    7: "Sports & Outdoors",
    8: "Books",
    9: "Toys & Games",
    10: "Health & Wellness",
    11: "Office Supplies",
    12: "Luxury & Collectibles"
}

##############################################
# 3. Generate Products
##############################################
def gen_products(num_products):
    available_pids = []

    with open("Products.csv", "w") as f:
        writer = get_csv_writer(f)
        print("Generating Products...", end=" ", flush=True)

        for pid in range(1, num_products + 1):
            if pid % 200 == 0:
                print(pid, end=" ", flush=True)

            category_id = random.choice(list(CATEGORIES.keys()))

            # Category-based generation
            if category_id == 1:
                name = fake.word().capitalize() + " " + fake.word().capitalize()
                description = f"Fresh and delicious {fake.word()} made from natural ingredients."
                price = round(random.uniform(1.00, 30.00), 2)

            elif category_id == 2:
                name = fake.word().capitalize() + " Beverage"
                description = "Refreshing beverage with unique flavor."
                price = round(random.uniform(1.50, 55.00), 2)

            elif category_id == 3:
                name = fake.word().capitalize() + " SkinCare"
                description = "Premium personal care product for daily use."
                price = round(random.uniform(5.00, 200.00), 2)

            elif category_id == 4:
                name = fake.word().capitalize() + " Device"
                description = "High-performance electronic device with advanced features."
                price = round(random.uniform(50.00, 2000.00), 2)

            elif category_id == 5:
                name = fake.word().capitalize() + " Kitchenware"
                description = "Useful home and kitchen accessory."
                price = round(random.uniform(5.00, 150.00), 2)

            elif category_id == 6:
                name = fake.word().capitalize() + " Fashion"
                description = "Trendy clothing item for daily wear."
                price = round(random.uniform(10.00, 300.00), 2)

            elif category_id == 7:
                name = fake.word().capitalize() + " Gear"
                description = "Durable outdoor sports equipment."
                price = round(random.uniform(15.00, 500.00), 2)

            elif category_id == 8:
                name = fake.sentence(nb_words=3)[:-1]
                description = "A captivating and thought-provoking book."
                price = round(random.uniform(5.00, 60.00), 2)

            elif category_id == 9:
                name = fake.word().capitalize() + " Toy"
                description = "Fun and engaging toy for all ages."
                price = round(random.uniform(5.00, 120.00), 2)

            elif category_id == 10:
                name = fake.word().capitalize() + " Supplement"
                description = "Health supplement designed to support wellness."
                price = round(random.uniform(10.00, 150.00), 2)

            elif category_id == 11:
                name = fake.word().capitalize() + " Office Tool"
                description = "High-quality office supply for productivity."
                price = round(random.uniform(3.00, 80.00), 2)

            else:
                name = fake.word().capitalize() + " Premium Item"
                description = "Exclusive luxury collectible crafted with care."
                price = round(random.uniform(500.00, 50000.00), 2)

            available = random.choice(["true", "false"])
            image_url = f"/static/images/product_{pid}.jpg"

            if available == "true":
                available_pids.append(pid)

            writer.writerow([
                pid,
                name,
                f"{price:.2f}",
                available,
                description,
                image_url,
                category_id
            ])

        print(f"\nDone! {num_products} products generated.")
        return available_pids


def gen_inventory(products_count, seller_ids):
    """
    Generate Inventory.csv according to schema:

    Inventory(id, seller_id, product_id, quantity, price, created_at, updated_at)

    Rules:
    - Each seller lists exactly 15 distinct products
    - quantity in [10, 50]
    - price = Product.price
    - created_at / updated_at left blank (database default fills in)
    """

    print("Generating Inventory...", end=" ", flush=True)

    # Load product prices from Products.csv
    product_prices = {}
    with open("Products.csv", "r") as f:
        reader = csv.reader(f)
        for row in reader:
            pid = int(row[0])
            price = float(row[2])
            product_prices[pid] = price

    inventory_rows = []
    inventory_id = 0

    all_product_ids = list(range(1, products_count + 1))

    with open("Inventory.csv", "w") as f:
        writer = get_csv_writer(f)

        for seller_id in seller_ids:

            # Randomly pick 15 distinct products for this seller
            listed_products = random.sample(all_product_ids, 15)

            for pid in listed_products:
                quantity = random.randint(10, 50)
                price = product_prices[pid]

                # created_at and updated_at left blank to use PostgreSQL defaults
                writer.writerow([
                    inventory_id,
                    seller_id,
                    pid,
                    quantity,
                    f"{price:.2f}",
                    "",
                    ""
                ])

                inventory_id += 1

        print(f"{inventory_id} inventory rows generated.")


##############################################
# 4. Generate Purchases (buyer only)
##############################################
def gen_purchases(num_purchases, seller_count):
    """
    Purchases.csv format:
    id, uid, pid, time_purchased

    - Only buyers can purchase
    - Only purchase products that appear in Inventory.csv
    - Quantity does NOT exist in schema (1 purchase = 1 unit)
    - Repeated purchase of same pid is allowed
    """

    print("Loading inventory products for purchase generation...", flush=True)

    # ============= Load product_ids that truly exist in Inventory =============
    inventory_products = set()

    with open("Inventory.csv", "r") as f:
        reader = csv.reader(f)
        for row in reader:
            # row: id, seller_id, product_id, quantity, price, , 
            pid = int(row[2])
            inventory_products.add(pid)

    inventory_products = list(inventory_products)

    if not inventory_products:
        print("ERROR: No inventory products found! Purchases cannot be generated.")
        return

    # ============= Determine buyer uid range =============
    buyer_uids = list(range(seller_count, num_users))  # sellers forbidden

    print("Purchases...", end=" ", flush=True)

    with open("Purchases.csv", "w") as f:
        writer = get_csv_writer(f)

        for purchase_id in range(num_purchases):
            if purchase_id % 100 == 0:
                print(purchase_id, end=" ", flush=True)

            uid = fake.random_element(elements=buyer_uids)
            pid = fake.random_element(elements=inventory_products)

            time_purchased = fake.date_time().isoformat(sep=' ')

            writer.writerow([
                purchase_id,
                uid,
                pid,
                time_purchased
            ])

    print(f"\n{num_purchases} purchases generated successfully.")



def gen_orders_and_items(seller_count):
    """
    Generate Orders.csv and OrderItems.csv

    Rules:
    - Only buyers place orders
    - Each buyer places 1–5 orders
    - Each order contains 1–4 items
    - Items must match real Inventory rows (seller_id + product_id)
    - quantity = 1–5
    - unit_price = inventory price
    - total_amount = sum(items)
    - order_status ∈ ['pending','processing','completed','cancelled']
    - fulfillment_status rules:
        completed → fulfilled + timestamp
        pending/processing/cancelled → pending + NULL fulfilled_at
    """

    print("Loading Inventory for order generation...", flush=True)

    # Load inventory pool (seller_id, product_id, price)
    inventory = []
    with open("Inventory.csv", "r") as f:
        reader = csv.reader(f)
        for row in reader:
            # Inventory row: id, seller_id, product_id, quantity, price, , 
            seller_id = int(row[1])
            product_id = int(row[2])
            price = float(row[4])
            inventory.append((seller_id, product_id, price))

    if not inventory:
        print("ERROR: No inventory found, cannot generate orders!")
        return

    # Buyer range
    buyer_uids = list(range(seller_count, num_users))

    order_id = 0
    orderitem_id = 0

    print("Generating Orders & OrderItems...", flush=True)

    with open("Orders.csv", "w") as f_orders, open("OrderItems.csv", "w") as f_items:

        writer_orders = get_csv_writer(f_orders)
        writer_items = get_csv_writer(f_items)

        for buyer in buyer_uids:

            num_orders = random.randint(1, 5)

            for _ in range(num_orders):

                # ---- Order timestamps ----
                created_at = fake.date_time()
                updated_at = created_at

                # ---- Order status ----
                order_status = random.choice([
                    "pending", "processing", "completed", "cancelled"
                ])

                # ---- For completed: updated_at should be later ----
                if order_status == "completed":
                    updated_at = created_at + fake.time_delta(end_datetime=None)

                # ---- Generate order items ----
                num_items = random.randint(1, 4)
                used_pairs = set()  # to avoid duplicate (product, seller)

                items_for_this_order = []
                total_amount = 0.0

                for _ in range(num_items):
                    # Pick a valid unique inventory row
                    seller_id, product_id, unit_price = random.choice(inventory)

                    # avoid duplicates in same order
                    while (seller_id, product_id) in used_pairs:
                        seller_id, product_id, unit_price = random.choice(inventory)

                    used_pairs.add((seller_id, product_id))

                    quantity = random.randint(1, 5)
                    subtotal = quantity * unit_price
                    total_amount += subtotal

                    # ---- fulfillment logic ----
                    if order_status == "completed":
                        fulfillment_status = "fulfilled"
                        fulfilled_at = updated_at
                    else:
                        fulfillment_status = "pending"
                        fulfilled_at = ""

                    # Item created_at = order.created_at
                    writer_items.writerow([
                        orderitem_id,
                        order_id,
                        product_id,
                        seller_id,
                        quantity,
                        f"{unit_price:.2f}",
                        fulfillment_status,
                        fulfilled_at,
                        created_at
                    ])

                    orderitem_id += 1

                # ---- write order ----
                writer_orders.writerow([
                    order_id,
                    buyer,
                    f"{total_amount:.2f}",
                    order_status,
                    created_at,
                    updated_at
                ])

                order_id += 1

    print(f"Generated {order_id} orders and {orderitem_id} order items.")


##############################################
# 5. MAIN (Only modify this section!)
##############################################
seller_ids = gen_users(num_users)
seller_count = len(seller_ids)

available_pids = gen_products(num_products)

gen_inventory(num_products, seller_ids)

gen_purchases(num_purchases, seller_count)

gen_orders_and_items(seller_count)
