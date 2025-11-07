
import os, datetime, tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from services.db import ensure_db, get_conn
from services.auth import ensure_seed, login, hash_pass
from services.pos_service import (set_table_status, get_or_create_open_order, add_item, items_for_order,
                                  toggle_service, totals, add_payment, close_order, cancel_item)
from services.xml_service import order_xml
from services.print_service import print_file
from services.admin_service import (
    list_users, create_user, toggle_user_active, reset_user_password,
    list_menu_items, create_menu_item, update_menu_item, delete_menu_item,
    list_tables, add_table, delete_table
)

APP_NAME = "EspetaFlex PDV"

PALETTES = {
    "dark": {"bg":"#0F172A","fg":"#E5E7EB","field":"#0b1224","muted":"#94A3B8","card":"#111827",
             "primary":"#3B82F6","success":"#22C55E","warn":"#F59E0B","danger":"#EF4444","neutral":"#334155"},
    "light":{"bg":"#F8FAFC","fg":"#0F172A","field":"#FFFFFF","muted":"#64748B","card":"#FFFFFF",
             "primary":"#2563EB","success":"#16A34A","warn":"#F59E0B","danger":"#DC2626","neutral":"#CBD5E1"},
}

def apply_palette(root:tk.Tk, name:str):
    p = PALETTES[name]
    style = ttk.Style(root)
    try: style.theme_use("clam")
    except: pass
    root.configure(bg=p["bg"])
    style.configure(".", background=p["bg"], foreground=p["fg"], fieldbackground=p["field"])
    style.configure("TFrame", background=p["bg"])
    style.configure("TLabelframe", background=p["bg"], foreground=p["fg"])
    style.configure("TLabel", background=p["bg"], foreground=p["fg"])
    style.configure("Card.TFrame", background=p["card"])
    style.configure("Treeview", background=p["field"], fieldbackground=p["field"], foreground=p["fg"])
    # Stable buttons (no color change when enabled)
    style.configure("TButton", padding=8, relief="flat", background=p["neutral"], foreground=("#0B1224" if name=="light" else p["fg"]))
    style.configure("Primary.TButton", background=p["primary"], foreground="#0B1224")
    style.configure("Success.TButton", background=p["success"], foreground="#0B1224")
    style.configure("Warn.TButton", background=p["warn"], foreground="#0B1224")
    style.configure("Danger.TButton", background=p["danger"], foreground="#FFFFFF")
    style.configure("Neutral.TButton", background=p["neutral"], foreground=("#0B1224" if name=="light" else p["fg"]))
    # Tables
    style.configure("Green.TButton", background=p["success"], foreground="#0B1224")
    style.configure("Red.TButton", background=p["danger"], foreground="#FFFFFF")

class LoginWindow(tk.Toplevel):
    def __init__(self, master, on_ok):
        super().__init__(master)
        self.title(f"{APP_NAME} - Login")
        self.transient(master); self.grab_set()
        self.on_ok = on_ok
        frm = ttk.Frame(self, padding=12); frm.pack(fill="both", expand=True)
        ttk.Label(frm, text="Usuário").grid(row=0,column=0,sticky="w"); self.e_user = ttk.Entry(frm); self.e_user.grid(row=0,column=1,sticky="we")
        ttk.Label(frm, text="Senha").grid(row=1,column=0,sticky="w"); self.e_pass = ttk.Entry(frm, show="*"); self.e_pass.grid(row=1,column=1,sticky="we")
        ttk.Button(frm, text="Entrar", style="Primary.TButton", command=self.try_login).grid(row=2,column=0,columnspan=2,sticky="we", pady=8)
        ttk.Label(frm, text="Dica: admin/admin123 | garcom/1234").grid(row=3,column=0,columnspan=2,sticky="w")
        frm.columnconfigure(1, weight=1)
    def try_login(self):
        u = login(self.e_user.get().strip(), self.e_pass.get().strip())
        if not u:
            messagebox.showwarning("Falha","Usuário ou senha inválidos."); return
        self.on_ok(u); self.destroy()

