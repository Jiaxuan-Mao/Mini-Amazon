from flask import current_app as app


class Inventory:
    """
    Represents a product in a seller's inventory.
    """

    def __init__(self, id, seller_id, product_id, quantity, price,
                 created_at, updated_at, product_name=None):
        self.id = id
        self.seller_id = seller_id
        self.product_id = product_id
        self.quantity = quantity
        self.price = price
        self.created_at = created_at
        self.updated_at = updated_at
        self.product_name = product_name  # from JOIN, optional

    # ================================
    # BASIC GETTERS
    # ================================
    @staticmethod
    def get(id):
        rows = app.db.execute('''
SELECT id, seller_id, product_id, quantity, price, created_at, updated_at
FROM Inventory
WHERE id = :id
''', id=id)
        return Inventory(*rows[0]) if rows else None

    @staticmethod
    def get_all_by_seller(seller_id):
        rows = app.db.execute('''
SELECT i.id, i.seller_id, i.product_id, i.quantity, i.price,
       i.created_at, i.updated_at, p.name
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
       i.created_at, i.updated_at, p.name
FROM Inventory i
JOIN Products p ON i.product_id = p.id
WHERE i.product_id = :pid AND i.quantity > 0
ORDER BY i.price ASC
''', pid=product_id)

        return [Inventory(*row) for row in rows]

    @staticmethod
    def check_availability(inventory_id, requested_quantity):
        """
        Check if inventory has enough quantity available.
        Returns True if available, False otherwise.
        """
        rows = app.db.execute('''
SELECT quantity
FROM Inventory
WHERE id = :inventory_id AND quantity >= :requested_quantity
''',
                              inventory_id=inventory_id,
                              requested_quantity=requested_quantity)
        return len(rows) > 0

    @staticmethod
    def deduct_quantity(inventory_id, quantity):
        """
        Deduct quantity from inventory.
        Returns True if successful, False otherwise.
        """
        try:
            rows = app.db.execute('''
UPDATE Inventory
SET quantity = quantity - :quantity,
    updated_at = (current_timestamp AT TIME ZONE 'UTC')
WHERE id = :inventory_id AND quantity >= :quantity
RETURNING id
''',
                                  inventory_id=inventory_id,
                                  quantity=quantity)
            return len(rows) > 0
        except Exception as e:
            print(f"Error deducting inventory: {str(e)}")
            return False
