import sqlite3
from datetime import datetime

DB_FILE = "finance.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            type TEXT NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def add_transaction(user_id, t_type, category, amount):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO transactions (user_id, type, category, amount, timestamp)
        VALUES (?, ?, ?, ?, ?)
    ''', (user_id, t_type, category, amount, datetime.now()))
    conn.commit()
    conn.close()

def get_monthly_summary(user_id, year, month):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Format month to be 2 digits
    month_str = f"{month:02d}"
    
    cursor.execute('''
        SELECT type, SUM(amount) FROM transactions
        WHERE user_id = ? AND strftime('%Y', timestamp) = ? AND strftime('%m', timestamp) = ?
        GROUP BY type
    ''', (user_id, str(year), month_str))
    
    results = cursor.fetchall()
    conn.close()
    
    summary = {"income": 0.0, "expense": 0.0}
    for t_type, total in results:
        if t_type == "income":
            summary["income"] = total
        elif t_type == "expense":
            summary["expense"] = total
            
    return summary

def get_monthly_details(user_id, year, month):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    month_str = f"{month:02d}"
    
    cursor.execute('''
        SELECT type, category, SUM(amount) FROM transactions
        WHERE user_id = ? AND strftime('%Y', timestamp) = ? AND strftime('%m', timestamp) = ?
        GROUP BY type, category
    ''', (user_id, str(year), month_str))
    
    results = cursor.fetchall()
    conn.close()
    
    details = {"income": [], "expense": []}
    for t_type, category, total in results:
        if t_type == "income":
            details["income"].append((category, total))
        elif t_type == "expense":
            details["expense"].append((category, total))
            
    return details
