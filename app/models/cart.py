# app/models/cart.py
from dataclasses import dataclass
from typing import List
from flask import current_app as app


@dataclass
class CartRow:
    product_id: int
    product_name: str
    buyer_id: int
    inventory_id: int
    seller_id: int          # ⭐ 新增：卖家 id
    seller_name: str
    qty: int
    is_saved_for_later: bool
    product_price: float


class Cart:
    @staticmethod
    def _ensure_pos_int(value, name: str) -> int:
        try:
            iv = int(value)
        except (TypeError, ValueError):
            raise ValueError(f"{name} must be a positive integer")
        if iv < 0:
            raise ValueError(f"{name} must be a positive integer")
        return iv

    @staticmethod
    def get_cart_for_user(buyer_id, saved_for_later: bool = False) -> List[CartRow]:
        buyer_id = Cart._ensure_pos_int(buyer_id, "buyer_id")

        rows = app.db.execute(
            """
            SELECT
                c.product_id,
                p.name,
                c.buyer_id,
                c.inventory_id,
                i.seller_id,            -- ⭐ 新增：卖家 id
                u.firstname,
                u.lastname,
                c.qty,
                c.is_saved_for_later,
                i.price
            FROM carts c
            JOIN products  p ON c.product_id   = p.id
            JOIN inventory i ON c.inventory_id = i.id
            JOIN users     u ON i.seller_id    = u.id
            WHERE c.buyer_id = :buyer_id
              AND c.is_saved_for_later = :saved_for_later
            ORDER BY c.updated_at DESC, c.id ASC
            """,
            buyer_id=buyer_id,
            saved_for_later=saved_for_later,
        )

        return [
            CartRow(
                product_id=row[0],
                product_name=row[1],
                buyer_id=row[2],
                inventory_id=row[3],
                seller_id=row[4],                        # ⭐ 对应 seller_id
                seller_name=f"{row[5]} {row[6]}".strip(),
                qty=int(row[7]),
                is_saved_for_later=bool(row[8]),
                product_price=float(row[9]),
            )
            for row in rows
        ]

    # ====== 下面是页面交互需要的写操作 ======

    @staticmethod
    def update_qty(buyer_id: int, inventory_id: int, qty: int) -> None:
        """更新数量；qty 必须是正整数。"""
        buyer_id = Cart._ensure_pos_int(buyer_id, "buyer_id")
        inventory_id = Cart._ensure_pos_int(inventory_id, "inventory_id")
        qty = Cart._ensure_pos_int(qty, "qty")
        if qty == 0:
            raise ValueError("qty must be >= 1")

        timestamp_expr = "datetime('now')" if app.db.is_sqlite else "(current_timestamp AT TIME ZONE 'UTC')"
        app.db.execute(
            f"""
            UPDATE carts
               SET qty = :qty,
                   updated_at = {timestamp_expr}
             WHERE buyer_id = :buyer_id
               AND inventory_id = :inventory_id
            """,
            buyer_id=buyer_id, inventory_id=inventory_id, qty=qty
        )

    @staticmethod
    def set_saved_for_later(buyer_id: int, inventory_id: int, saved: bool) -> None:
        """切换是否“稍后再买”"""
        buyer_id = Cart._ensure_pos_int(buyer_id, "buyer_id")
        inventory_id = Cart._ensure_pos_int(inventory_id, "inventory_id")

        timestamp_expr = "datetime('now')" if app.db.is_sqlite else "(current_timestamp AT TIME ZONE 'UTC')"
        app.db.execute(
            f"""
            UPDATE carts
               SET is_saved_for_later = :saved,
                   updated_at = {timestamp_expr}
             WHERE buyer_id = :buyer_id
               AND inventory_id = :inventory_id
            """,
            buyer_id=buyer_id, inventory_id=inventory_id, saved=bool(saved)
        )

    @staticmethod
    def remove_item(buyer_id: int, inventory_id: int) -> None:
        """从购物车移除该库存项"""
        buyer_id = Cart._ensure_pos_int(buyer_id, "buyer_id")
        inventory_id = Cart._ensure_pos_int(inventory_id, "inventory_id")

        app.db.execute(
            """
            DELETE FROM carts
             WHERE buyer_id = :buyer_id
               AND inventory_id = :inventory_id
            """,
            buyer_id=buyer_id, inventory_id=inventory_id
        )

    @staticmethod
    def add_item(buyer_id: int, inventory_id: int, qty: int) -> bool:
        """
        Add an item to cart. If item already exists, update quantity.
        Returns True if successful, False otherwise.
        """
        buyer_id = Cart._ensure_pos_int(buyer_id, "buyer_id")
        inventory_id = Cart._ensure_pos_int(inventory_id, "inventory_id")
        qty = Cart._ensure_pos_int(qty, "qty")
        if qty <= 0:
            raise ValueError("qty must be >= 1")

        # Check if item already in cart
        existing = app.db.execute(
            """
            SELECT qty FROM carts
            WHERE buyer_id = :buyer_id AND inventory_id = :inventory_id
            """,
            buyer_id=buyer_id, inventory_id=inventory_id
        )

        if existing:
            # Update quantity
            new_qty = existing[0][0] + qty
            app.db.execute(
                """
                UPDATE carts
                   SET qty = :qty,
                       updated_at = (current_timestamp AT TIME ZONE 'UTC')
                 WHERE buyer_id = :buyer_id
                   AND inventory_id = :inventory_id
                """,
                buyer_id=buyer_id, inventory_id=inventory_id, qty=new_qty
            )
        else:
            # Get product_id from inventory
            inv_rows = app.db.execute(
                """
                SELECT product_id FROM inventory WHERE id = :inventory_id
                """,
                inventory_id=inventory_id
            )
            if not inv_rows:
                return False
            product_id = inv_rows[0][0]

            # Insert new item
            false_value = "0" if app.db.is_sqlite else "FALSE"
            app.db.execute(
                f"""
                INSERT INTO carts (buyer_id, product_id, inventory_id, qty, is_saved_for_later)
                VALUES (:buyer_id, :product_id, :inventory_id, :qty, {false_value})
                """,
                buyer_id=buyer_id, product_id=product_id, 
                inventory_id=inventory_id, qty=qty
            )
        return True

    @staticmethod
    def checkout(buyer_id: int) -> dict:
        """
        Checkout cart: validate inventory, create purchases, update inventory, clear cart.
        Returns dict with 'success' (bool) and 'message' (str) or 'purchases' (list).
        """
        buyer_id = Cart._ensure_pos_int(buyer_id, "buyer_id")
        
        # Get all cart items (not saved for later)
        cart_items = Cart.get_cart_for_user(buyer_id, saved_for_later=False)
        
        if not cart_items:
            return {'success': False, 'message': 'Cart is empty.'}

        # Validate all items before processing
        from app.models.inventory import Inventory
        validation_errors = []
        for item in cart_items:
            inv = Inventory.get(item.inventory_id)
            if not inv:
                validation_errors.append(f"Product {item.product_name} from seller {item.seller_name} is no longer available.")
                continue
            if inv.quantity < item.qty:
                validation_errors.append(f"Not enough stock for {item.product_name} from {item.seller_name}. Available: {inv.quantity}, Requested: {item.qty}")
            if inv.price != item.product_price:
                validation_errors.append(f"Price changed for {item.product_name} from {item.seller_name}. New price: ${inv.price:.2f}")

        if validation_errors:
            return {'success': False, 'message': '; '.join(validation_errors)}

        # All validations passed, process the order
        # Use a transaction to ensure atomicity
        from sqlalchemy import text
        purchases_created = []
        
        try:
            with app.db.engine.begin() as conn:
                # Process each cart item
                for item in cart_items:
                    # Get current inventory info
                    inv_rows = conn.execute(text("""
                        SELECT quantity, price FROM inventory WHERE id = :inventory_id
                    """), {'inventory_id': item.inventory_id}).fetchall()
                    
                    if not inv_rows or inv_rows[0][0] < item.qty:
                        raise ValueError(f"Insufficient inventory for {item.product_name}")
                    
                    # Update inventory
                    timestamp_expr = "datetime('now')" if app.db.is_sqlite else "(current_timestamp AT TIME ZONE 'UTC')"
                    conn.execute(text(f"""
                        UPDATE inventory 
                        SET quantity = quantity - :qty,
                            updated_at = {timestamp_expr}
                        WHERE id = :inventory_id
                    """), {'qty': item.qty, 'inventory_id': item.inventory_id})
                    
                    # Create purchase records (one per unit, since Purchases table has no quantity field)
                    # SQLite doesn't support RETURNING, so we need to get the last insert id
                    for _ in range(item.qty):
                        if app.db.is_sqlite:
                            # SQLite: use lastrowid
                            result = conn.execute(text("""
                                INSERT INTO Purchases (uid, pid, time_purchased)
                                VALUES (:uid, :pid, datetime('now'))
                            """), {'uid': buyer_id, 'pid': item.product_id})
                            purchase_id = result.lastrowid
                            # Fetch the inserted row
                            purchase_rows = conn.execute(text("""
                                SELECT id, uid, pid, time_purchased
                                FROM Purchases WHERE id = :id
                            """), {'id': purchase_id}).fetchall()
                        else:
                            # PostgreSQL: use RETURNING
                            purchase_rows = conn.execute(text("""
                                INSERT INTO Purchases (uid, pid, time_purchased)
                                VALUES (:uid, :pid, current_timestamp AT TIME ZONE 'UTC')
                                RETURNING id, uid, pid, time_purchased
                            """), {'uid': buyer_id, 'pid': item.product_id}).fetchall()
                        
                        purchases_created.append({
                            'id': purchase_rows[0][0],
                            'product_id': item.product_id,
                            'product_name': item.product_name,
                            'quantity': 1,
                            'price': float(item.product_price),
                            'seller_name': item.seller_name
                        })
                
                # Clear cart (only items that were checked out)
                for item in cart_items:
                    conn.execute(text("""
                        DELETE FROM carts
                        WHERE buyer_id = :buyer_id AND inventory_id = :inventory_id
                    """), {'buyer_id': buyer_id, 'inventory_id': item.inventory_id})
            
            return {
                'success': True,
                'message': f'Successfully placed order for {len(purchases_created)} item(s).',
                'purchases': purchases_created
            }
        except Exception as e:
            return {'success': False, 'message': f'Error during checkout: {str(e)}'}
