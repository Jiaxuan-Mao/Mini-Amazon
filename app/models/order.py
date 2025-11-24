from flask import current_app as app
from datetime import datetime


class Order:
    """
    Represents an order placed by a buyer.
    Maps to the Orders table.
    """
    
    def __init__(self, id, buyer_id, total_amount, order_status, 
                 created_at, updated_at):
        """
        Constructor - maps to Orders table columns
        """
        self.id = id
        self.buyer_id = buyer_id
        self.total_amount = total_amount
        self.order_status = order_status
        self.created_at = created_at
        self.updated_at = updated_at

    @staticmethod
    def get(id):
        """
        Get a single order by its ID.
        """
        rows = app.db.execute('''
SELECT id, buyer_id, total_amount, order_status, created_at, updated_at
FROM Orders
WHERE id = :id
''',
                              id=id)
        return Order(*(rows[0])) if rows else None

    @staticmethod
    def get_all_by_buyer(buyer_id):
        """
        Get all orders for a specific buyer, sorted by most recent first.
        """
        rows = app.db.execute('''
SELECT id, buyer_id, total_amount, order_status, created_at, updated_at
FROM Orders
WHERE buyer_id = :buyer_id
ORDER BY created_at DESC
''',
                              buyer_id=buyer_id)
        return [Order(*row) for row in rows]

    @staticmethod
    def create_from_cart(buyer_id):
        """
        Create an order from the buyer's cart items.
        This will:
        1. Get all cart items (not saved for later)
        2. Create an Order
        3. Create OrderItems for each cart item
        4. Update inventory quantities
        5. Clear the cart
        
        Returns:
            Order object if successful, None otherwise
        """
        from .cart import Cart
        
        # Get cart items
        cart_items = Cart.get_cart_for_user(buyer_id, saved_for_later=False)
        if not cart_items:
            raise ValueError("Cart is empty")
        
        # Calculate total
        total_amount = sum(item.product_price * item.qty for item in cart_items)
        
        # Create order
        order_rows = app.db.execute('''
INSERT INTO Orders (buyer_id, total_amount, order_status, created_at, updated_at)
VALUES (:buyer_id, :total_amount, 'pending', 
        (current_timestamp AT TIME ZONE 'UTC'),
        (current_timestamp AT TIME ZONE 'UTC'))
RETURNING id, buyer_id, total_amount, order_status, created_at, updated_at
''',
                                    buyer_id=buyer_id,
                                    total_amount=total_amount)
        
        if not order_rows:
            raise ValueError("Failed to create order")
        
        order_id = order_rows[0][0]
        
        # Create order items and update inventory
        for item in cart_items:
            # Get inventory info to get seller_id
            inv_rows = app.db.execute('''
SELECT seller_id, quantity, price
FROM inventory
WHERE id = :inventory_id
''',
                                      inventory_id=item.inventory_id)
            
            if not inv_rows:
                raise ValueError(f"Inventory item {item.inventory_id} not found")
            
            seller_id = inv_rows[0][0]
            current_inv_qty = inv_rows[0][1]
            
            # Check inventory is still sufficient
            if current_inv_qty < item.qty:
                raise ValueError(f"Insufficient inventory for product {item.product_name}")
            
            # Create order item
            subtotal = item.qty * item.product_price
            app.db.execute('''
INSERT INTO OrderItems (order_id, inventory_id, product_id, seller_id, quantity, unit_price, 
                        subtotal, fulfillment_status, created_at)
VALUES (:order_id, :inventory_id, :product_id, :seller_id, :quantity, :unit_price, 
        :subtotal, 'pending', (current_timestamp AT TIME ZONE 'UTC'))
''',
                          order_id=order_id,
                          inventory_id=item.inventory_id,
                          product_id=item.product_id,
                          seller_id=seller_id,
                          quantity=item.qty,
                          unit_price=item.product_price,
                          subtotal=subtotal)
            
            # Update inventory quantity
            app.db.execute('''
UPDATE inventory
SET quantity = quantity - :qty,
    updated_at = (current_timestamp AT TIME ZONE 'UTC')
WHERE id = :inventory_id
''',
                          qty=item.qty,
                          inventory_id=item.inventory_id)
        
        # Clear the cart (remove items that were checked out)
        app.db.execute('''
DELETE FROM carts
WHERE buyer_id = :buyer_id AND is_saved_for_later = FALSE
''',
                      buyer_id=buyer_id)
        
        # Return the created order
        return Order.get(order_id)


