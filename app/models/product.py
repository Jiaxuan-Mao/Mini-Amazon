from flask import current_app as app

class Product:
    def __init__(self, id, name, price, available, description, image_url, category_id,
                 avg_rating=None, review_count=None):
        self.id = id
        self.name = name
        self.price = price
        self.available = available

        # Fix empty description
        if description and description.strip():
            self.description = description
        else:
            self.description = "No description available."

        self.image_url = image_url
        self.category_id = category_id

        # Optional (rating info)
        self.avg_rating = avg_rating
        self.review_count = review_count

    # ===========================
    # GET SINGLE PRODUCT
    # ===========================
    @staticmethod
    def get(id):
        rows = app.db.execute('''
            SELECT p.id, p.name, p.price, p.available, p.description, p.image_url, p.category_id,
                   COALESCE(AVG(f.rating), 0) AS avg_rating,
                   COUNT(f.rating) AS review_count
            FROM Products p
            LEFT JOIN Feedback f
                ON f.target_type='product' AND f.target_id=p.id
            WHERE p.id = :id
            GROUP BY p.id
        ''', id=id)

        return Product(*rows[0]) if rows else None

    # ===========================
    # GET ALL PRODUCTS
    # ===========================
    @staticmethod
    def get_all(available=True):
        rows = app.db.execute('''
            SELECT p.id, p.name, p.price, p.available, p.description, p.image_url, p.category_id,
                   COALESCE(AVG(f.rating), 0) AS avg_rating,
                   COUNT(f.rating) AS review_count
            FROM Products p
            LEFT JOIN Feedback f
                ON f.target_type='product' AND f.target_id=p.id
            WHERE p.available = :available
            GROUP BY p.id
        ''', available=available)

        return [Product(*row) for row in rows]

    # ===========================
    # GET TOP-K
    # ===========================
    @staticmethod
    def get_top_k(k):
        try:
            k = int(k)
        except:
            k = 5
        k = min(max(k, 1), 100)

        rows = app.db.execute('''
            SELECT p.id, p.name, p.price, p.available, p.description, p.image_url, p.category_id,
                   COALESCE(AVG(f.rating), 0) AS avg_rating,
                   COUNT(f.rating) AS review_count
            FROM Products p
            LEFT JOIN Feedback f
                ON f.target_type='product' AND f.target_id=p.id
            WHERE p.available = TRUE
            GROUP BY p.id
            ORDER BY p.price DESC
            LIMIT :k
        ''', k=k)

        return [Product(*row) for row in rows]

    # ===========================
    # SEARCH PRODUCTS
    # ===========================
    @staticmethod
    def search(query, category_id=None, sort=None):
        sql = '''
            SELECT p.id, p.name, p.price, p.available, p.description, p.image_url, p.category_id,
                   COALESCE(AVG(f.rating), 0) AS avg_rating,
                   COUNT(f.rating) AS review_count
            FROM Products p
            LEFT JOIN Feedback f
                ON f.target_type='product' AND f.target_id=p.id
            WHERE (p.name ILIKE :q OR p.description ILIKE :q)
        '''
        params = {"q": f"%{query}%"}

        if category_id:
            sql += " AND p.category_id = :cid"
            params["cid"] = category_id

        sql += " GROUP BY p.id"

        if sort == "price_asc":
            sql += " ORDER BY p.price ASC"
        elif sort == "price_desc":
            sql += " ORDER BY p.price DESC"
        elif sort == "rating":
            sql += " ORDER BY avg_rating DESC"

        rows = app.db.execute(sql, **params)
        return [Product(*row) for row in rows]

    # ===========================
    # GET PRODUCT BY NAME  (NEW)
    # ===========================
    @staticmethod
    def get_by_name(name):
        """Return a product by exact name."""
        rows = app.db.execute('''
            SELECT p.id, p.name, p.price, p.available, p.description, p.image_url, p.category_id,
                   COALESCE(AVG(f.rating), 0) AS avg_rating,
                   COUNT(f.rating) AS review_count
            FROM Products p
            LEFT JOIN Feedback f
                ON f.target_type='product' AND f.target_id=p.id
            WHERE p.name = :name
            GROUP BY p.id
        ''', name=name)

        return Product(*rows[0]) if rows else None

    # ===========================
    # CREATE PRODUCT (ORIGINAL)
    # ===========================
    @staticmethod
    def create(name, price, description, image_url, category_id, available=True):
        rows = app.db.execute('''
            INSERT INTO Products(name, price, available, description, image_url, category_id)
            VALUES(:name, :price, :available, :description, :image_url, :category_id)
            RETURNING id
        ''',
        name=name,
        price=price,
        available=available,
        description=description,
        image_url=image_url,
        category_id=category_id)

        return Product.get(rows[0][0]) if rows else None

    # ===========================
    # SIMPLE CREATE (FOR SELLERS)
    # ===========================
    @staticmethod
    def create_simple(name, price, available=True):
        """
        Create a product with minimal fields for inventory system.
        Auto-fills missing description/image/category fields.
        """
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

    # ===========================
    # UPDATE PRODUCT
    # ===========================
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
