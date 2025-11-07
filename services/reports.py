
import os, csv, datetime, xml.etree.ElementTree as ET
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from .db import get_conn

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
os.makedirs(EXPORT_DIR, exist_ok=True)

def summarize_period(start_iso:str, end_iso:str):
    with get_conn() as c:
        cur = c.cursor()
        cur.execute("""SELECT p.method, SUM(p.amount - p.change)
                       FROM payments p JOIN orders o ON o.id=p.order_id
                       WHERE o.opened_at BETWEEN ? AND ? AND o.status='FECHADO'
                       GROUP BY p.method""",(start_iso,end_iso))
        by_method = {r[0]: (r[1] or 0.0) for r in cur.fetchall()}
        cur.execute("""SELECT oi.subtotal, o.service10
                       FROM order_items oi JOIN orders o ON o.id=oi.order_id
                       WHERE o.opened_at BETWEEN ? AND ? AND o.status='FECHADO' AND oi.canceled=0""",(start_iso,end_iso))
        rows = cur.fetchall()
    subtotal = sum(r[0] for r in rows)
    service_total = round(sum(r[0]*0.10 for r in rows if r[1]==1),2)
    gross = round(subtotal + service_total,2)
    return {
        "subtotal": round(subtotal,2),
        "service_total": service_total,
        "gross": gross,
        "rec_cash": round(by_method.get("DINHEIRO",0.0),2),
        "rec_credit": round(by_method.get("CREDITO",0.0),2),
        "rec_debit": round(by_method.get("DEBITO",0.0),2),
        "rec_pix": round(by_method.get("PIX",0.0),2),
        "rec_other": round(sum(v for k,v in by_method.items() if k not in ["DINHEIRO","CREDITO","DEBITO","PIX"]),2)
    }

def generate_pdf(start_iso, end_iso, summary:dict, received:dict, out_path:str):
    c = canvas.Canvas(out_path, pagesize=A4); w,h = A4; y=h-40
    def line(t): nonlocal y; c.drawString(40,y,t); y -= 18
    c.setFont("Helvetica-Bold", 14); line("Fechamento Diário - EspetaFlex PDV")
    c.setFont("Helvetica", 10); line(f"Período: {start_iso} até {end_iso}"); y -= 6
    c.setFont("Helvetica-Bold", 12); line("Resumo de Vendas"); c.setFont("Helvetica", 10)
    line(f"Subtotal: R$ {summary['subtotal']:.2f}")
    line(f"Serviço 10%: R$ {summary['service_total']:.2f}")
    line(f"Total (bruto): R$ {summary['gross']:.2f}")
    y -= 6; c.setFont("Helvetica-Bold", 12); line("Recebido por método"); c.setFont("Helvetica", 10)
    line(f"Dinheiro: R$ {summary['rec_cash']:.2f}")
    line(f"Crédito: R$ {summary['rec_credit']:.2f}")
    line(f"Débito: R$ {summary['rec_debit']:.2f}")
    line(f"PIX: R$ {summary['rec_pix']:.2f}")
    line(f"Outros: R$ {summary['rec_other']:.2f}")
    diff = (received.get('cash',0)+received.get('credit',0)+received.get('debit',0)+received.get('pix',0)+received.get('other',0)) - \
           (summary['rec_cash']+summary['rec_credit']+summary['rec_debit']+summary['rec_pix']+summary['rec_other'])
    y -= 6; c.setFont("Helvetica-Bold", 12); line(f"Diferença: R$ {diff:.2f}")
    c.showPage(); c.save(); return out_path

def generate_csv(start_iso, end_iso, summary:dict, received:dict, out_path:str):
    import csv
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Inicio","Fim","Subtotal","Servico10","Bruto",
                    "RecDinheiro","RecCredito","RecDebito","RecPIX","RecOutros",
                    "RecebDinheiro","RecebCredito","RecebDebito","RecebPIX","RecebOutros"])
        w.writerow([start_iso,end_iso,summary['subtotal'],summary['service_total'],summary['gross'],
                    summary['rec_cash'],summary['rec_credit'],summary['rec_debit'],summary['rec_pix'],summary['rec_other'],
                    received.get('cash',0),received.get('credit',0),received.get('debit',0),received.get('pix',0),received.get('other',0)])
    return out_path

def generate_xml_closure(start_iso, end_iso, summary:dict, received:dict, out_path:str):
    root = ET.Element("FechamentoDiario", attrib={"versao":"1.0"})
    ET.SubElement(root,"Periodo",attrib={"inicio":start_iso,"fim":end_iso})
    res = ET.SubElement(root,"Resumo")
    for k in ["subtotal","service_total","gross","rec_cash","rec_credit","rec_debit","rec_pix","rec_other"]:
        ET.SubElement(res,k).text = f"{summary[k]:.2f}"
    rec = ET.SubElement(root,"Recebido")
    for k,tag in [("cash","Dinheiro"),("credit","Credito"),("debit","Debito"),("pix","PIX"),("other","Outros")]:
        ET.SubElement(rec, tag).text = f"{received.get(k,0):.2f}"
    xml = ET.tostring(root, encoding="unicode")
    open(out_path,"w",encoding="utf-8").write(xml); return out_path, xml