class OrderItem:
    """
    Represents a line item in an order.
    Maps to the OrderItems table.
    This is what sellers need to fulfill!
    """
    
    def __init__(self, id, order_id, inventory_id, product_id, seller_id, quantity, 
                 unit_price, subtotal, fulfillment_status, fulfilled_at, created_at,
                 product_name=None, buyer_name=None, buyer_address=None):
        """
        Constructor - maps to OrderItems table columns
        Optional fields (product_name, buyer_name, buyer_address) are populated via JOINs
        """
        self.id = id
        self.order_id = order_id
        self.inventory_id = inventory_id
        self.product_id = product_id
        self.seller_id = seller_id
        self.quantity = quantity
        self.unit_price = unit_price
        self.subtotal = subtotal
        self.fulfillment_status = fulfillment_status
        self.fulfilled_at = fulfilled_at
        self.created_at = created_at
        # Optional fields from JOINs
        self.product_name = product_name
        self.buyer_name = buyer_name
        self.buyer_address = buyer_address

    @staticmethod
    def get(id):
        """
        Get a single order item by its ID.
        """
        rows = app.db.execute('''
SELECT id, order_id, inventory_id, product_id, seller_id, quantity, unit_price,
       subtotal, fulfillment_status, fulfilled_at, created_at
FROM OrderItems
WHERE id = :id
''',
                              id=id)
        return OrderItem(*(rows[0])) if rows else None

    @staticmethod
    def get_all_by_order(order_id):
        """
        Get all items for a specific order.
        Useful for buyers viewing their order details.
        """
        rows = app.db.execute('''
SELECT oi.id, oi.order_id, oi.inventory_id, oi.product_id, oi.seller_id, oi.quantity, 
       oi.unit_price, oi.subtotal, oi.fulfillment_status, oi.fulfilled_at, oi.created_at,
       p.name
FROM OrderItems oi
JOIN Products p ON oi.product_id = p.id
WHERE oi.order_id = :order_id
ORDER BY oi.created_at
''',
                              order_id=order_id)
        return [OrderItem(*row) for row in rows]

    @staticmethod
    def get_all_by_seller(seller_id, status=None):
        """
        Get all order items for a specific seller.
        THIS IS THE KEY METHOD FOR ORDER FULFILLMENT!
        
        Args:
            seller_id: The seller's user ID
            status: Optional filter by fulfillment_status ('pending' or 'fulfilled')
                   If None, returns all items regardless of status
        
        Returns:
            List of OrderItem objects with product name and buyer info
        """
        if status:
            rows = app.db.execute('''
SELECT oi.id, oi.order_id, oi.inventory_id, oi.product_id, oi.seller_id, oi.quantity, 
       oi.unit_price, oi.subtotal, oi.fulfillment_status, oi.fulfilled_at, oi.created_at,
       p.name, u.firstname || ' ' || u.lastname, u.email
FROM OrderItems oi
JOIN Products p ON oi.product_id = p.id
JOIN Orders o ON oi.order_id = o.id
JOIN Users u ON o.buyer_id = u.id
WHERE oi.seller_id = :seller_id 
  AND oi.fulfillment_status = :status
ORDER BY oi.created_at DESC
''',
                                  seller_id=seller_id,
                                  status=status)
        else:
            rows = app.db.execute('''
SELECT oi.id, oi.order_id, oi.inventory_id, oi.product_id, oi.seller_id, oi.quantity, 
       oi.unit_price, oi.subtotal, oi.fulfillment_status, oi.fulfilled_at, oi.created_at,
       p.name, u.firstname || ' ' || u.lastname, u.email
FROM OrderItems oi
JOIN Products p ON oi.product_id = p.id
JOIN Orders o ON oi.order_id = o.id
JOIN Users u ON o.buyer_id = u.id
WHERE oi.seller_id = :seller_id
ORDER BY oi.created_at DESC
''',
                                  seller_id=seller_id)
        return [OrderItem(*row) for row in rows]

    @staticmethod
    def fulfill(id):
        """
        Mark an order item as fulfilled.
        Sets fulfillment_status to 'fulfilled' and records the fulfillment time.
        
        Args:
            id: The order item ID to fulfill
        
        Returns:
            Updated OrderItem object if successful, None otherwise
        """
        try:
            rows = app.db.execute('''
UPDATE OrderItems
SET fulfillment_status = 'fulfilled',
    fulfilled_at = (current_timestamp AT TIME ZONE 'UTC')
WHERE id = :id AND fulfillment_status = 'pending'
RETURNING id
''',
                                  id=id)
            if rows and len(rows) > 0:
                return OrderItem.get(rows[0][0])
            return None
        except Exception as e:
            print(f"Error fulfilling order item: {str(e)}")
            return None

    @staticmethod
    def check_order_fully_fulfilled(order_id):
        """
        Check if all items in an order have been fulfilled.
        Used to update the overall order status.
        
        Returns:
            True if all items are fulfilled, False otherwise
        """
        rows = app.db.execute('''
SELECT COUNT(*) as total,
       SUM(CASE WHEN fulfillment_status = 'fulfilled' THEN 1 ELSE 0 END) as fulfilled
FROM OrderItems
WHERE order_id = :order_id
''',
                              order_id=order_id)
        if rows:
            total, fulfilled = rows[0]
            return total > 0 and total == fulfilled
        return False

    def to_dict(self):
        """
        Convert OrderItem object to dictionary for JSON serialization.
        Handles Decimal and datetime conversions.
        """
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
            'buyer_name': self.buyer_name,
            'buyer_address': self.buyer_address
        }