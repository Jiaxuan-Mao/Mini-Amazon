from flask import current_app as app

class Product:
    def __init__(self, id, name, price, available):
        self.id = id
        self.name = name
        self.price = price
        self.available = available

    @staticmethod
    def get(id):
        rows = app.db.execute('''
SELECT id, name, price, available
FROM Products
WHERE id = :id
''',
                              id=id)
        return Product(*rows[0]) if rows is not None and len(rows) > 0 else None

    @staticmethod
    def get_all(available=True):
        rows = app.db.execute('''
SELECT id, name, price, available
FROM Products
WHERE available = :available
''',
                              available=available)
        return [Product(*row) for row in rows] if rows is not None else []

    @staticmethod
    def get_top_k(k):

        try:
            k = int(k)
        except (TypeError, ValueError):
            k = 5
        if k < 1:
            k = 5

        if k > 100:
            k = 100

        rows = app.db.execute('''
SELECT id, name, price, available
FROM Products
WHERE available = TRUE
ORDER BY price DESC
LIMIT :k
''',
                              k=k)
        return [Product(*row) for row in rows] if rows is not None else []

    @staticmethod
    def get_by_name(name):
        """
        Get a product by its name.
        Useful for checking if a product already exists.
        """
        rows = app.db.execute('''
SELECT id, name, price, available
FROM Products
WHERE name = :name
''',
                              name=name)
        return Product(*rows[0]) if rows is not None and len(rows) > 0 else None

    @staticmethod
    def create(name, price, available=True):
        """
        Create a new product.
        Returns the newly created Product object, or None if creation fails.
        
        Args:
            name: Product name (must be unique)
            price: Product price (must be > 0)
            available: Product availability (default True)
        
        Returns:
            Product object if successful, None otherwise
        """
        try:
            rows = app.db.execute('''
INSERT INTO Products(name, price, available)
VALUES(:name, :price, :available)
RETURNING id
''',
                                  name=name,
                                  price=price,
                                  available=available)
            id = rows[0][0]
            return Product.get(id)
        except Exception as e:
            # Likely UNIQUE constraint violation (product name already exists)
            print(f"Error creating product: {str(e)}")
            return None

    @staticmethod
    def update(id, name=None, price=None, available=None):
        """
        Update product information.
        Only updates fields that are provided (not None).
        
        Args:
            id: Product ID
            name: New product name (optional)
            price: New product price (optional)
            available: New availability status (optional)
        
        Returns:
            Updated Product object if successful, None otherwise
        """
        try:
            # Build dynamic UPDATE query based on what's provided
            updates = []
            params = {'id': id}
            
            if name is not None:
                updates.append('name = :name')
                params['name'] = name
            
            if price is not None:
                updates.append('price = :price')
                params['price'] = price
            
            if available is not None:
                updates.append('available = :available')
                params['available'] = available
            
            if not updates:
                return Product.get(id)  # Nothing to update
            
            query = f'''
UPDATE Products
SET {', '.join(updates)}
WHERE id = :id
RETURNING id
'''
            rows = app.db.execute(query, **params)
            return Product.get(rows[0][0]) if rows else None
        except Exception as e:
            print(f"Error updating product: {str(e)}")
            return None

    @staticmethod
    def name_exists(name):
        """
        Check if a product name already exists.
        Useful for validation before creating a product.
        
        Args:
            name: Product name to check
        
        Returns:
            True if name exists, False otherwise
        """
        rows = app.db.execute('''
SELECT 1
FROM Products
WHERE name = :name
''',
                              name=name)
        return len(rows) > 0 if rows is not None else False