class AdminWindow(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master); self.title("Administração"); self.geometry("980x600")
        nb = ttk.Notebook(self); nb.pack(fill="both", expand=True, padx=8, pady=8)
        # Usuários
        tab = ttk.Frame(nb, style="Card.TFrame", padding=8); nb.add(tab, text="Usuários")
        cols = ("id","name","login","role","active","created_at")
        self.tv_u = ttk.Treeview(tab, columns=cols, show="headings", height=14)
        for c,w in zip(cols,(50,160,140,80,70,180)):
            self.tv_u.heading(c,text=c.upper()); self.tv_u.column(c,width=w,anchor="center")
        sb = ttk.Scrollbar(tab, orient="vertical", command=self.tv_u.yview); self.tv_u.configure(yscroll=sb.set)
        self.tv_u.pack(side="left",fill="both",expand=True); sb.pack(side="left",fill="y")
        right = ttk.Frame(tab, padding=8); right.pack(side="left",fill="y")
        self.u_name=tk.StringVar(); self.u_login=tk.StringVar(); self.u_pwd=tk.StringVar(); self.u_role=tk.StringVar(value="GARCOM")
        for lbl,var in [("Nome",self.u_name),("Login",self.u_login)]:
            ttk.Label(right,text=lbl).pack(anchor="w"); ttk.Entry(right,textvariable=var).pack(fill="x")
        ttk.Label(right,text="Senha").pack(anchor="w"); ttk.Entry(right,textvariable=self.u_pwd, show="*").pack(fill="x")
        ttk.Label(right,text="Perfil").pack(anchor="w"); ttk.Combobox(right, values=["GERENTE","GARCOM"], textvariable=self.u_role, state="readonly").pack(fill="x")
        ttk.Button(right,text="Criar",style="Primary.TButton", command=self._create_user).pack(fill="x",pady=6)
        ttk.Button(right,text="Ativar/Desativar",style="Warn.TButton", command=self._toggle_active).pack(fill="x")
        ttk.Button(right,text="Resetar Senha",style="Danger.TButton", command=self._reset_pwd).pack(fill="x", pady=4)
        self._reload_users()
        # Cardápio
        tabm = ttk.Frame(nb, style="Card.TFrame", padding=8); nb.add(tabm, text="Cardápio")
        cols = ("id","code","name","category","price","active","display_order")
        self.tv_m = ttk.Treeview(tabm, columns=cols, show="headings", height=14)
        for c,w in zip(cols,(50,90,250,150,90,70,90)):
            self.tv_m.heading(c,text=c.upper()); self.tv_m.column(c,width=w,anchor="center")
        sbm = ttk.Scrollbar(tabm, orient="vertical", command=self.tv_m.yview); self.tv_m.configure(yscroll=sbm.set)
        self.tv_m.pack(fill="both", expand=True); sbm.pack(side="left",fill="y")
        rightm = ttk.Frame(tabm, padding=8); rightm.pack(side="left",fill="y")
        self.m_code=tk.StringVar(); self.m_name=tk.StringVar(); self.m_cat=tk.StringVar()
        self.m_price=tk.DoubleVar(value=0.0); self.m_active=tk.IntVar(value=1); self.m_order=tk.IntVar(value=0)
        for lbl,var in [("Código",self.m_code),("Nome",self.m_name),("Categoria",self.m_cat)]:
            ttk.Label(rightm,text=lbl).pack(anchor="w"); ttk.Entry(rightm,textvariable=var).pack(fill="x")
        ttk.Label(rightm,text="Preço").pack(anchor="w"); ttk.Entry(rightm,textvariable=self.m_price).pack(fill="x")
        ttk.Label(rightm,text="Ordem").pack(anchor="w"); ttk.Entry(rightm,textvariable=self.m_order).pack(fill="x")
        ttk.Checkbutton(rightm,text="Ativo",variable=self.m_active).pack(anchor="w",pady=4)
        ttk.Button(rightm,text="Adicionar",style="Primary.TButton", command=self._add_menu).pack(fill="x",pady=6)
        ttk.Button(rightm,text="Atualizar Selecionado",style="Warn.TButton", command=self._upd_menu).pack(fill="x")
        ttk.Button(rightm,text="Excluir Selecionado",style="Danger.TButton", command=self._del_menu).pack(fill="x",pady=4)
        self._reload_menu()
        # Mesas (lista)
        tabt = ttk.Frame(nb, style="Card.TFrame", padding=8); nb.add(tabt, text="Mesas")
        cols = ("id","number","status","updated_at")
        self.tv_t = ttk.Treeview(tabt, columns=cols, show="headings", height=14)
        for c,w in zip(cols,(50,100,120,180)):
            self.tv_t.heading(c,text=c.upper()); self.tv_t.column(c,width=w,anchor="center")
        sbt = ttk.Scrollbar(tabt, orient="vertical", command=self.tv_t.yview); self.tv_t.configure(yscroll=sbt.set)
        self.tv_t.pack(side="left",fill="both",expand=True); sbt.pack(side="left",fill="y")
        rightt = ttk.Frame(tabt, padding=8); rightt.pack(side="left",fill="y")
        self.t_number = tk.StringVar()
        ttk.Label(rightt,text="Número (ex.: 31)").pack(anchor="w"); ttk.Entry(rightt,textvariable=self.t_number).pack(fill="x")
        ttk.Button(rightt,text="Adicionar Mesa",style="Primary.TButton", command=self._add_table).pack(fill="x",pady=6)
        ttk.Button(rightt,text="Excluir Selecionada",style="Danger.TButton", command=self._del_table).pack(fill="x")
        self._reload_tables()
    def _reload_users(self):
        for i in self.tv_u.get_children(): self.tv_u.delete(i)
        for r in list_users(): self.tv_u.insert("", "end", values=r)
    def _create_user(self):
        if not self.u_name.get() or not self.u_login.get() or not self.u_pwd.get():
            messagebox.showwarning("Atenção","Preencha nome, login e senha."); return
        create_user(self.u_name.get(), self.u_login.get(), self.u_pwd.get(), self.u_role.get())
        self._reload_users()
    def _toggle_active(self):
        sel = self.tv_u.selection()
        if not sel: return
        uid = int(self.tv_u.item(sel[0])["values"][0]); toggle_user_active(uid); self._reload_users()
    def _reset_pwd(self):
        sel = self.tv_u.selection()
        if not sel: return
        uid = int(self.tv_u.item(sel[0])["values"][0]); new = simpledialog.askstring("Nova Senha","Digite a nova senha:", show="*")
        if new: reset_user_password(uid, new); messagebox.showinfo("OK","Senha atualizada.")
    def _reload_menu(self):
        for i in self.tv_m.get_children(): self.tv_m.delete(i)
        for r in list_menu_items(): self.tv_m.insert("", "end", values=r)
    def _add_menu(self):
        create_menu_item(self.m_code.get(), self.m_name.get(), self.m_cat.get(),
                         float(self.m_price.get() or 0), int(self.m_active.get()), int(self.m_order.get()))
        self._reload_menu()
    def _upd_menu(self):
        sel = self.tv_m.selection()
        if not sel: return
        vals = self.tv_m.item(sel[0])["values"]
        update_menu_item(int(vals[0]),
            code=self.m_code.get() or vals[1],
            name=self.m_name.get() or vals[2],
            category=self.m_cat.get() or vals[3],
            price=float(self.m_price.get() or vals[4]),
            active=int(self.m_active.get()),
            display_order=int(self.m_order.get()))
        self._reload_menu()
    def _del_menu(self):
        sel = self.tv_m.selection()
        if not sel: return
        delete_menu_item(int(self.tv_m.item(sel[0])["values"][0])); self._reload_menu()
    def _reload_tables(self):
        for i in self.tv_t.get_children(): self.tv_t.delete(i)
        for r in list_tables(): self.tv_t.insert("", "end", values=r)
    def _add_table(self):
        if not self.t_number.get(): return
        add_table(self.t_number.get().zfill(2)); self._reload_tables()
    def _del_table(self):
        sel = self.tv_t.selection()
        if not sel: return
        delete_table(int(self.tv_t.item(sel[0])["values"][0])); self._reload_tables()

