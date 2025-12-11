from flask import current_app as app


class Product:
    def __init__(self, id, name, price, available, description,
                 image_url, category_id, avg_rating=None, review_count=None):

        self.id = id
        self.name = name
        self.price = price
        self.available = available

        # Avoid blank descriptions
        if description and description.strip():
            self.description = description
        else:
            self.description = "No description available."

        self.image_url = image_url
        self.category_id = category_id

        self.avg_rating = avg_rating
        self.review_count = review_count

    # ============================================================
    # GET SINGLE PRODUCT
    # ============================================================
    @staticmethod
    def get(id):
        rows = app.db.execute('''
            SELECT 
                p.id, p.name, p.price, p.available, p.description,
                p.image_url, p.category_id,
                COALESCE(AVG(f.rating), 0) AS avg_rating,
                COUNT(f.rating) AS review_count
            FROM Products p
            LEFT JOIN Feedback f
                ON f.target_type='product' AND f.target_id = p.id
            WHERE p.id = :id
            GROUP BY p.id
        ''', id=id)

        return Product(*rows[0]) if rows else None

    # ============================================================
    # GET ALL
    # ============================================================
    @staticmethod
    def get_all(available=True):
        rows = app.db.execute('''
            SELECT 
                p.id, p.name, p.price, p.available, p.description,
                p.image_url, p.category_id,
                COALESCE(AVG(f.rating), 0) AS avg_rating,
                COUNT(f.rating) AS review_count
            FROM Products p
            LEFT JOIN Feedback f
                ON f.target_type='product' AND f.target_id = p.id
            WHERE p.available = :available
            GROUP BY p.id
        ''', available=available)

        return [Product(*row) for row in rows]

    # ============================================================
    # TOP-K (price-based)
    # ============================================================
    @staticmethod
    def get_top_k(k):
        try:
            k = int(k)
        except:
            k = 5

        k = min(max(k, 1), 100)

        rows = app.db.execute('''
            SELECT 
                p.id, p.name, p.price, p.available, p.description,
                p.image_url, p.category_id,
                COALESCE(AVG(f.rating), 0) AS avg_rating,
                COUNT(f.rating) AS review_count
            FROM Products p
            LEFT JOIN Feedback f
                ON f.target_type='product' AND f.target_id = p.id
            WHERE p.available = TRUE
            GROUP BY p.id
            ORDER BY p.price DESC
            LIMIT :k
        ''', k=k)

        return [Product(*row) for row in rows]

    # ============================================================
    # SEARCH / FILTER / SORT
    # ============================================================
    @staticmethod
    def search(query="", category_id=None, sort=None,
               min_rating=None, min_price=None, max_price=None):

        sql = '''
            SELECT 
                p.id, p.name, p.price, p.available,
                p.description, p.image_url, p.category_id,
                COALESCE(AVG(f.rating), 0) AS avg_rating,
                COUNT(f.rating) AS review_count
            FROM Products p
            LEFT JOIN Feedback f
                ON f.target_type='product' AND f.target_id = p.id
            LEFT JOIN OrderItems oi
                ON oi.product_id = p.id
            WHERE p.available = TRUE
        '''

        params = {}

        if query:
            sql += " AND (p.name ILIKE :q OR p.description ILIKE :q)"
            params["q"] = f"%{query}%"

        if category_id:
            sql += " AND p.category_id = :cid"
            params["cid"] = category_id

        if min_price is not None:
            sql += " AND p.price >= :minp"
            params["minp"] = min_price

        if max_price is not None:
            sql += " AND p.price <= :maxp"
            params["maxp"] = max_price

        sql += " GROUP BY p.id"

        if min_rating is not None:
            sql += " HAVING COALESCE(AVG(f.rating), 0) >= :min_rating"
            params["min_rating"] = min_rating

        if sort == "price_asc":
            sql += " ORDER BY p.price ASC"
        elif sort == "price_desc":
            sql += " ORDER BY p.price DESC"
        elif sort == "rating":
            sql += " ORDER BY avg_rating DESC"
        elif sort == "reviews":
            sql += " ORDER BY review_count DESC"
        elif sort == "sales":
            sql += " ORDER BY COALESCE(SUM(oi.quantity), 0) DESC"

        rows = app.db.execute(sql, **params)
        return [Product(*row) for row in rows]

    # ============================================================
    # GET PRODUCT BY NAME
    # ============================================================
    @staticmethod
    def get_by_name(name):
        rows = app.db.execute('''
            SELECT 
                p.id, p.name, p.price, p.available, p.description,
                p.image_url, p.category_id,
                COALESCE(AVG(f.rating), 0) AS avg_rating,
                COUNT(f.rating) AS review_count
            FROM Products p
            LEFT JOIN Feedback f
                ON f.target_type='product' AND f.target_id = p.id
            WHERE p.name = :name
            GROUP BY p.id
        ''', name=name)

        return Product(*rows[0]) if rows else None

    # ============================================================
    # CREATE PRODUCT
    # ============================================================
    @staticmethod
    def create(name, price, description='', image_url='', category_id=None, available=True):
        rows = app.db.execute('''
            INSERT INTO Products(name, price, available, description, image_url, category_id)
            VALUES(:name, :price, :available, :description, :image_url, :category_id)
            RETURNING id
        ''',
        name=name, price=price, available=available,
        description=description, image_url=image_url,
        category_id=category_id)

        return Product.get(rows[0][0]) if rows else None

    # ============================================================
    # SIMPLE CREATE
    # ============================================================
    @staticmethod
    def create_simple(name, price, available=True):

        description = "No description available."
        image_url = ""
        category_id = None

        rows = app.db.execute('''
            INSERT INTO Products(name, price, available, description, image_url, category_id)
            VALUES(:name, :price, :available, :description, :image_url, :category_id)
            RETURNING id
        ''',
        name=name, price=price, available=available,
        description=description, image_url=image_url,
        category_id=category_id)

        return Product.get(rows[0][0]) if rows else None

    # ============================================================
    # UPDATE
    # ============================================================
    @staticmethod
    def update(id, name=None, price=None, description=None,
               image_url=None, category_id=None, available=None):

        updates = []
        params = {"id": id}

        if name is not None:
            updates.append("name = :name")
            params["name"] = name

        if price is not None:
            updates.append("price = :price")
            params["price"] = price

        if description is not None:
            updates.append("description = :description")
            params["description"] = description

        if image_url is not None:
            updates.append("image_url = :image_url")
            params["image_url"] = image_url

        if category_id is not None:
            updates.append("category_id = :category_id")
            params["category_id"] = category_id

        if available is not None:
            updates.append("available = :available")
            params["available"] = available

        if not updates:
            return Product.get(id)

        query = f'''
            UPDATE Products
            SET {', '.join(updates)}
            WHERE id = :id
            RETURNING id
        '''

        rows = app.db.execute(query, **params)
        return Product.get(rows[0][0]) if rows else None

    # ============================================================
    # ✅ NEW: UPDATE IMAGE ONLY (FOR INVENTORY UPLOAD)
    # ============================================================
    @staticmethod
    def update_image(pid, image_url):
        try:
            rows = app.db.execute(
                '''
                UPDATE Products
                SET image_url = :image_url
                WHERE id = :pid
                RETURNING id
                ''',
                pid=pid,
                image_url=image_url
            )
            return Product.get(rows[0][0]) if rows else None
        except Exception as e:
            print("update_image error:", e)
            return None
