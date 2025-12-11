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
# CORRECT CSV WRITER — prevents "" from being generated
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
# 1. Generate Users
##############################################
def gen_users(num_users, seller_ratio=0.10):

    seller_count = int(num_users * seller_ratio)

    with open("Users.csv", "w") as f:
        writer = get_csv_writer(f)

        print("Users...", end=" ", flush=True)

        for uid in range(num_users):

            if uid % 10 == 0:
                print(uid, end=" ", flush=True)

            profile = fake.profile()
            email = profile["mail"]
            password = generate_password_hash(f"pass{uid}")
            firstname = profile["name"].split()[0]
            lastname = profile["name"].split()[-1]
            role = "seller" if uid < seller_count else "buyer"
            address = fake.address().replace("\n", ", ")
            balance = 0

            writer.writerow([
                uid, email, password,
                firstname, lastname,
                role, address, balance
            ])

        print(f"\nGenerated {num_users} users.")

    return list(range(seller_count))



##############################################
# 2. Categories
##############################################
CATEGORIES = {
    1: "Food",
    2: "Drinks",
    3: "Beauty",
    4: "Electronics",
    5: "Home",
    6: "Clothing",
    7: "Sports",
    8: "Books",
    9: "Toys",
    10: "Health",
    11: "Office",
    12: "Luxury"
}



##############################################
# 3. Generate Products
##############################################
def gen_products(num_products):

    used_names = set()
    available_pids = []

    with open("Products.csv", "w") as f:
        writer = get_csv_writer(f)

        print("Products...", end=" ", flush=True)

        for pid in range(1, num_products + 1):

            if pid % 200 == 0:
                print(pid, end=" ", flush=True)

            # ensure unique names
            for _ in range(10):
                name = fake.word().capitalize() + " " + fake.word().capitalize()
                if name not in used_names:
                    used_names.add(name)
                    break

            price = round(random.uniform(5, 200), 2)
            description = fake.sentence()
            available = random.choice(["true", "false"])
            image_url = "/static/images/default.jpg"
            category_id = random.choice(list(CATEGORIES.keys()))

            if available == "true":
                available_pids.append(pid)

            writer.writerow([
                pid, name, f"{price:.2f}", available,
                description, image_url, category_id
            ])

    print("\nProducts generated.")
    return available_pids



##############################################
# 4. Generate Inventory
##############################################
def gen_inventory(seller_count, num_products):

    inventory_map = {}
    inventory_id = 0

    # load product prices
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
                qty = random.randint(10, 50)
                ts = fake.date_time().isoformat(sep=" ")

                writer.writerow([
                    inventory_id, seller_id,
                    pid, qty,
                    f"{price:.2f}",
                    ts, ts
                ])

                inventory_map.setdefault(pid, []).append((seller_id, price))
                inventory_id += 1

    print(f"{inventory_id} inventory rows generated.")
    return inventory_map



##############################################
# 5. Generate Purchases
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

        for pid in range(num_purchases):

            if pid % 100 == 0:
                print(pid, end=" ", flush=True)

            writer.writerow([
                pid,
                random.choice(buyers),
                random.choice(inventory_products),
                fake.date_time().isoformat(sep=" ")
            ])

    print(f"\n{num_purchases} purchases generated.")



##############################################
# 6. Generate Orders & OrderItems
#    FIXED VERSION — NO "" ANYWHERE
##############################################
def gen_orders_and_items(seller_count):

    print("Loading inventory for orders...", flush=True)

    inventory = []
    with open("Inventory.csv", "r") as f:
        for row in csv.reader(f):
            inventory.append((int(row[1]), int(row[2]), float(row[4])))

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

                order_status = random.choice([
                    "pending", "processing", "completed", "cancelled"
                ])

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

                    # ==================================================
                    # CORRECT: fulfilled_at = None → becomes empty field
                    # ==================================================
                    if order_status == "completed":
                        fulfillment_status = "fulfilled"
                        fulfilled_at = updated_at.isoformat(sep=" ")
                    else:
                        fulfillment_status = "pending"
                        fulfilled_at = None   # ← Key fix: NOT "" !!!

                    writer_items.writerow([
                        item_id,
                        order_id,
                        product_id,
                        seller_id,
                        qty,
                        f"{unit_price:.2f}",
                        fulfillment_status,
                        fulfilled_at,     # ← None produces empty CSV field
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
