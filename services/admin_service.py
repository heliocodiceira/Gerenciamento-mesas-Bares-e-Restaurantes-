
import datetime
from .db import get_conn
from .auth import hash_pass

def list_users():
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("SELECT id,name,login,role,active,created_at FROM users ORDER BY id ASC")
        return cur.fetchall()

def create_user(name, login, password, role):
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("INSERT INTO users (name,login,pass_hash,role,active,created_at) VALUES (?,?,?,?,?,?)",
                    (name, login, hash_pass(password), role, 1, datetime.datetime.now().isoformat()))
        c.commit()

def toggle_user_active(user_id:int):
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("SELECT active FROM users WHERE id=?", (user_id,))
        a = cur.fetchone()[0]
        cur.execute("UPDATE users SET active=? WHERE id=?", (0 if a==1 else 1, user_id))
        c.commit()

def reset_user_password(user_id:int, new_pwd:str):
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("UPDATE users SET pass_hash=? WHERE id=?", (hash_pass(new_pwd), user_id))
        c.commit()

def list_menu_items():
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("""SELECT id,code,name,category,price,active,display_order
                       FROM menu_items ORDER BY category,display_order,name""")
        return cur.fetchall()

def create_menu_item(code,name,category,price,active=1,display_order=0):
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("""INSERT INTO menu_items (code,name,category,price,active,display_order)
                       VALUES (?,?,?,?,?,?)""", (code,name,category,price,active,display_order))
        c.commit()

def update_menu_item(item_id:int, **fields):
    if not fields: return
    sets = ", ".join([f"{k}=?" for k in fields.keys()])
    params = list(fields.values()) + [item_id]
    with get_conn() as c:
        cur = c.cursor()
        cur.execute(f"UPDATE menu_items SET {sets} WHERE id=?", params)
        c.commit()

def delete_menu_item(item_id:int):
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("DELETE FROM menu_items WHERE id=?", (item_id,))
        c.commit()

def list_tables():
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("SELECT id,number,status,updated_at FROM tables ORDER BY number ASC")
        return cur.fetchall()

def add_table(number:str):
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("INSERT INTO tables (number,status,updated_at) VALUES (?,?,?)",
                    (number, "LIVRE", datetime.datetime.now().isoformat()))
        c.commit()

def delete_table(table_id:int):
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("DELETE FROM tables WHERE id=?", (table_id,))
        c.commit()