class DailyClosureWindow(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master); self.title("Fechamento Diário"); self.geometry("600x520")
        frm = ttk.Frame(self, padding=10); frm.pack(fill="both", expand=True)
        self.start = tk.StringVar(value=datetime.date.today().isoformat()+"T00:00:00")
        self.end = tk.StringVar(value=datetime.date.today().isoformat()+"T23:59:59")
        ttk.Label(frm, text="Início (ISO)").grid(row=0,column=0,sticky="w"); ttk.Entry(frm, textvariable=self.start).grid(row=0,column=1,sticky="we")
        ttk.Label(frm, text="Fim (ISO)").grid(row=1,column=0,sticky="w"); ttk.Entry(frm, textvariable=self.end).grid(row=1,column=1,sticky="we")
        ttk.Button(frm, text="Consolidar", style="Primary.TButton", command=self.consolidate).grid(row=2,column=0,columnspan=2,pady=6,sticky="we")
        ttk.Separator(frm).grid(row=3,column=0,columnspan=2,sticky="we",pady=6)
        self.lbl = ttk.Label(frm, text="Resumo aparecerá aqui."); self.lbl.grid(row=4,column=0,columnspan=2,sticky="w")
        ttk.Separator(frm).grid(row=5,column=0,columnspan=2,sticky="we",pady=6)
        self.e_cash=tk.DoubleVar(value=0.0); self.e_credit=tk.DoubleVar(value=0.0); self.e_debit=tk.DoubleVar(value=0.0); self.e_pix=tk.DoubleVar(value=0.0); self.e_other=tk.DoubleVar(value=0.0)
        for i,(lab,var) in enumerate([("Recebido - Dinheiro",self.e_cash),("Recebido - Crédito",self.e_credit),
                                      ("Recebido - Débito",self.e_debit),("Recebido - PIX",self.e_pix),("Recebido - Outros",self.e_other)]):
            ttk.Label(frm,text=lab).grid(row=6+i,column=0,sticky="w"); ttk.Entry(frm,textvariable=var).grid(row=6+i,column=1,sticky="we")
        ttk.Button(frm, text="Exportar PDF", style="Primary.TButton", command=self.export_pdf).grid(row=11,column=0,pady=8,sticky="we")
        ttk.Button(frm, text="Exportar CSV", style="Warn.TButton", command=self.export_csv).grid(row=11,column=1,pady=8,sticky="we")
        ttk.Button(frm, text="Gerar XML", style="Success.TButton", command=self.export_xml).grid(row=12,column=0,columnspan=2,sticky="we")
        frm.columnconfigure(1, weight=1); self.summary=None
    def consolidate(self):
        from services.reports import summarize_period
        self.summary = summarize_period(self.start.get(), self.end.get())
        txt = (f"Subtotal: R$ {self.summary['subtotal']:.2f}\n"
               f"Serviço 10%: R$ {self.summary['service_total']:.2f}\n"
               f"Bruto: R$ {self.summary['gross']:.2f}\n"
               f"Dinheiro: {self.summary['rec_cash']:.2f} | Crédito: {self.summary['rec_credit']:.2f} | "
               f"Débito: {self.summary['rec_debit']:.2f} | PIX: {self.summary['rec_pix']:.2f} | Outros: {self.summary['rec_other']:.2f}")
        self.lbl.config(text=txt)
    def _received(self):
        return dict(cash=float(self.e_cash.get() or 0), credit=float(self.e_credit.get() or 0),
                    debit=float(self.e_debit.get() or 0), pix=float(self.e_pix.get() or 0), other=float(self.e_other.get() or 0))
    def export_pdf(self):
        if not self.summary: messagebox.showwarning("Atenção","Consolide primeiro."); return
        from services.reports import generate_pdf
        out = os.path.join("exports", f"fechamento_{datetime.date.today().isoformat()}.pdf")
        generate_pdf(self.start.get(), self.end.get(), self.summary, self._received(), out)
        messagebox.showinfo("PDF", f"Gerado: {out}"); print_file(out)
    def export_csv(self):
        if not self.summary: messagebox.showwarning("Atenção","Consolide primeiro."); return
        from services.reports import generate_csv
        out = os.path.join("exports", f"fechamento_{datetime.date.today().isoformat()}.csv")
        generate_csv(self.start.get(), self.end.get(), self.summary, self._received(), out)
        messagebox.showinfo("CSV", f"Gerado: {out}"); print_file(out)
    def export_xml(self):
        if not self.summary: messagebox.showwarning("Atenção","Consolide primeiro."); return
        from services.reports import generate_xml_closure
        out = os.path.join("exports", f"fechamento_{datetime.date.today().isoformat()}.xml")
        generate_xml_closure(self.start.get(), self.end.get(), self.summary, self._received(), out)
        messagebox.showinfo("XML", f"Gerado: {out}"); print_file(out)

