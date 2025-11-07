
import os, sqlite3, json, datetime

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DB_PATH = os.path.join(BASE_DIR, "data", "espeta.db")
SCHEMA = os.path.join(BASE_DIR, "schema.sql")
SAMPLE_MENU = os.path.join(BASE_DIR, "sample_menu.json")

def get_conn():
    return sqlite3.connect(DB_PATH)

def ensure_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with open(SCHEMA, "r", encoding="utf-8") as f:
        schema = f.read()
    with get_conn() as c:
        c.executescript(schema)
        cur = c.cursor()
        cur.execute("SELECT COUNT(*) FROM tables")
        if cur.fetchone()[0] == 0:
            now = datetime.datetime.now().isoformat()
            for i in range(1,31):
                cur.execute("INSERT INTO tables (number,status,updated_at) VALUES (?,?,?)",
                            (f"{i:02d}", "LIVRE", now))
        cur.execute("SELECT COUNT(*) FROM menu_items")
        if cur.fetchone()[0] == 0 and os.path.exists(SAMPLE_MENU):
            items = json.load(open(SAMPLE_MENU, "r", encoding="utf-8"))
            for it in items:
                cur.execute("""INSERT INTO menu_items (code,name,category,price,active,display_order)
                               VALUES (?,?,?,?,?,?)""",
                            (it["code"], it["name"], it["category"], it["price"], 1, it.get("display_order",0)))
        c.commit()
