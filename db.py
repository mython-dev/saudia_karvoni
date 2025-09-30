import sqlite3

DB_FILE = "bot.db"

# === Инициализация БД ===
def init_db():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    # Таблица заказов с полем status
    cur.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        username TEXT,
        full_name TEXT,
        items TEXT,
        total INTEGER,
        address TEXT,
        phone TEXT,
        comment TEXT,
        payment TEXT,
        status TEXT DEFAULT 'new',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    # Таблица пользователей
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        last_address TEXT
    )
    """)
    conn.commit()
    conn.close()


# === Сохранение заказа ===
def add_order(user_id: int, username: str, full_name: str, items: str, total: int,
              address: str, phone: str, comment: str, payment: str):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO orders(user_id, username, full_name, items, total, address, phone, comment, payment, status)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'new')
    """, (user_id, username, full_name, items, total, address, phone, comment, payment))
    order_id = cur.lastrowid  # Получаем id нового заказа
    conn.commit()
    conn.close()
    return order_id  # возвращаем id для дальнейшей отправки в админку


# === Работа с адресом пользователя ===
def save_user_address(user_id: int, address: str):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO users(user_id, last_address)
    VALUES (?, ?)
    ON CONFLICT(user_id) DO UPDATE SET last_address=excluded.last_address
    """, (user_id, address))
    conn.commit()
    conn.close()


def get_user_address(user_id: int) -> str:
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("SELECT last_address FROM users WHERE user_id=?", (user_id,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def get_orders(user_id: int):
    """
    Возвращает список заказов пользователя user_id.
    Каждый заказ — словарь с ключами: id, items, total, address, phone, comment, payment, status, created_at
    """
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
    SELECT id, items, total, address, phone, comment, payment, status, created_at
    FROM orders
    WHERE user_id=?
    ORDER BY created_at DESC
    """, (user_id,))
    rows = cur.fetchall()
    conn.close()
    
    orders = []
    for row in rows:
        orders.append({
            "id": row[0],
            "items": row[1],
            "total": row[2],
            "address": row[3],
            "phone": row[4],
            "comment": row[5],
            "payment": row[6],
            "status": row[7],
            "created_at": row[8],
        })
    return orders


# === Работа со статусом заказа ===
def get_order(order_id: int):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
    SELECT id, user_id, items, total, address, phone, comment, payment, status, created_at
    FROM orders
    WHERE id=?
    """, (order_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    return {
        "id": row[0],
        "user_id": row[1],
        "items": row[2],
        "total": row[3],
        "address": row[4],
        "phone": row[5],
        "comment": row[6],
        "payment": row[7],
        "status": row[8],
        "created_at": row[9],
    }


def update_order_status(order_id: int, new_status: str):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("UPDATE orders SET status=? WHERE id=?", (new_status, order_id))
    conn.commit()
    conn.close()
