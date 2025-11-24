from werkzeug.security import generate_password_hash
import csv
from faker import Faker

num_users = 100
num_products = 2000
num_purchases = 2500
seller_ratio = 0.10

Faker.seed(0)
fake = Faker()


def get_csv_writer(f):
    return csv.writer(f, dialect='unix')


def gen_users(num_users, seller_ratio):
    """
    Fixed allocation seller/buyer：
    #seller_count  uid = seller
    else = buyer

    sequence：
    id, email, password, firstname, lastname, role, address, balance
    """
    seller_count = int(num_users * seller_ratio)

    with open("Users.csv", "w") as f:
        writer = get_csv_writer(f)
        print("Users...", end=" ", flush=True)

        for uid in range(num_users):
            if uid % 10 == 0:
                print(f"{uid}", end=" ", flush=True)

            # Basic Information
            profile = fake.profile()
            email = profile["mail"]
            password = generate_password_hash(f"pass{uid}")
            firstname = profile["name"].split()[0]
            lastname = profile["name"].split()[-1]

            # Fixed role: Previously seller_count was seller
            role = "seller" if uid < seller_count else "buyer"

            # Address Logic
            if role == "buyer":
                address = fake.address().replace("\n", ", ")
            else:  # seller
                address = f"Seller Warehouse #{uid}"

            # Balance Logic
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

    return list(range(seller_count))  # Return seller UID list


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


def gen_purchases(num_purchases, available_pids):
    with open('Purchases.csv', 'w') as f:
        writer = get_csv_writer(f)
        print('Purchases...', end=' ', flush=True)
        for id in range(num_purchases):
            if id % 100 == 0:
                print(f'{id}', end=' ', flush=True)
            uid = fake.random_int(min=0, max=num_users-1)
            pid = fake.random_element(elements=available_pids)
            time_purchased = fake.date_time()
            writer.writerow([id, uid, pid, time_purchased])
        print(f'{num_purchases} generated')
    return


gen_users(num_users)
available_pids = gen_products(num_products)
gen_purchases(num_purchases, available_pids)
