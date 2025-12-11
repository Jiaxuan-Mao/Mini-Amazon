from werkzeug.security import generate_password_hash
import csv
from faker import Faker
import random

num_users = 100
num_products = 1000
num_purchases = 2500

Faker.seed(0)
fake = Faker()

# ==========================================================
# 0. CSV Writer — 保留你修改过的版本（避免 ""）
# ==========================================================
def get_csv_writer(f):
    return csv.writer(
        f,
        delimiter=",",
        quotechar='"',
        quoting=csv.QUOTE_MINIMAL,
        lineterminator="\n"
    )


##############################################
# 1. Generate Users (buyer + seller) — 保留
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

            role = "seller" if uid < seller_count else "buyer"

            address = fake.address().replace("\n", ", ")
            balance = 0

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

        print(f"{num_users} generated. Sellers: {seller_count}")

    return list(range(seller_count))


##############################################
# 2. Categories — 恢复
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
# 3. Generate Products — 恢复你贴的逻辑
##############################################
def gen_products(num_products):
    available_pids = []
    used_names = set()

    with open("Products.csv", "w") as f:
        writer = get_csv_writer(f)
        print("Generating Products...", end=" ", flush=True)

        for pid in range(1, num_products + 1):

            if pid % 200 == 0:
                print(pid, end=" ", flush=True)

            category_id = random.choice(list(CATEGORIES.keys()))

            # 旧逻辑：按类别生成不同 name
            for _ in range(10):
                if category_id == 1:
                    name = fake.word().capitalize() + " " + fake.word().capitalize()
                elif category_id == 2:
                    name = fake.word().capitalize() + " Beverage"
                elif category_id == 3:
                    name = fake.word().capitalize() + " SkinCare"
                elif category_id == 4:
                    name = fake.word().capitalize() + " Device"
                elif category_id == 5:
                    name = fake.word().capitalize() + " Kitchenware"
                elif category_id == 6:
                    name = fake.word().capitalize() + " Fashion"
                elif category_id == 7:
                    name = fake.word().capitalize() + " Gear"
                elif category_id == 8:
                    name = fake.sentence(nb_words=3)[:-1]
                elif category_id == 9:
                    name = fake.word().capitalize() + " Toy"
                elif category_id == 10:
                    name = fake.word().capitalize() + " Supplement"
                elif category_id == 11:
                    name = fake.word().capitalize() + " Office Tool"
                else:
                    name = fake.word().capitalize() + " Premium Item"

                if name not in used_names:
                    used_names.add(name)
                    break

            # 旧逻辑：按类别生成不同 price & description
            if category_id == 1:
                description = f"Fresh and delicious {fake.word()} made from natural ingredients."
                price = round(random.uniform(1.00, 30.00), 2)
            elif category_id == 2:
                description = "Refreshing beverage with unique flavor."
                price = round(random.uniform(1.50, 55.00), 2)
            elif category_id == 3:
                description = "Premium personal care product for daily use."
                price = round(random.uniform(5.00, 200.00), 2)
            elif category_id == 4:
                description = "High-performance electronic device with advanced features."
                price = round(random.uniform(50.00, 2000.00), 2)
            elif category_id == 5:
                description = "Useful home and kitchen accessory."
                price = round(random.uniform(5.00, 150.00), 2)
            elif category_id == 6:
                description = "Trendy clothing item for daily wear."
                price = round(random.uniform(10.00, 300.00), 2)
            elif category_id == 7:
                description = "Durable outdoor sports equipment."
                price = round(random.uniform(15.00, 500.00), 2)
            elif category_id == 8:
                description = "A captivating and thought-provoking book."
                price = round(random.uniform(5.00, 60.00), 2)
            elif category_id == 9:
                description = "Fun and engaging toy for all ages."
                price = round(random.uniform(5.00, 120.00), 2)
            elif category_id == 10:
                description = "Health supplement designed to support wellness."
                price = round(random.uniform(10.00, 150.00), 2)
            elif category_id == 11:
                description = "High-quality office supply for productivity."
                price = round(random.uniform(3.00, 80.00), 2)
            else:
                description = "Exclusive luxury collectible crafted with care."
                price = round(random.uniform(500.00, 50000.00), 2)

            available = random.choice(["true", "false"])
            if available == "true":
                available_pids.append(pid)

            image_url = "/static/images/default.jpg"

            writer.writerow([
                pid,
                name,
                f"{price:.2f}",
                available,
                description,
                image_url,
                category_id
            ])

        return available_pids


