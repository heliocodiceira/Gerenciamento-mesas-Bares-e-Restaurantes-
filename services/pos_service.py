
import datetime
from .db import get_conn

def set_table_status(table_id:int, status:str):
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("UPDATE tables SET status=?, updated_at=? WHERE id=?", (status, datetime.datetime.now().isoformat(), table_id))
        c.commit()

def get_or_create_open_order(table_id:int, user_id:int):
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("SELECT id FROM orders WHERE table_id=? AND status='ABERTO'", (table_id,))
        r = cur.fetchone()
        if r: return r[0]
        cur.execute("INSERT INTO orders (table_id, opened_by, opened_at, status, service10) VALUES (?,?,?,?,?)",
                    (table_id, user_id, datetime.datetime.now().isoformat(), "ABERTO", 0))
        c.commit(); return cur.lastrowid

def add_item(order_id:int, item_id:int, qty:int, unit_price:float, waiter_id:int, note:str=""):
    sub = round(qty*unit_price,2)
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("""INSERT INTO order_items(order_id,item_id,qty,unit_price,subtotal,waiter_id,item_note)
                       VALUES (?,?,?,?,?,?,?)""", (order_id,item_id,qty,unit_price,sub,waiter_id,note))
        c.commit()

def items_for_order(order_id:int):
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("""SELECT oi.id, mi.code, mi.name, oi.qty, oi.unit_price, oi.subtotal
                       FROM order_items oi JOIN menu_items mi ON mi.id=oi.item_id
                       WHERE oi.order_id=? AND oi.canceled=0""",(order_id,))
        return cur.fetchall()

def toggle_service(order_id:int, enable:bool):
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("UPDATE orders SET service10=? WHERE id=?", (1 if enable else 0, order_id))
        c.commit()

def totals(order_id:int):
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("SELECT service10 FROM orders WHERE id=?", (order_id,))
        service10 = cur.fetchone()[0] == 1
        cur.execute("SELECT subtotal FROM order_items WHERE order_id=? AND canceled=0", (order_id,))
        subtotal = sum([r[0] for r in cur.fetchall()])
        serv = round(subtotal*0.10,2) if service10 else 0.0
        total = round(subtotal+serv,2)
        cur.execute("SELECT COALESCE(SUM(amount - change),0) FROM payments WHERE order_id=?", (order_id,))
        paid = cur.fetchone()[0] or 0.0
        return {"subtotal": round(subtotal,2), "service": serv, "total": total, "paid": round(paid,2), "balance": round(total-paid,2)}

def add_payment(order_id:int, method:str, amount:float, change:float=0.0):
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("INSERT INTO payments (order_id,method,amount,change,paid_at) VALUES (?,?,?,?,?)",
                    (order_id, method, amount, change, datetime.datetime.now().isoformat()))
        c.commit()

def close_order(order_id:int):
    # Ao fechar, volta a mesa para LIVRE
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("SELECT table_id FROM orders WHERE id=?", (order_id,))
        tid = cur.fetchone()[0]
        cur.execute("UPDATE orders SET status='FECHADO' WHERE id=?", (order_id,))
        cur.execute("UPDATE tables SET status='LIVRE', updated_at=? WHERE id=?", (datetime.datetime.now().isoformat(), tid))
        c.commit()

def cancel_item(order_item_id:int, manager_id:int, reason:str):
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("""UPDATE order_items SET canceled=1, canceled_by=?, cancel_reason=?, canceled_at=? WHERE id=?""",
                    (manager_id, reason or "N/D", datetime.datetime.now().isoformat(), order_item_id))
        c.commit()
