from flask import current_app as app
from datetime import datetime

class Order:
    """
    Represents an order placed by a buyer.
    Maps to the Orders table.
    """
    
    def __init__(self, id, buyer_id, total_amount, order_status, 
                 created_at, updated_at):
        self.id = id
        self.buyer_id = buyer_id
        self.total_amount = total_amount
        self.order_status = order_status
        self.created_at = created_at
        self.updated_at = updated_at

    @staticmethod
    def get(id):
        rows = app.db.execute('''
SELECT id, buyer_id, total_amount, order_status, created_at, updated_at
FROM Orders
WHERE id = :id
''', id=id)
        return Order(*rows[0]) if rows else None

    @staticmethod
    def get_all_by_buyer(buyer_id):
        rows = app.db.execute('''
SELECT id, buyer_id, total_amount, order_status, created_at, updated_at
FROM Orders
WHERE buyer_id = :buyer_id
ORDER BY created_at DESC
''', buyer_id=buyer_id)
        return [Order(*row) for row in rows]

    @staticmethod
    def create_from_cart(buyer_id):
        """
        Create an order from the buyer's cart items.
        1. Read cart items
        2. Create Order
        3. Insert OrderItems (NO inventory_id / NO subtotal)
        4. Deduct inventory
        5. Clear cart
        """
        from .cart import Cart
        
        cart_items = Cart.get_cart_for_user(buyer_id, saved_for_later=False)
        if not cart_items:
            raise ValueError("Cart is empty")

        total_amount = sum(item.product_price * item.qty for item in cart_items)

        order_rows = app.db.execute('''
INSERT INTO Orders (buyer_id, total_amount, order_status, created_at, updated_at)
VALUES (:buyer_id, :total_amount, 'pending',
        (current_timestamp AT TIME ZONE 'UTC'),
        (current_timestamp AT TIME ZONE 'UTC'))
RETURNING id, buyer_id, total_amount, order_status, created_at, updated_at
''', buyer_id=buyer_id, total_amount=total_amount)

        if not order_rows:
            raise ValueError("Failed to create order")

        order_id = order_rows[0][0]

        # Create order items
        for item in cart_items:
            inv_rows = app.db.execute('''
SELECT seller_id, quantity, price
FROM Inventory
WHERE id = :inventory_id
''', inventory_id=item.inventory_id)

            if not inv_rows:
                raise ValueError(f"Inventory item {item.inventory_id} not found")

            seller_id = inv_rows[0][0]
            current_inv_qty = inv_rows[0][1]

            if current_inv_qty < item.qty:
                raise ValueError(f"Insufficient inventory for product {item.product_name}")

            app.db.execute('''
INSERT INTO OrderItems (order_id, product_id, seller_id, quantity, unit_price,
                        fulfillment_status, created_at)
VALUES (:order_id, :product_id, :seller_id, :quantity, :unit_price,
        'pending', (current_timestamp AT TIME ZONE 'UTC'))
''',
                order_id=order_id,
                product_id=item.product_id,
                seller_id=seller_id,
                quantity=item.qty,
                unit_price=item.product_price
            )

            # Deduct inventory
            app.db.execute('''
UPDATE Inventory
SET quantity = quantity - :qty,
    updated_at = (current_timestamp AT TIME ZONE 'UTC')
WHERE id = :inventory_id
''', qty=item.qty, inventory_id=item.inventory_id)

        # Clear cart
        app.db.execute('''
DELETE FROM Carts
WHERE buyer_id = :buyer_id AND is_saved_for_later = FALSE
''', buyer_id=buyer_id)

        return Order.get(order_id)