##############################################
# 4. Generate Inventory — 恢复
##############################################
def gen_inventory(seller_count, num_products):

    inventory_map = {}
    inventory_id = 0

    product_prices = {}
    with open("Products.csv", "r") as f:
        for row in csv.reader(f):
            product_prices[int(row[0])] = float(row[2])

    with open("Inventory.csv", "w") as f:
        writer = get_csv_writer(f)
        print("Inventory...", end=" ", flush=True)

        for seller_id in range(seller_count):
            products_for_seller = random.sample(range(1, num_products + 1), 15)

            for pid in products_for_seller:
                price = product_prices.get(pid, 9.99)
                quantity = random.randint(10, 50)
                ts = fake.date_time().isoformat(sep=" ")

                writer.writerow([
                    inventory_id,
                    seller_id,
                    pid,
                    quantity,
                    f"{price:.2f}",
                    ts,
                    ts
                ])

                inventory_map.setdefault(pid, []).append((seller_id, price))
                inventory_id += 1

    print(f"{inventory_id} inventory rows generated.")
    return inventory_map


##############################################
# 5. Generate Purchases — 恢复
##############################################
def gen_purchases(num_purchases, seller_count):

    inventory_products = set()
    with open("Inventory.csv", "r") as f:
        for row in csv.reader(f):
            inventory_products.add(int(row[2]))

    inventory_products = list(inventory_products)
    buyers = list(range(seller_count, num_users))

    with open("Purchases.csv", "w") as f:
        writer = get_csv_writer(f)
        print("Purchases...", end=" ", flush=True)

        for purchase_id in range(num_purchases):
            if purchase_id % 100 == 0:
                print(purchase_id, end=" ", flush=True)

            writer.writerow([
                purchase_id,
                random.choice(buyers),
                random.choice(inventory_products),
                fake.date_time().isoformat(sep=" ")
            ])

    print(f"\n{num_purchases} purchases generated.")


##############################################
# 6. Generate Orders & OrderItems — 保留你修改过的逻辑
##############################################
def gen_orders_and_items(seller_count):

    print("Loading Inventory for order generation...", flush=True)

    inventory = []
    with open("Inventory.csv", "r") as f:
        for row in csv.reader(f):
            inventory.append((int(row[1]), int(row[2]), float(row[4])))

    if not inventory:
        print("ERROR: No inventory found!")
        return

    buyers = list(range(seller_count, num_users))
    order_id = 0
    item_id = 0

    with open("Orders.csv", "w") as f_orders, open("OrderItems.csv", "w") as f_items:

        writer_orders = get_csv_writer(f_orders)
        writer_items = get_csv_writer(f_items)

        print("Generating Orders...", flush=True)

        for buyer in buyers:
            num_orders = random.randint(1, 5)

            for _ in range(num_orders):
                created_at = fake.date_time()
                updated_at = created_at
                order_status = random.choice(["pending", "processing", "completed", "cancelled"])

                if order_status == "completed":
                    updated_at = created_at + fake.time_delta()

                num_items = random.randint(1, 4)
                used_pairs = set()
                total_amount = 0.0

                for _ in range(num_items):
                    seller_id, product_id, unit_price = random.choice(inventory)

                    while (seller_id, product_id) in used_pairs:
                        seller_id, product_id, unit_price = random.choice(inventory)

                    used_pairs.add((seller_id, product_id))

                    qty = random.randint(1, 5)
                    subtotal = qty * unit_price
                    total_amount += subtotal

                    if order_status == "completed":
                        fulfillment_status = "fulfilled"
                        fulfilled_at = updated_at.isoformat(sep=" ")
                    else:
                        fulfillment_status = "pending"
                        fulfilled_at = None    # ← 保留你修复过的关键逻辑

                    writer_items.writerow([
                        item_id,
                        order_id,
                        product_id,
                        seller_id,
                        qty,
                        f"{unit_price:.2f}",
                        fulfillment_status,
                        fulfilled_at,
                        created_at.isoformat(sep=" ")
                    ])

                    item_id += 1

                writer_orders.writerow([
                    order_id,
                    buyer,
                    f"{total_amount:.2f}",
                    order_status,
                    created_at.isoformat(sep=" "),
                    updated_at.isoformat(sep=" ")
                ])

                order_id += 1

    print(f"Generated {order_id} orders and {item_id} items.")


##############################################
# 7. MAIN
##############################################
seller_ids = gen_users(num_users)
seller_count = len(seller_ids)

available_pids = gen_products(num_products)

inventory_map = gen_inventory(seller_count, num_products)

gen_purchases(num_purchases, seller_count)

gen_orders_and_items(seller_count)
