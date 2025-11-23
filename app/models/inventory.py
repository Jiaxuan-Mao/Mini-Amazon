from flask import current_app as app


class Inventory:
    """
    Represents a product in a seller's inventory.
    Similar to WishlistItem but for sellers managing stock.
    """
    
    def __init__(self, id, seller_id, product_id, quantity, price, 
                 created_at, updated_at, product_name=None):
        """
        Constructor - maps to Inventory table columns
        product_name is optional, populated when JOINing with Products
        """
        self.id = id
        self.seller_id = seller_id
        self.product_id = product_id
        self.quantity = quantity
        self.price = price
        self.created_at = created_at
        self.updated_at = updated_at
        self.product_name = product_name  # from JOIN, optional

    @staticmethod
    def get(id):
        """
        Get a single inventory item by its ID.
        Similar to Purchase.get()
        """
        rows = app.db.execute('''
SELECT id, seller_id, product_id, quantity, price, created_at, updated_at
FROM Inventory
WHERE id = :id
''',
                              id=id)
        return Inventory(*(rows[0])) if rows else None

    @staticmethod
    def get_all_by_seller(seller_id):
        """
        Get all inventory items for a specific seller.
        Similar to Purchase.get_all_by_uid_since() but JOINs with Products.
        THIS IS THE MILESTONE 3 REQUIRED METHOD!
        """
        rows = app.db.execute('''
SELECT i.id, i.seller_id, i.product_id, i.quantity, i.price, 
       i.created_at, i.updated_at, p.name
FROM Inventory i
JOIN Products p ON i.product_id = p.id
WHERE i.seller_id = :seller_id
ORDER BY i.created_at DESC
''',
                              seller_id=seller_id)
        return [Inventory(*row) for row in rows]

    @staticmethod
    def add(seller_id, product_id, quantity, price):
        """
        Add a new product to seller's inventory.
        Similar to User.register() - INSERTs and returns new object.
        Handles UNIQUE constraint violation if product already in inventory.
        """
        try:
            rows = app.db.execute('''
INSERT INTO Inventory(seller_id, product_id, quantity, price)
VALUES(:seller_id, :product_id, :quantity, :price)
RETURNING id
''',
                                  seller_id=seller_id,
                                  product_id=product_id,
                                  quantity=quantity,
                                  price=price)
            id = rows[0][0]
            return Inventory.get(id)
        except Exception as e:
            # Likely UNIQUE constraint violation (seller already has this product)
            print(f"Error adding to inventory: {str(e)}")
            return None

    @staticmethod
    def update(id, quantity=None, price=None):
        """
        Update inventory quantity and/or price.
        This is specific to Inventory - Wishlist wouldn't need this.
        """
        try:
            # Build dynamic UPDATE query based on what's provided
            updates = []
            params = {'id': id}
            
            if quantity is not None:
                updates.append('quantity = :quantity')
                params['quantity'] = quantity
            
            if price is not None:
                updates.append('price = :price')
                params['price'] = price
            
            if not updates:
                return Inventory.get(id)  # Nothing to update
            
            # Always update the updated_at timestamp
            updates.append("updated_at = (current_timestamp AT TIME ZONE 'UTC')")
            
            query = f'''
UPDATE Inventory
SET {', '.join(updates)}
WHERE id = :id
RETURNING id
'''
            rows = app.db.execute(query, **params)
            return Inventory.get(rows[0][0]) if rows else None
        except Exception as e:
            print(f"Error updating inventory: {str(e)}")
            return None

    @staticmethod
    def delete(id):
        """
        Remove a product from seller's inventory.
        Tutorial says this can be ignored for Wishlist, but essential for Inventory.
        """
        try:
            app.db.execute('''
DELETE FROM Inventory
WHERE id = :id
''',
                          id=id)
            return True
        except Exception as e:
            print(f"Error deleting inventory: {str(e)}")
            return False

    @staticmethod
    def check_exists(seller_id, product_id):
        """
        Check if a seller already has a product in inventory.
        Useful before attempting to add (client-side validation).
        """
        rows = app.db.execute('''
SELECT id
FROM Inventory
WHERE seller_id = :seller_id AND product_id = :product_id
''',
                              seller_id=seller_id,
                              product_id=product_id)
        return len(rows) > 0

    @staticmethod
    def get_all_by_product(product_id):
        """
        Get all inventory items (sellers) for a specific product.
        Returns inventory items with seller information.
        """
        rows = app.db.execute('''
SELECT i.id, i.seller_id, i.product_id, i.quantity, i.price, 
       i.created_at, i.updated_at, p.name,
       u.firstname, u.lastname, u.email
FROM Inventory i
JOIN Products p ON i.product_id = p.id
JOIN Users u ON i.seller_id = u.id
WHERE i.product_id = :product_id AND i.quantity > 0
ORDER BY i.price ASC, i.quantity DESC
''',
                              product_id=product_id)
        result = []
        for row in rows:
            inv = Inventory(row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7])
            # Add seller info as attributes
            inv.seller_firstname = row[8]
            inv.seller_lastname = row[9]
            inv.seller_email = row[10]
            inv.seller_name = f"{row[8]} {row[9]}".strip()
            result.append(inv)
        return result
    
    def to_dict(self):
        """
        Convert Inventory object to dictionary for JSON serialization.
        Handles Decimal and datetime conversions.
        """
        return {'id': self.id,
                'seller_id': self.seller_id,
                'product_id': self.product_id,
                'product_name': self.product_name,
                'quantity': self.quantity,
                'price': float(self.price),  # Convert Decimal to float
                'created_at': self.created_at.isoformat() if self.created_at else None,  # datetime to ISO string
                'updated_at': self.updated_at.isoformat() if self.updated_at else None
                }