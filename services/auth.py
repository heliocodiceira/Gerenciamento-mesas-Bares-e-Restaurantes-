
import hashlib, datetime
from .db import get_conn, ensure_db

def hash_pass(p:str)->str:
    return hashlib.sha256(p.encode("utf-8")).hexdigest()

def ensure_seed():
    ensure_db()
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("SELECT COUNT(*) FROM users")
        if cur.fetchone()[0] == 0:
            now = datetime.datetime.now().isoformat()
            cur.execute("INSERT INTO users (name,login,pass_hash,role,active,created_at) VALUES (?,?,?,?,?,?)",
                        ("Administrador","admin",hash_pass("admin123"),"GERENTE",1,now))
            cur.execute("INSERT INTO users (name,login,pass_hash,role,active,created_at) VALUES (?,?,?,?,?,?)",
                        ("Garçom","garcom",hash_pass("1234"),"GARCOM",1,now))
            c.commit()

def login(user:str, pwd:str):
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("SELECT id,name,role,active,pass_hash FROM users WHERE login=?", (user,))
        r = cur.fetchone()
        if not r: return None
        uid,name,role,active,ph = r
        if not active: return None
        if ph != hash_pass(pwd): return None
        return {"id":uid,"name":name,"role":role}
