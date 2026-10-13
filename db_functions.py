
import sqlite3
import hashlib
import secrets
from pathlib import Path
from contextlib import contextmanager
from datetime import date


# ==================================================
# DATABASE CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "mk_agro.db"


def get_connection():
    connection = sqlite3.connect(str(DB_PATH), timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 30000")
    return connection


@contextmanager
def get_db():
    connection = get_connection()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def row_to_dict(row):
    return dict(row) if row is not None else None


def rows_to_dicts(rows):
    return [dict(row) for row in rows]


def initialize_database():
    with get_db() as conn:
        conn.execute("PRAGMA journal_mode = WAL")

        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS customers (
                customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT DEFAULT '',
                email TEXT DEFAULT '',
                address TEXT DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS invoices (
                invoice_id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                invoice_date TEXT NOT NULL,
                products TEXT NOT NULL DEFAULT '',
                total_bill REAL NOT NULL DEFAULT 0 CHECK(total_bill >= 0),
                payment_given REAL NOT NULL DEFAULT 0 CHECK(payment_given >= 0),
                previous_balance REAL NOT NULL DEFAULT 0,
                net_balance REAL NOT NULL DEFAULT 0,
                invoice_type TEXT NOT NULL
                    CHECK(invoice_type IN ('sale', 'payment_receipt')),
                payment_id INTEGER,
                source_invoice_id INTEGER,
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK(status IN ('active', 'void')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(customer_id)
                    REFERENCES customers(customer_id) ON DELETE RESTRICT,
                FOREIGN KEY(payment_id)
                    REFERENCES payments(payment_id) ON DELETE SET NULL,
                FOREIGN KEY(source_invoice_id)
                    REFERENCES invoices(invoice_id) ON DELETE RESTRICT
            );

            CREATE TABLE IF NOT EXISTS payments (
                payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                payment_date TEXT NOT NULL,
                amount REAL NOT NULL CHECK(amount > 0),
                source_invoice_id INTEGER,
                notes TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK(status IN ('active', 'void')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(customer_id)
                    REFERENCES customers(customer_id) ON DELETE RESTRICT,
                FOREIGN KEY(source_invoice_id)
                    REFERENCES invoices(invoice_id) ON DELETE RESTRICT
            );

            CREATE INDEX IF NOT EXISTS idx_invoices_customer
                ON invoices(customer_id);
            CREATE INDEX IF NOT EXISTS idx_invoices_date
                ON invoices(invoice_date);
            CREATE INDEX IF NOT EXISTS idx_payments_customer
                ON payments(customer_id);
            CREATE INDEX IF NOT EXISTS idx_payments_date
                ON payments(payment_date);
        """)


# ==================================================
# PASSWORD HASHING
# ==================================================

def hash_password(password):
    if not password:
        raise ValueError("Password cannot be empty.")

    salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"),
        salt.encode("utf-8"), 600000
    ).hex()

    return f"pbkdf2_sha256${salt}${hashed}"


def verify_password(password, stored_hash):
    try:
        algorithm, salt, expected_hash = stored_hash.split("$", 2)
        if algorithm != "pbkdf2_sha256":
            return False

        actual_hash = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"),
            salt.encode("utf-8"), 600000
        ).hex()

        return secrets.compare_digest(actual_hash, expected_hash)
    except (ValueError, AttributeError):
        return False


# ==================================================
# USERS
# ==================================================

def create_user(username, password):
    username = username.strip()
    if not username:
        raise ValueError("Username is required.")

    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, hash_password(password))
        )
        return cursor.lastrowid


def get_user_by_id(user_id):
    with get_connection() as conn:
        row = conn.execute("""
            SELECT user_id, username, created_at
            FROM users WHERE user_id = ?
        """, (user_id,)).fetchone()
        return row_to_dict(row)


def get_user_by_username(username):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ?",
            (username.strip(),)
        ).fetchone()
        return row_to_dict(row)


def authenticate_user(username, password):
    user = get_user_by_username(username)
    if user and verify_password(password, user["password_hash"]):
        return {
            "user_id": user["user_id"],
            "username": user["username"]
        }
    return None


def get_all_users():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT user_id, username, created_at
            FROM users ORDER BY username
        """).fetchall()
        return rows_to_dicts(rows)


def update_username(user_id, new_username):
    new_username = new_username.strip()
    if not new_username:
        raise ValueError("Username is required.")

    with get_db() as conn:
        cursor = conn.execute("""
            UPDATE users SET username = ? WHERE user_id = ?
        """, (new_username, user_id))
        return cursor.rowcount > 0


def update_password(user_id, new_password):
    with get_db() as conn:
        cursor = conn.execute("""
            UPDATE users SET password_hash = ? WHERE user_id = ?
        """, (hash_password(new_password), user_id))
        return cursor.rowcount > 0


def delete_user(user_id):
    with get_db() as conn:
        cursor = conn.execute(
            "DELETE FROM users WHERE user_id = ?", (user_id,)
        )
        return cursor.rowcount > 0


# ==================================================
# CUSTOMERS
# ==================================================

def add_customer(name, phone="", email="", address=""):
    name = name.strip()
    if not name:
        raise ValueError("Customer name is required.")

    with get_db() as conn:
        cursor = conn.execute("""
            INSERT INTO customers (name, phone, email, address)
            VALUES (?, ?, ?, ?)
        """, (name, phone.strip(), email.strip(), address.strip()))
        return cursor.lastrowid


def get_customer(customer_id):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM customers WHERE customer_id = ?",
            (customer_id,)
        ).fetchone()
        return row_to_dict(row)


def get_all_customers(search=""):
    search_term = f"%{search.strip()}%"
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM customers
            WHERE name LIKE ? OR phone LIKE ? OR email LIKE ?
            ORDER BY name COLLATE NOCASE
        """, (search_term, search_term, search_term)).fetchall()
        return rows_to_dicts(rows)


def update_customer(customer_id, name, phone="", email="", address=""):
    name = name.strip()
    if not name:
        raise ValueError("Customer name is required.")

    with get_db() as conn:
        cursor = conn.execute("""
            UPDATE customers
            SET name = ?, phone = ?, email = ?, address = ?
            WHERE customer_id = ?
        """, (name, phone.strip(), email.strip(), address.strip(),
              customer_id))
        return cursor.rowcount > 0


def delete_customer(customer_id):
    with get_db() as conn:
        cursor = conn.execute(
            "DELETE FROM customers WHERE customer_id = ?",
            (customer_id,)
        )
        return cursor.rowcount > 0


def delete_customer_with_records(customer_id):
    """
    Permanently delete a customer and all linked invoices and payments.

    Returns True if the customer was deleted, otherwise False.
    Any database error causes the transaction to roll back.
    """
    with get_db() as conn:
        customer = conn.execute(
            "SELECT customer_id FROM customers WHERE customer_id = ?",
            (customer_id,)
        ).fetchone()

        if customer is None:
            return False

        # Defer foreign-key checks until the transaction commits.
        # This handles the circular references between invoices and payments.
        conn.execute("PRAGMA defer_foreign_keys = ON")

        # Remove all invoices for this customer, including sale invoices,
        # payment receipts, and void invoices.
        conn.execute(
            "DELETE FROM invoices WHERE customer_id = ?",
            (customer_id,)
        )

        # Remove all payments for this customer, including void payments.
        conn.execute(
            "DELETE FROM payments WHERE customer_id = ?",
            (customer_id,)
        )

        # Remove the customer after the linked records.
        cursor = conn.execute(
            "DELETE FROM customers WHERE customer_id = ?",
            (customer_id,)
        )

        return cursor.rowcount == 1


# ==================================================
# BALANCE CALCULATIONS
# ==================================================

def _calculate_balance(conn, customer_id):
    sales = conn.execute("""
        SELECT COALESCE(SUM(total_bill), 0)
        FROM invoices
        WHERE customer_id = ?
          AND invoice_type = 'sale' AND status = 'active'
    """, (customer_id,)).fetchone()[0]

    payments = conn.execute("""
        SELECT COALESCE(SUM(p.amount), 0)
        FROM payments p
        WHERE p.customer_id = ? AND p.status = 'active'
          AND (
              p.source_invoice_id IS NULL
              OR EXISTS (
                  SELECT 1 FROM invoices s
                  WHERE s.invoice_id = p.source_invoice_id
                    AND s.invoice_type = 'sale'
                    AND s.status = 'active'
              )
          )
    """, (customer_id,)).fetchone()[0]

    return round(sales - payments, 2)


def get_customer_balance(customer_id):
    with get_connection() as conn:
        customer = conn.execute("""
            SELECT customer_id, name
            FROM customers WHERE customer_id = ?
        """, (customer_id,)).fetchone()

        if customer is None:
            return None

        total_sales = conn.execute("""
            SELECT COALESCE(SUM(total_bill), 0)
            FROM invoices
            WHERE customer_id = ?
              AND invoice_type = 'sale' AND status = 'active'
        """, (customer_id,)).fetchone()[0]

        total_payments = conn.execute("""
            SELECT COALESCE(SUM(p.amount), 0)
            FROM payments p
            WHERE p.customer_id = ? AND p.status = 'active'
              AND (
                  p.source_invoice_id IS NULL
                  OR EXISTS (
                      SELECT 1 FROM invoices s
                      WHERE s.invoice_id = p.source_invoice_id
                        AND s.invoice_type = 'sale'
                        AND s.status = 'active'
                  )
              )
        """, (customer_id,)).fetchone()[0]

        return {
            "customer_id": customer["customer_id"],
            "name": customer["name"],
            "total_sales": round(total_sales, 2),
            "total_payments": round(total_payments, 2),
            "outstanding_balance": round(total_sales - total_payments, 2)
        }


def get_all_customer_balances():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT c.customer_id, c.name, c.phone, c.email, c.address,
                COALESCE((
                    SELECT SUM(i.total_bill) FROM invoices i
                    WHERE i.customer_id = c.customer_id
                      AND i.invoice_type = 'sale' AND i.status = 'active'
                ), 0) AS total_sales,
                COALESCE((
                    SELECT SUM(p.amount) FROM payments p
                    WHERE p.customer_id = c.customer_id
                      AND p.status = 'active'
                      AND (
                          p.source_invoice_id IS NULL
                          OR EXISTS (
                              SELECT 1 FROM invoices s
                              WHERE s.invoice_id = p.source_invoice_id
                                AND s.invoice_type = 'sale'
                                AND s.status = 'active'
                          )
                      )
                ), 0) AS total_payments
            FROM customers c
            ORDER BY c.name COLLATE NOCASE
        """).fetchall()

        result = rows_to_dicts(rows)
        for customer in result:
            customer["outstanding_balance"] = round(
                customer["total_sales"] - customer["total_payments"], 2
            )
        return result


# ==================================================
# SALES: ONE SALE INVOICE ONLY
# ==================================================

def create_sale(customer_id, products, total_bill,
                payment_given=0, invoice_date=None):
    total_bill = round(float(total_bill), 2)
    payment_given = round(float(payment_given), 2)

    if total_bill <= 0:
        raise ValueError("Total bill must be greater than zero.")
    if payment_given < 0 or payment_given > total_bill:
        raise ValueError("Payment must be between zero and total bill.")

    invoice_date = invoice_date or date.today().isoformat()

    with get_db() as conn:
        if not conn.execute(
            "SELECT 1 FROM customers WHERE customer_id = ?",
            (customer_id,)
        ).fetchone():
            raise ValueError("Customer does not exist.")

        previous_balance = _calculate_balance(conn, customer_id)
        net_balance = round(
            previous_balance + total_bill - payment_given, 2
        )

        cursor = conn.execute("""
            INSERT INTO invoices (
                customer_id, invoice_date, products, total_bill,
                payment_given, previous_balance, net_balance,
                invoice_type, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 'sale', 'active')
        """, (customer_id, invoice_date, products, total_bill,
              payment_given, previous_balance, net_balance))

        sale_invoice_id = cursor.lastrowid
        payment_id = None

        if payment_given > 0:
            payment_cursor = conn.execute("""
                INSERT INTO payments (
                    customer_id, payment_date, amount,
                    source_invoice_id, notes, status
                )
                VALUES (?, ?, ?, ?, ?, 'active')
            """, (
                customer_id, invoice_date, payment_given,
                sale_invoice_id,
                f"Initial payment for sale #{sale_invoice_id}"
            ))
            payment_id = payment_cursor.lastrowid

        return {
            "invoice_id": sale_invoice_id,
            "payment_id": payment_id,
            "receipt_invoice_id": None,
            "previous_balance": previous_balance,
            "net_balance": net_balance
        }


# ==================================================
# PAYMENTS: LATER PAYMENTS GET ONE RECEIPT
# ==================================================

def add_payment(customer_id, amount, payment_date=None, notes=""):
    amount = round(float(amount), 2)
    if amount <= 0:
        raise ValueError("Payment must be greater than zero.")

    payment_date = payment_date or date.today().isoformat()

    with get_db() as conn:
        if not conn.execute(
            "SELECT 1 FROM customers WHERE customer_id = ?",
            (customer_id,)
        ).fetchone():
            raise ValueError("Customer does not exist.")

        previous_balance = _calculate_balance(conn, customer_id)
        net_balance = round(previous_balance - amount, 2)

        cursor = conn.execute("""
            INSERT INTO payments (
                customer_id, payment_date, amount, source_invoice_id,
                notes, status
            )
            VALUES (?, ?, ?, NULL, ?, 'active')
        """, (customer_id, payment_date, amount, notes))
        payment_id = cursor.lastrowid

        receipt = conn.execute("""
            INSERT INTO invoices (
                customer_id, invoice_date, products, total_bill,
                payment_given, previous_balance, net_balance,
                invoice_type, payment_id, status
            )
            VALUES (?, ?, ?, 0, ?, ?, ?, 'payment_receipt', ?, 'active')
        """, (
            customer_id, payment_date,
            notes or f"Payment receipt #{payment_id}",
            amount, previous_balance, net_balance, payment_id
        ))

        return {
            "payment_id": payment_id,
            "receipt_invoice_id": receipt.lastrowid,
            "previous_balance": previous_balance,
            "net_balance": net_balance
        }


def get_payment(payment_id):
    with get_connection() as conn:
        row = conn.execute("""
            SELECT p.*, c.name AS customer_name
            FROM payments p
            JOIN customers c ON c.customer_id = p.customer_id
            WHERE p.payment_id = ?
        """, (payment_id,)).fetchone()
        return row_to_dict(row)


def get_all_payments(customer_id=None, include_void=False):
    query = """
        SELECT p.*, c.name AS customer_name
        FROM payments p
        JOIN customers c ON c.customer_id = p.customer_id
        WHERE 1 = 1
    """
    params = []

    if customer_id is not None:
        query += " AND p.customer_id = ?"
        params.append(customer_id)
    if not include_void:
        query += " AND p.status = 'active'"

    query += " ORDER BY p.payment_date DESC, p.payment_id DESC"

    with get_connection() as conn:
        return rows_to_dicts(conn.execute(query, params).fetchall())


def update_payment(payment_id, amount, payment_date, notes=""):
    amount = round(float(amount), 2)
    if amount <= 0:
        raise ValueError("Payment must be greater than zero.")

    with get_db() as conn:
        payment = conn.execute("""
            SELECT * FROM payments
            WHERE payment_id = ? AND status = 'active'
        """, (payment_id,)).fetchone()

        if payment is None:
            return False

        conn.execute("""
            UPDATE payments
            SET amount = ?, payment_date = ?, notes = ?
            WHERE payment_id = ?
        """, (amount, payment_date, notes, payment_id))

        source_id = payment["source_invoice_id"]

        if source_id is not None:
            sale = conn.execute("""
                SELECT * FROM invoices
                WHERE invoice_id = ?
                  AND invoice_type = 'sale' AND status = 'active'
            """, (source_id,)).fetchone()

            if sale:
                conn.execute("""
                    UPDATE invoices
                    SET payment_given = ?, net_balance = ?
                    WHERE invoice_id = ?
                """, (
                    amount,
                    round(sale["previous_balance"] +
                          sale["total_bill"] - amount, 2),
                    source_id
                ))
        else:
            conn.execute("""
                UPDATE invoices
                SET invoice_date = ?, payment_given = ?, products = ?
                WHERE payment_id = ?
                  AND invoice_type = 'payment_receipt'
                  AND status = 'active'
            """, (
                payment_date, amount,
                notes or f"Payment receipt #{payment_id}", payment_id
            ))

            balance = _calculate_balance(conn, payment["customer_id"])
            conn.execute("""
                UPDATE invoices SET net_balance = ?
                WHERE payment_id = ?
                  AND invoice_type = 'payment_receipt'
                  AND status = 'active'
            """, (balance, payment_id))

        return True


def delete_payment(payment_id):
    with get_db() as conn:
        payment = conn.execute("""
            SELECT * FROM payments
            WHERE payment_id = ? AND status = 'active'
        """, (payment_id,)).fetchone()

        if payment is None:
            return False

        conn.execute("""
            UPDATE payments SET status = 'void'
            WHERE payment_id = ?
        """, (payment_id,))

        if payment["source_invoice_id"] is None:
            conn.execute("""
                UPDATE invoices SET status = 'void'
                WHERE payment_id = ?
                  AND invoice_type = 'payment_receipt'
            """, (payment_id,))
        else:
            sale = conn.execute("""
                SELECT * FROM invoices
                WHERE invoice_id = ?
                  AND invoice_type = 'sale' AND status = 'active'
            """, (payment["source_invoice_id"],)).fetchone()

            if sale:
                conn.execute("""
                    UPDATE invoices
                    SET payment_given = 0,
                        net_balance = previous_balance + total_bill
                    WHERE invoice_id = ?
                """, (sale["invoice_id"],))

        return True


# ==================================================
# INVOICES: READ, UPDATE, VOID
# ==================================================

def get_invoice(invoice_id):
    with get_connection() as conn:
        row = conn.execute("""
            SELECT i.*, c.name AS customer_name,
                   c.phone AS customer_phone,
                   c.email AS customer_email,
                   c.address AS customer_address
            FROM invoices i
            JOIN customers c ON c.customer_id = i.customer_id
            WHERE i.invoice_id = ?
              AND NOT (
                  i.invoice_type = 'payment_receipt'
                  AND EXISTS (
                      SELECT 1 FROM payments p
                      WHERE p.payment_id = i.payment_id
                        AND p.source_invoice_id IS NOT NULL
                  )
              )
        """, (invoice_id,)).fetchone()
        return row_to_dict(row)


def get_all_invoices(customer_id=None, invoice_type=None,
                     include_void=False):
    query = """
        SELECT i.*, c.name AS customer_name
        FROM invoices i
        JOIN customers c ON c.customer_id = i.customer_id
        WHERE NOT (
            i.invoice_type = 'payment_receipt'
            AND EXISTS (
                SELECT 1 FROM payments p
                WHERE p.payment_id = i.payment_id
                  AND p.source_invoice_id IS NOT NULL
            )
        )
    """
    params = []

    if customer_id is not None:
        query += " AND i.customer_id = ?"
        params.append(customer_id)
    if invoice_type is not None:
        query += " AND i.invoice_type = ?"
        params.append(invoice_type)
    if not include_void:
        query += " AND i.status = 'active'"

    query += " ORDER BY i.invoice_date DESC, i.invoice_id DESC"

    with get_connection() as conn:
        return rows_to_dicts(conn.execute(query, params).fetchall())


def update_invoice(invoice_id, invoice_date, products):
    with get_db() as conn:
        cursor = conn.execute("""
            UPDATE invoices
            SET invoice_date = ?, products = ?
            WHERE invoice_id = ?
              AND invoice_type = 'sale'
              AND status = 'active'
        """, (invoice_date, products, invoice_id))
        return cursor.rowcount > 0


def void_invoice(invoice_id):
    with get_db() as conn:
        sale = conn.execute("""
            SELECT * FROM invoices
            WHERE invoice_id = ?
              AND invoice_type = 'sale'
              AND status = 'active'
        """, (invoice_id,)).fetchone()

        if sale is None:
            return False

        conn.execute("""
            UPDATE invoices SET status = 'void'
            WHERE invoice_id = ?
        """, (invoice_id,))

        conn.execute("""
            UPDATE payments SET status = 'void'
            WHERE source_invoice_id = ?
        """, (invoice_id,))

        conn.execute("""
            UPDATE invoices SET status = 'void'
            WHERE invoice_type = 'payment_receipt'
              AND payment_id IN (
                  SELECT payment_id FROM payments
                  WHERE source_invoice_id = ?
              )
        """, (invoice_id,))

        return True


# ==================================================
# CUSTOMER TRANSACTION HISTORY
# ==================================================

def get_customer_transaction_history(customer_id):
    with get_connection() as conn:
        invoices = conn.execute("""
            SELECT invoice_id AS transaction_id,
                   invoice_date AS transaction_date,
                   invoice_type AS transaction_type,
                   total_bill AS amount, status
            FROM invoices WHERE customer_id = ?
        """, (customer_id,)).fetchall()

        payments = conn.execute("""
            SELECT payment_id AS transaction_id,
                   payment_date AS transaction_date,
                   'payment' AS transaction_type,
                   amount, status
            FROM payments WHERE customer_id = ?
        """, (customer_id,)).fetchall()

        history = rows_to_dicts(invoices) + rows_to_dicts(payments)
        return sorted(
            history,
            key=lambda item: (
                item["transaction_date"], item["transaction_id"]
            ),
            reverse=True
        )


# ==================================================
# DASHBOARD SUMMARY
# ==================================================

def get_dashboard_summary(start_date=None, end_date=None):
    with get_connection() as conn:
        sale_conditions = ["status = 'active'", "invoice_type = 'sale'"]
        sale_params = []

        if start_date:
            sale_conditions.append("invoice_date >= ?")
            sale_params.append(start_date)
        if end_date:
            sale_conditions.append("invoice_date <= ?")
            sale_params.append(end_date)

        sales = conn.execute(f"""
            SELECT COALESCE(SUM(total_bill), 0)
            FROM invoices WHERE {" AND ".join(sale_conditions)}
        """, sale_params).fetchone()[0]

        payment_conditions = [
            "p.status = 'active'",
            """(
                p.source_invoice_id IS NULL
                OR EXISTS (
                    SELECT 1 FROM invoices s
                    WHERE s.invoice_id = p.source_invoice_id
                      AND s.invoice_type = 'sale'
                      AND s.status = 'active'
                )
            )"""
        ]
        payment_params = []

        if start_date:
            payment_conditions.append("p.payment_date >= ?")
            payment_params.append(start_date)
        if end_date:
            payment_conditions.append("p.payment_date <= ?")
            payment_params.append(end_date)

        payments = conn.execute(f"""
            SELECT COALESCE(SUM(p.amount), 0)
            FROM payments p
            WHERE {" AND ".join(payment_conditions)}
        """, payment_params).fetchone()[0]

        customers = conn.execute(
            "SELECT COUNT(*) FROM customers"
        ).fetchone()[0]

        balance = conn.execute("""
            SELECT
                COALESCE((
                    SELECT SUM(total_bill) FROM invoices
                    WHERE invoice_type = 'sale' AND status = 'active'
                ), 0)
                -
                COALESCE((
                    SELECT SUM(p.amount) FROM payments p
                    WHERE p.status = 'active'
                      AND (
                          p.source_invoice_id IS NULL
                          OR EXISTS (
                              SELECT 1 FROM invoices s
                              WHERE s.invoice_id = p.source_invoice_id
                                AND s.invoice_type = 'sale'
                                AND s.status = 'active'
                          )
                      )
                ), 0)
        """).fetchone()[0]

        return {
            "total_sales": round(sales, 2),
            "payments_received": round(payments, 2),
            "outstanding_balance": round(balance, 2),
            "total_customers": customers
        }


# ==================================================
# INITIALIZE DATABASE
# ==================================================

if __name__ == "__main__":
    initialize_database()
    print(f"MK Agro database ready: {DB_PATH}")