class OrderItem:
    """
    Represents a single item inside an order.
    Maps to the OrderItems table.
    """

    def __init__(self, id, order_id, product_id, seller_id, quantity, 
                 unit_price, fulfillment_status, fulfilled_at, created_at,
                 product_name=None, buyer_name=None):
        self.id = id
        self.order_id = order_id
        self.inventory_id = inventory_id
        self.product_id = product_id
        self.seller_id = seller_id
        self.quantity = quantity
        self.unit_price = unit_price
        self.fulfillment_status = fulfillment_status
        self.fulfilled_at = fulfilled_at
        self.created_at = created_at
        
        # Optional joined fields
        self.product_name = product_name
        self.buyer_name = buyer_name

    @staticmethod
    def get(id):
        rows = app.db.execute('''
SELECT id, order_id, inventory_id, product_id, seller_id, quantity, unit_price,
       fulfillment_status, fulfilled_at, created_at
FROM OrderItems
WHERE id = :id
''', id=id)
        return OrderItem(*rows[0]) if rows else None

    @staticmethod
    def create(order_id, inventory_id, product_id, seller_id, quantity, unit_price):
        """
        Create a new order item.
        Returns the created OrderItem object or None if failed.
        """
        try:
            subtotal = quantity * unit_price
            rows = app.db.execute('''
INSERT INTO OrderItems (order_id, inventory_id, product_id, seller_id, quantity, 
                        unit_price, subtotal, fulfillment_status, created_at)
VALUES (:order_id, :inventory_id, :product_id, :seller_id, :quantity, 
        :unit_price, :subtotal, 'pending', 
        (current_timestamp AT TIME ZONE 'UTC'))
RETURNING id, order_id, inventory_id, product_id, seller_id, quantity, unit_price,
          fulfillment_status, fulfilled_at, created_at
''',
                                  order_id=order_id,
                                  inventory_id=inventory_id,
                                  product_id=product_id,
                                  seller_id=seller_id,
                                  quantity=quantity,
                                  unit_price=unit_price,
                                  subtotal=subtotal)
            if rows:
                return OrderItem(*rows[0])
            return None
        except Exception as e:
            print(f"Error creating order item: {str(e)}")
            return None

    @staticmethod
    def get_all_by_order(order_id):
        rows = app.db.execute('''
SELECT oi.id, oi.order_id, oi.product_id, oi.seller_id, oi.quantity,
       oi.unit_price, oi.fulfillment_status, oi.fulfilled_at, oi.created_at,
       p.name, NULL, NULL
FROM OrderItems oi
JOIN Products p ON oi.product_id = p.id
WHERE oi.order_id = :order_id
ORDER BY oi.created_at
''', order_id=order_id)

        return [OrderItem(*row) for row in rows]

    @staticmethod
    def get_all_by_seller(seller_id, status=None):

        sql = '''
SELECT oi.id, oi.order_id, oi.product_id, oi.seller_id, oi.quantity,
       oi.unit_price, oi.fulfillment_status, oi.fulfilled_at, oi.created_at,
       p.name,
       u.firstname || ' ' || u.lastname
FROM OrderItems oi
JOIN Products p ON oi.product_id = p.id
JOIN Orders o ON oi.order_id = o.id
JOIN Users u ON o.buyer_id = u.id
WHERE oi.seller_id = :seller_id
'''

        if status:
            sql += " AND oi.fulfillment_status = :status"

        sql += " ORDER BY oi.created_at DESC"

        rows = app.db.execute(sql, seller_id=seller_id, status=status)

        return [OrderItem(*row) for row in rows]

    @staticmethod
    def fulfill(id):
        rows = app.db.execute('''
UPDATE OrderItems
SET fulfillment_status = 'fulfilled',
    fulfilled_at = (current_timestamp AT TIME ZONE 'UTC')
WHERE id = :id AND fulfillment_status = 'pending'
RETURNING id
''', id=id)

        return OrderItem.get(rows[0][0]) if rows else None

    @staticmethod
    def check_order_fully_fulfilled(order_id):
        rows = app.db.execute('''
SELECT COUNT(*),
       SUM(CASE WHEN fulfillment_status = 'fulfilled' THEN 1 ELSE 0 END)
FROM OrderItems
WHERE order_id = :order_id
''', order_id=order_id)

        total, fulfilled = rows[0]
        return total > 0 and total == fulfilled

    def to_dict(self):
        return {
            'id': self.id,
            'order_id': self.order_id,
            'product_id': self.product_id,
            'product_name': self.product_name,
            'seller_id': self.seller_id,
            'quantity': self.quantity,
            'unit_price': float(self.unit_price),
            'fulfillment_status': self.fulfillment_status,
            'fulfilled_at': self.fulfilled_at.isoformat() if self.fulfilled_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'buyer_name': self.buyer_name
        }