class App(tk.Tk):
    def __init__(self):
        super().__init__(); self.title(APP_NAME); self.geometry("1220x760")
        self.theme="dark"; apply_palette(self, self.theme)
        self.user=None; self.current_table_id=None; self.current_order_id=None
        # Top bar buttons (consistent style)
        top = ttk.Frame(self, padding=8); top.pack(side="top", fill="x")
        self.lbl_user = ttk.Label(top, text="Usuário: (não logado)"); self.lbl_user.pack(side="left")
        ttk.Button(top, text="Tema Claro/Escuro", style="Neutral.TButton", command=self.toggle_theme).pack(side="right", padx=4)
        ttk.Button(top, text="Sair", style="Danger.TButton", command=self.quit).pack(side="right", padx=4)
        self.btn_admin = ttk.Button(top, text="Administração", style="Primary.TButton", command=self.open_admin); self.btn_admin.pack(side="right", padx=4)
        self.btn_fech = ttk.Button(top, text="Fechamento Diário", style="Warn.TButton", command=self.open_daily_closure); self.btn_fech.pack(side="right", padx=4)
        ttk.Button(top, text="Login", style="Primary.TButton", command=self.open_login).pack(side="right", padx=4)
        # Body
        body = ttk.Frame(self, padding=8); body.pack(fill="both", expand=True)
        self.left = ttk.Labelframe(body, text="Mesas", padding=8, style="Card.TFrame"); self.left.pack(side="left", fill="both", expand=True, padx=(0,8))
        self.right = ttk.Labelframe(body, text="Pedido / Ações", padding=8, style="Card.TFrame"); self.right.pack(side="left", fill="both", expand=True)
        # Right controls
        self.chkServiceVar = tk.IntVar(value=0)
        self.chkService = ttk.Checkbutton(self.right, text="Aplicar 10% (opcional)", variable=self.chkServiceVar, command=self.on_toggle_service, state="disabled")
        self.chkService.pack(anchor="e", pady=(6,6))
        self.tv_items = ttk.Treeview(self.right, columns=("code","name","qty","price","sub"), show="headings", height=16)
        for c,w in zip(("code","name","qty","price","sub"),(80,240,80,90,90)):
            self.tv_items.heading(c, text=c.upper()); self.tv_items.column(c, width=w, anchor="center" if c!="name" else "w")
        self.tv_items.pack(fill="both", expand=True)
        self.lbl_totals = ttk.Label(self.right, text="Subtotal: 0,00 | Serviço: 0,00 | Pago: 0,00 | Saldo: 0,00"); self.lbl_totals.pack(anchor="e", pady=(8,4))
        btns = ttk.Frame(self.right); btns.pack(fill="x", pady=6)
        self.btn_add = ttk.Button(btns, text="Adicionar Item", style="Primary.TButton", command=self.add_item_dialog, state="disabled"); self.btn_add.pack(side="left")
        self.btn_cancel = ttk.Button(btns, text="Cancelar Item (Gerente)", style="Danger.TButton", command=self.cancel_item_dialog, state="disabled"); self.btn_cancel.pack(side="left", padx=6)
        self.btn_notes = ttk.Button(btns, text="Observações", style="Warn.TButton", command=self.notes_dialog, state="disabled"); self.btn_notes.pack(side="left", padx=6)
        self.btn_pay = ttk.Button(btns, text="Pagamento Parcial", style="Success.TButton", command=self.partial_pay_dialog, state="disabled"); self.btn_pay.pack(side="left", padx=6)
        self.btn_print = ttk.Button(btns, text="Imprimir Parcial", style="Warn.TButton", command=self.print_partial, state="disabled"); self.btn_print.pack(side="left", padx=6)
        self.btn_close = ttk.Button(btns, text="Fechar Mesa", style="Primary.TButton", command=self.close_order_flow, state="disabled"); self.btn_close.pack(side="right")
        self.reload_tables_grid(); self.update_admin_buttons()
    def update_admin_buttons(self):
        state = "normal" if (self.user and self.user["role"]=="GERENTE") else "disabled"
        self.btn_admin.configure(state=state); self.btn_fech.configure(state=state)
    def toggle_theme(self):
        self.theme = "light" if self.theme=="dark" else "dark"; apply_palette(self, self.theme); self.reload_tables_grid()
    def open_login(self):
        def on_ok(u):
            self.user = u; self.lbl_user.config(text=f"Usuário: {u['name']} ({u['role']})")
            self.update_admin_buttons()
        LoginWindow(self, on_ok)
    def open_admin(self):
        if not self.user or self.user["role"]!="GERENTE":
            messagebox.showwarning("Atenção","Acesso reservado ao gerente."); return
        AdminWindow(self)
    def open_daily_closure(self):
        if not self.user or self.user["role"]!="GERENTE":
            messagebox.showwarning("Atenção","Acesso reservado ao gerente."); return
        DailyClosureWindow(self)
    def reload_tables_grid(self):
        for w in self.left.winfo_children(): w.destroy()
        with get_conn() as c:
            cur = c.cursor(); cur.execute("SELECT id,number,status FROM tables ORDER BY number ASC"); rows = cur.fetchall()
        cols = 6
        for idx,(tid,num,st) in enumerate(rows):
            r,c = divmod(idx, cols)
            style = "Green.TButton" if st=="LIVRE" else "Red.TButton"
            b = ttk.Button(self.left, text=f"Mesa {num}\n{st}", style=style, command=lambda tid=tid: self.open_table(tid))
            b.grid(row=r, column=c, sticky="nsew", padx=4, pady=4, ipadx=6, ipady=10)
        for i in range(cols): self.left.columnconfigure(i, weight=1)
    def open_table(self, table_id:int):
        if not self.user:
            messagebox.showwarning("Atenção","Faça login primeiro."); return
        self.current_table_id = table_id
        self.current_order_id = get_or_create_open_order(table_id, self.user["id"])
        set_table_status(table_id, "OCUPADA")
        self.reload_tables_grid()
        self.enable_order(True); self.load_items()
    def enable_order(self, enabled:bool):
        state = "normal" if enabled else "disabled"
        self.chkService.configure(state=state)
        self.btn_add.configure(state=state)
        self.btn_cancel.configure(state=state if (self.user and self.user["role"]=="GERENTE") else "disabled")
        self.btn_notes.configure(state=state)
        self.btn_pay.configure(state=state)
        self.btn_print.configure(state=state)
        self.btn_close.configure(state=state)
    def load_items(self):
        rows = items_for_order(self.current_order_id)
        self.tv_items.delete(*self.tv_items.get_children())
        for r in rows:
            self.tv_items.insert("", "end", values=(r[1],r[2],r[3],f"{r[4]:.2f}",f"{r[5]:.2f}"))
        with get_conn() as c:
            cur = c.cursor(); cur.execute("SELECT service10 FROM orders WHERE id=?", (self.current_order_id,))
            self.chkServiceVar.set(1 if cur.fetchone()[0]==1 else 0)
        t = totals(self.current_order_id)
        self.lbl_totals.config(text=f"Subtotal: {t['subtotal']:.2f} | Serviço: {t['service']:.2f} | Pago: {t['paid']:.2f} | Saldo: {t['balance']:.2f}")
    def on_toggle_service(self):
        if not self.current_order_id: return
        toggle_service(self.current_order_id, bool(self.chkServiceVar.get())); self.load_items()
    def add_item_dialog(self):
        dlg = tk.Toplevel(self); dlg.title("Adicionar Item"); dlg.geometry("720x520")
        frm = ttk.Frame(dlg, padding=10); frm.pack(fill="both", expand=True)
        search = ttk.Entry(frm); search.pack(fill="x"); search.insert(0, "Buscar por nome ou código..."); search.bind("<FocusIn>", lambda e: search.delete(0,"end"))
        tv = ttk.Treeview(frm, columns=("id","code","name","price"), show="headings", height=18)
        for c,w in zip(("id","code","name","price"),(60,100,360,100)):
            tv.heading(c,text=c.upper()); tv.column(c,width=w, anchor="center" if c!="name" else "w")
        tv.pack(fill="both", expand=True, pady=8)
        with get_conn() as c:
            cur = c.cursor(); cur.execute("SELECT id,code,name,price FROM menu_items WHERE active=1 ORDER BY category,display_order,name"); data = cur.fetchall()
        def fill(q=""):
            tv.delete(*tv.get_children()); q=q.lower()
            for r in data:
                if q in r[1].lower() or q in r[2].lower():
                    tv.insert("", "end", values=r)
        fill(); search.bind("<KeyRelease>", lambda e: fill(search.get()))
        bottom = ttk.Frame(frm); bottom.pack(fill="x")
        qty = tk.IntVar(value=1); ttk.Label(bottom, text="Qtd").pack(side="left"); ttk.Entry(bottom, textvariable=qty, width=6).pack(side="left", padx=6)
        note = tk.StringVar(); e_note = ttk.Entry(bottom, textvariable=note); e_note.pack(side="left", fill="x", expand=True)
        def add_selected():
            sel = tv.selection()
            if not sel: return
            iid, code, name, price = tv.item(sel[0])["values"]
            add_item(self.current_order_id, int(iid), int(qty.get() or 1), float(price), self.user["id"], note.get())
            self.load_items(); self.reload_tables_grid(); dlg.destroy()
        ttk.Button(bottom, text="Adicionar", style="Primary.TButton", command=add_selected).pack(side="right")
    def cancel_item_dialog(self):
        sel = self.tv_items.selection()
        if not sel: return
        manager_id = self.user["id"]
        if self.user["role"] != "GERENTE":
            pwd = simpledialog.askstring("Autorização", "Senha do gerente:", show="*")
            if not pwd: return
            with get_conn() as c:
                cur = c.cursor()
                cur.execute("SELECT id FROM users WHERE role='GERENTE' AND pass_hash=?", (hash_pass(pwd),))
                m = cur.fetchone()
                if not m: messagebox.showerror("Erro","Senha de gerente inválida."); return
                manager_id = m[0]
        reason = simpledialog.askstring("Motivo", "Informe o motivo do cancelamento:") or "N/D"
        with get_conn() as c:
            cur = c.cursor(); cur.execute("SELECT id FROM order_items WHERE order_id=? AND canceled=0", (self.current_order_id,))
            ids = [r[0] for r in cur.fetchall()]
        index = self.tv_items.index(sel[0])
        if index >= len(ids): return
        cancel_item(ids[index], manager_id, reason); self.load_items()
    def notes_dialog(self):
        with get_conn() as c:
            cur = c.cursor(); cur.execute("SELECT notes FROM orders WHERE id=?", (self.current_order_id,)); r = cur.fetchone()
            current = r[0] if r and r[0] else ""
        new = simpledialog.askstring("Observações", "Digite observações para a mesa/pedido:", initialvalue=current)
        if new is None: return
        with get_conn() as c:
            cur = c.cursor(); cur.execute("UPDATE orders SET notes=? WHERE id=?", (new, self.current_order_id)); c.commit()
    def partial_pay_dialog(self):
        dlg = tk.Toplevel(self); dlg.title("Pagamento Parcial"); frm = ttk.Frame(dlg, padding=10); frm.pack(fill="both", expand=True)
        method = tk.StringVar(value="DINHEIRO"); ttk.Label(frm, text="Método").grid(row=0,column=0,sticky="w"); ttk.Combobox(frm, values=["DINHEIRO","CREDITO","DEBITO","PIX","VOUCHER","OUTRO"], textvariable=method, state="readonly").grid(row=0,column=1,sticky="we")
        amount = tk.DoubleVar(value=0.0); ttk.Label(frm, text="Valor").grid(row=1,column=0,sticky="w"); ttk.Entry(frm, textvariable=amount).grid(row=1,column=1,sticky="we")
        change = tk.DoubleVar(value=0.0); ttk.Label(frm, text="Troco").grid(row=2,column=0,sticky="w"); ttk.Entry(frm, textvariable=change).grid(row=2,column=1,sticky="we")
        ttk.Button(frm, text="Adicionar", style="Success.TButton",
                   command=lambda: (add_payment(self.current_order_id, method.get(), float(amount.get()), float(change.get())),
                                    self.load_items(), dlg.destroy())).grid(row=3,column=0,columnspan=2,sticky="we",pady=8)
        frm.columnconfigure(1, weight=1)
    def print_partial(self):
        with get_conn() as c:
            cur = c.cursor()
            cur.execute("""SELECT mi.name, oi.qty, oi.unit_price, oi.subtotal
                           FROM order_items oi JOIN menu_items mi ON mi.id=oi.item_id
                           WHERE order_id=? AND canceled=0""",(self.current_order_id,))
            rows = cur.fetchall()
        t = totals(self.current_order_id)
        lines = [f"Parcial Pedido #{self.current_order_id} - {datetime.datetime.now()}\n"]
        for name, qty, price, sub in rows:
            lines.append(f"{qty}x {name} - {price:.2f} -> {sub:.2f}")
        lines.append(f"\nSubtotal: {t['subtotal']:.2f}\nServiço 10%: {t['service']:.2f}\nTotal: {t['total']:.2f}\nPago: {t['paid']:.2f}\nSaldo: {t['balance']:.2f}")
        path = os.path.join("exports", f"parcial_{self.current_order_id}.txt"); open(path,"w",encoding="utf-8").write("\n".join(lines))
        print_file(path)
    def close_order_flow(self):
        # Gera XML e imprime automaticamente; mesa volta a LIVRE
        try:
            xml_path, xml_text, total = order_xml(self.current_order_id)
        except Exception as e:
            messagebox.showerror("Erro", f"Falha ao gerar XML: {e}"); return
        print_file(xml_path)  # impressão automática do XML
        close_order(self.current_order_id)  # libera mesa
        self.reload_tables_grid(); self.enable_order(False); self.tv_items.delete(*self.tv_items.get_children())
        self.lbl_totals.config(text="Subtotal: 0,00 | Serviço: 0,00 | Pago: 0,00 | Saldo: 0,00")

if __name__ == "__main__":
    ensure_db(); ensure_seed()
    app = App(); app.mainloop()
