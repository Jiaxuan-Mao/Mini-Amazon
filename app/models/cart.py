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

        app.db.execute(
            """
            UPDATE carts
               SET qty = :qty,
                   updated_at = (current_timestamp AT TIME ZONE 'UTC')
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

        app.db.execute(
            """
            UPDATE carts
               SET is_saved_for_later = :saved,
                   updated_at = (current_timestamp AT TIME ZONE 'UTC')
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
    def add_item(buyer_id: int, inventory_id: int, qty: int) -> None:
        """添加商品到购物车，如果已存在则更新数量"""
        buyer_id = Cart._ensure_pos_int(buyer_id, "buyer_id")
        inventory_id = Cart._ensure_pos_int(inventory_id, "inventory_id")
        qty = Cart._ensure_pos_int(qty, "qty")
        if qty == 0:
            raise ValueError("qty must be >= 1")

        app.db.execute(
            """
            INSERT INTO carts (buyer_id, product_id, inventory_id, qty, is_saved_for_later, created_at, updated_at)
            SELECT 
                :buyer_id,
                i.product_id,
                :inventory_id,
                :qty,
                FALSE,
                (current_timestamp AT TIME ZONE 'UTC'),
                (current_timestamp AT TIME ZONE 'UTC')
            FROM inventory i
            WHERE i.id = :inventory_id
            ON CONFLICT (buyer_id, inventory_id)
            DO UPDATE SET
                qty = carts.qty + :qty,
                updated_at = (current_timestamp AT TIME ZONE 'UTC')
            """,
            buyer_id=buyer_id, inventory_id=inventory_id, qty=qty
        )

    @staticmethod
    def clear(buyer_id: int) -> None:
        """清空购物车（只删除非 saved_for_later 的商品）"""
        buyer_id = Cart._ensure_pos_int(buyer_id, "buyer_id")
        app.db.execute(
            """
            DELETE FROM carts
            WHERE buyer_id = :buyer_id AND is_saved_for_later = FALSE
            """,
            buyer_id=buyer_id
        )
