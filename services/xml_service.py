
import os, xml.etree.ElementTree as ET, hashlib
from .db import get_conn

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
os.makedirs(EXPORT_DIR, exist_ok=True)

def _hash(txt:str)->str:
    return "SHA256:" + hashlib.sha256(txt.encode("utf-8")).hexdigest()

def order_xml(order_id:int):
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("""SELECT o.id, t.number, o.opened_at, o.notes, o.service10, u.id, u.name
                       FROM orders o JOIN tables t ON t.id=o.table_id JOIN users u ON u.id=o.opened_by
                       WHERE o.id=?""",(order_id,))
        oid, tnum, opened, notes, service10, uid, uname = cur.fetchone()
        cur.execute("""SELECT mi.code, mi.name, oi.qty, oi.unit_price, oi.subtotal
                       FROM order_items oi JOIN menu_items mi ON mi.id=oi.item_id
                       WHERE oi.order_id=? AND oi.canceled=0""",(order_id,))
        items = cur.fetchall()
        cur.execute("SELECT method, amount, change, paid_at FROM payments WHERE order_id=?", (order_id,))
        pays = cur.fetchall()
        subtotal = sum(i[4] for i in items)
        serv = round(subtotal*0.10,2) if service10==1 else 0.0
        total = round(subtotal+serv,2)

        root = ET.Element("EspetaFlexPDV", attrib={"versao":"1.0"})
        ped = ET.SubElement(root, "Pedido", attrib={"id": f"ORD-{opened[:10].replace('-','')}-{order_id:06d}", "mesa": str(tnum), "dataHora": opened})
        ET.SubElement(ped, "Garcom", attrib={"id": str(uid), "nome": uname})
        its = ET.SubElement(ped, "Itens")
        for code,name,qty,unit,sub in items:
            ET.SubElement(its, "Item", attrib={"codigo": code, "nome": name, "qtd": str(qty), "preco": f"{unit:.2f}", "subtotal": f"{sub:.2f}"})
        ET.SubElement(ped, "Servico", attrib={"percentual": "10" if service10==1 else "0", "valor": f"{serv:.2f}"})
        ET.SubElement(ped, "Totais", attrib={"subtotal": f"{subtotal:.2f}", "totalComServico": f"{total:.2f}"})
        pag = ET.SubElement(ped, "Pagamentos")
        for m,a,ch,dt in pays:
            ET.SubElement(pag, "Pagamento", attrib={"metodo": m, "valor": f"{a:.2f}", "troco": f"{ch:.2f}", "dataHora": dt})
        if notes:
            ET.SubElement(ped, "Observacoes").text = notes
        xml = ET.tostring(root, encoding="unicode")
        ET.SubElement(ped, "Assinatura", attrib={"hash": _hash(xml)})
        xml_final = ET.tostring(root, encoding="unicode")
        path = os.path.join(EXPORT_DIR, f"pedido_{order_id:06d}.xml")
        open(path, "w", encoding="utf-8").write(xml_final)
        return path, xml_final, total
