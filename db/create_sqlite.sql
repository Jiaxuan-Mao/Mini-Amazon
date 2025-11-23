-- SQLite compatible schema
-- Converted from PostgreSQL create.sql

CREATE TABLE users (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    email      TEXT UNIQUE NOT NULL,
    password   TEXT NOT NULL,
    firstname  TEXT NOT NULL,
    lastname   TEXT NOT NULL
);

CREATE TABLE Products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    price REAL NOT NULL,
    available INTEGER DEFAULT 1  -- SQLite uses INTEGER for boolean (0/1)
);

CREATE TABLE Purchases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uid INTEGER NOT NULL REFERENCES Users(id),
    pid INTEGER NOT NULL REFERENCES Products(id),
    time_purchased DATETIME NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE Inventory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    seller_id INTEGER NOT NULL REFERENCES Users(id),
    product_id INTEGER NOT NULL REFERENCES Products(id),
    quantity INTEGER NOT NULL CHECK (quantity >= 0),
    price REAL NOT NULL CHECK (price > 0),
    created_at DATETIME NOT NULL DEFAULT (datetime('now')),
    updated_at DATETIME NOT NULL DEFAULT (datetime('now')),
    UNIQUE(seller_id, product_id)
);

CREATE TABLE Carts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    buyer_id INTEGER NOT NULL REFERENCES Users(id),
    product_id INTEGER NOT NULL REFERENCES Products(id),
    inventory_id INTEGER NOT NULL REFERENCES Inventory(id),
    qty INTEGER NOT NULL CHECK (qty > 0),
    is_saved_for_later INTEGER NOT NULL DEFAULT 0,  -- 0 = false, 1 = true
    created_at DATETIME NOT NULL DEFAULT (datetime('now')),
    updated_at DATETIME NOT NULL DEFAULT (datetime('now')),
    UNIQUE (buyer_id, inventory_id)
);

-- Temporary table to show product name
CREATE TABLE Carts_Load (
    buyer_id INTEGER NOT NULL,
    product_name TEXT NOT NULL,
    inventory_id INTEGER NOT NULL,
    qty INTEGER NOT NULL,
    is_saved_for_later INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL
);

CREATE TABLE feedback (
    fid           INTEGER PRIMARY KEY AUTOINCREMENT,
    uid           INTEGER NOT NULL REFERENCES users(id),
    target_type   TEXT NOT NULL
                   CHECK (target_type IN ('product', 'seller')),
    target_id     INTEGER NOT NULL,
    rating        INTEGER NOT NULL
                   CHECK (rating BETWEEN 1 AND 5),
    comment       TEXT,
    time_posted   DATETIME NOT NULL
                   DEFAULT (datetime('now')),
    time_updated  DATETIME NOT NULL
                   DEFAULT (datetime('now')),
    UNIQUE (uid, target_type, target_id)
);

CREATE TABLE feedback_votes (
    uid        INTEGER NOT NULL REFERENCES Users(id),
    fid        INTEGER NOT NULL REFERENCES Feedback(fid) ON DELETE CASCADE,
    value      INTEGER NOT NULL CHECK (value IN (1)),
    time_voted DATETIME NOT NULL
               DEFAULT (datetime('now')),
    PRIMARY KEY (uid, fid)
);

