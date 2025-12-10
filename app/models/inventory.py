from flask import current_app as app


class Inventory:
    """
    Represents a product in a seller's inventory.
    """

    def __init__(self, id, seller_id, product_id, quantity, price,
                 created_at, updated_at, product_name=None, image_url=None):
        self.id = id
        self.seller_id = seller_id
        self.product_id = product_id
        self.quantity = quantity
        self.price = price
        self.created_at = created_at
        self.updated_at = updated_at

        self.product_name = product_name  # from JOIN
        self.image_url = image_url        # NEW — from JOIN Products.image_url

    # ================================
    # BASIC GETTERS
    # ================================
    @staticmethod
    def get(id):
        rows = app.db.execute('''
SELECT i.id, i.seller_id, i.product_id, i.quantity, i.price,
       i.created_at, i.updated_at,
       p.name, p.image_url
FROM Inventory i
JOIN Products p ON i.product_id = p.id
WHERE i.id = :id
''', id=id)

        return Inventory(*rows[0]) if rows else None

    @staticmethod
    def get_all_by_seller(seller_id):
        rows = app.db.execute('''
SELECT i.id, i.seller_id, i.product_id, i.quantity, i.price,
       i.created_at, i.updated_at,
       p.name, p.image_url
FROM Inventory i
JOIN Products p ON i.product_id = p.id
WHERE i.seller_id = :seller_id
ORDER BY i.created_at DESC
''', seller_id=seller_id)

        return [Inventory(*row) for row in rows]

    # ================================
    # ADD
    # ================================
    @staticmethod
    def add(seller_id, product_id, quantity, price):
        try:
            rows = app.db.execute('''
INSERT INTO Inventory (seller_id, product_id, quantity, price)
VALUES (:seller_id, :product_id, :quantity, :price)
RETURNING id
''',
                                  seller_id=seller_id,
                                  product_id=product_id,
                                  quantity=quantity,
                                  price=price)

            return Inventory.get(rows[0][0])
        except Exception as e:
            print("Error adding to inventory:", e)
            return None

    # ================================
    # UPDATE
    # ================================
    @staticmethod
    def update(id, quantity=None, price=None):
        try:
            updates = []
            params = {"id": id}

            if quantity is not None:
                updates.append("quantity = :quantity")
                params["quantity"] = quantity

            if price is not None:
                updates.append("price = :price")
                params["price"] = price

            if not updates:
                return Inventory.get(id)

            updates.append("updated_at = (current_timestamp AT TIME ZONE 'UTC')")

            query = f'''
UPDATE Inventory
SET {', '.join(updates)}
WHERE id = :id
RETURNING id
'''
            rows = app.db.execute(query, **params)
            return Inventory.get(rows[0][0])
        except Exception as e:
            print("Error updating inventory:", e)
            return None

    # ================================
    # DELETE
    # ================================
    @staticmethod
    def delete(id):
        try:
            app.db.execute('DELETE FROM Inventory WHERE id = :id', id=id)
            return True
        except Exception as e:
            print("Error deleting inventory:", e)
            return False

    # ================================
    # CHECK EXISTS
    # ================================
    @staticmethod
    def check_exists(seller_id, product_id):
        rows = app.db.execute('''
SELECT id
FROM Inventory
WHERE seller_id = :seller_id AND product_id = :product_id
''',
                              seller_id=seller_id,
                              product_id=product_id)
        return len(rows) > 0

    # ================================
    # CONVERT TO DICT
    # ================================
    def to_dict(self):
        return {
            "id": self.id,
            "seller_id": self.seller_id,
            "product_id": self.product_id,
            "product_name": self.product_name,
            "image_url": self.image_url,  # NEW
            "quantity": self.quantity,
            "price": float(self.price),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }

    # ================================
    # GET SELLERS FOR A PRODUCT
    # ================================
    @staticmethod
    def get_sellers_for_product(product_id):
        rows = app.db.execute('''
SELECT i.id, i.seller_id, i.product_id, i.quantity, i.price,
       i.created_at, i.updated_at,
       p.name, p.image_url
FROM Inventory i
JOIN Products p ON i.product_id = p.id
WHERE i.product_id = :pid AND i.quantity > 0
ORDER BY i.price ASC
''', pid=product_id)

        return [Inventory(*row) for row in rows]

    # ================================
    # NEW: COUNT SELLERS FOR PRODUCT
    # ================================
    @staticmethod
    def count_sellers(product_id):
        rows = app.db.execute('''
SELECT COUNT(*)
FROM Inventory
WHERE product_id = :pid AND quantity > 0
''', pid=product_id)

        return rows[0][0] if rows else 0

    # ================================
    # NEW: CHECK IF PRODUCT HAS SELLERS
    # ================================
    @staticmethod
    def has_seller(product_id):
        return Inventory.count_sellers(product_id) > 0
