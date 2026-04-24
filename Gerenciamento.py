import customtkinter as ctk
import sqlite3
import pandas as pd
from tkinter import messagebox
from customtkinter import CTkInputDialog 
from datetime import datetime

# --- 1. BANCO DE DADOS ---
def init_db():
    conn = sqlite3.connect('estoque_ti.db')
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS produtos (
        id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT, categoria TEXT, quantidade INTEGER)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT, operador TEXT, acao TEXT, item TEXT, destinatario TEXT, data_hora TEXT)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, senha TEXT, nivel TEXT)''')
    
    cursor.execute("SELECT COUNT(*) FROM usuarios")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO usuarios (username, senha, nivel) VALUES (?, ?, ?)", 
                       ('admin', 'ti123', 'Administrador'))
    conn.commit()
    conn.close()

# --- 2. CLASSE PRINCIPAL ---
class SistemaTI(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("TI Inventory Manager Pro v5.6")
        self.geometry("1150x800")
        ctk.set_appearance_mode("Dark")
        
        self.usuario_logado = ""
        self.nivel_acesso = ""
        
        init_db()
        self.tela_login()

    # --- NAVEGAÇÃO E LOGIN ---
    def tela_login(self):
        self.frame_login = ctk.CTkFrame(self)
        self.frame_login.place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(self.frame_login, text="🔒 LOGIN DE ACESSO", font=("Arial", 20, "bold")).pack(pady=20, padx=40)
        self.ent_user = ctk.CTkEntry(self.frame_login, placeholder_text="Usuário", width=250); self.ent_user.pack(pady=10)
        self.ent_pass = ctk.CTkEntry(self.frame_login, placeholder_text="Senha", show="*", width=250); self.ent_pass.pack(pady=10)
        ctk.CTkButton(self.frame_login, text="Entrar", command=self.validar_login).pack(pady=20)

    def validar_login(self):
        u, s = self.ent_user.get(), self.ent_pass.get()
        conn = sqlite3.connect('estoque_ti.db')
        cursor = conn.cursor()
        cursor.execute("SELECT username, nivel FROM usuarios WHERE username=? AND senha=?", (u, s))
        res = cursor.fetchone()
        conn.close()
        if res:
            self.usuario_logado, self.nivel_acesso = res[0], res[1]
            self.frame_login.destroy()
            self.montar_interface()
        else:
            messagebox.showerror("Erro", "Login Inválido")

    def montar_interface(self):
        self.grid_columnconfigure(1, weight=1); self.grid_rowconfigure(0, weight=1)
        self.sidebar = ctk.CTkFrame(self, width=220, corner_radius=0); self.sidebar.grid(row=0, column=0, sticky="nsew")
        ctk.CTkLabel(self.sidebar, text="📦 TI CONTROL", font=("Arial", 20, "bold")).pack(pady=30)
        
        # Botões do Menu Lateral
        ctk.CTkButton(self.sidebar, text="📊 Dashboard", fg_color="transparent", anchor="w", command=self.render_dashboard).pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(self.sidebar, text="📦 Estoque", fg_color="transparent", anchor="w", command=self.render_estoque).pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(self.sidebar, text="📜 Relatório de Saídas", fg_color="transparent", anchor="w", command=self.abrir_janela_relatorio).pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(self.sidebar, text="⚙️ Usuários", fg_color="transparent", anchor="w", command=self.render_config).pack(fill="x", padx=10, pady=5)

        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.render_dashboard()

    def limpar_tela(self):
        for widget in self.container.winfo_children(): widget.destroy()

    # --- ABA: DASHBOARD ---
    def render_dashboard(self):
        self.limpar_tela()
        ctk.CTkLabel(self.container, text=f"Operador: {self.usuario_logado}", font=("Arial", 12)).pack(anchor="e")
        ctk.CTkLabel(self.container, text="Resumo do Sistema", font=("Arial", 26, "bold")).pack(pady=10, anchor="w")
        
        conn = sqlite3.connect('estoque_ti.db')
        df = pd.read_sql_query("SELECT * FROM produtos", conn)
        total = df['quantidade'].sum() if not df.empty else 0
        baixos = df[df['quantidade'] < 5].shape[0] if not df.empty else 0
        conn.close()

        f = ctk.CTkFrame(self.container, fg_color="transparent"); f.pack(fill="x", pady=20)
        self.card(f, "Estoque Total", str(total), "#1f538d")
        self.card(f, "Itens Críticos", str(baixos), "#b30000")

    def card(self, master, tit, val, cor):
        c = ctk.CTkFrame(master, width=200, height=100, fg_color=cor); c.pack(side="left", padx=10); c.pack_propagate(False)
        ctk.CTkLabel(c, text=tit).pack(pady=5); ctk.CTkLabel(c, text=val, font=("Arial", 28, "bold")).pack()

    # --- ABA: ESTOQUE ---
    def render_estoque(self):
        self.limpar_tela()
        ctk.CTkLabel(self.container, text="Controle de Itens", font=("Arial", 26, "bold")).pack(pady=10, anchor="w")

        f_top = ctk.CTkFrame(self.container); f_top.pack(fill="x", pady=10)
        self.en_nome = ctk.CTkEntry(f_top, placeholder_text="Produto", width=250); self.en_nome.pack(side="left", padx=5, pady=10)
        self.en_qtd = ctk.CTkEntry(f_top, placeholder_text="Qtd", width=70); self.en_qtd.pack(side="left", padx=5)
        ctk.CTkButton(f_top, text="Cadastrar", fg_color="#248f24", command=self.acao_adicionar).pack(side="left", padx=5)
        ctk.CTkButton(f_top, text="💾 Exportar Excel", fg_color="#1d6f42", command=self.acao_gerar_excel).pack(side="right", padx=10)

        self.en_busca = ctk.CTkEntry(self.container, placeholder_text="🔍 Pesquisar..."); self.en_busca.pack(fill="x", pady=10)
        self.en_busca.bind("<KeyRelease>", self.atualizar_lista)

        self.txt_lista = ctk.CTkTextbox(self.container, height=350, font=("Consolas", 12)); self.txt_lista.pack(fill="both", expand=True)

        f_bot = ctk.CTkFrame(self.container, fg_color="transparent"); f_bot.pack(fill="x", pady=10)
        self.en_id = ctk.CTkEntry(f_bot, placeholder_text="ID", width=60); self.en_id.pack(side="left", padx=5)
        ctk.CTkButton(f_bot, text="📦 Baixa no Estoque", fg_color="#d97706", command=self.acao_saida).pack(side="left", padx=5)
        self.atualizar_lista()

    # --- NOVA FUNÇÃO: RELATÓRIO EM JANELA DE AUDITORIA ---
    def abrir_janela_relatorio(self):
        janela = ctk.CTkToplevel(self)
        janela.title("Auditoria de Movimentação")
        janela.geometry("950x600")
        janela.after(200, lambda: janela.focus())

        ctk.CTkLabel(janela, text="Histórico de Entregas (Quem pegou o quê)", font=("Arial", 20, "bold")).pack(pady=15)
        
        txt_auditoria = ctk.CTkTextbox(janela, width=900, height=500, font=("Consolas", 11))
        txt_auditoria.pack(padx=20, pady=10)

        header = f"{'DATA/HORA':<18} | {'QUEM PEGOU':<20} | {'PRODUTO':<25} | {'RESPONSÁVEL TI':<15}\n"
        txt_auditoria.insert("end", header + "="*85 + "\n")

        conn = sqlite3.connect('estoque_ti.db')
        cursor = conn.cursor()
        cursor.execute("SELECT data_hora, destinatario, item, operador FROM logs WHERE acao = 'SAÍDA' ORDER BY id DESC")
        
        for r in cursor.fetchall():
            linha = f"{r[0]:<18} | {r[1]:<20} | {r[2]:<25} | {r[3]:<15}\n"
            txt_auditoria.insert("end", linha)
        
        conn.close()
        txt_auditoria.configure(state="disabled")

    # --- LÓGICA DE CONFIG E BANCO ---
    def render_config(self):
        self.limpar_tela()
        if self.nivel_acesso != "Administrador":
            ctk.CTkLabel(self.container, text="Acesso negado ao Gestor de Usuários.", text_color="red").pack(pady=50)
            return
        f = ctk.CTkFrame(self.container); f.pack(pady=10, fill="x", padx=10)
        self.nu = ctk.CTkEntry(f, placeholder_text="Novo Usuário"); self.nu.pack(pady=5)
        self.ns = ctk.CTkEntry(f, placeholder_text="Senha", show="*"); self.ns.pack(pady=5)
        self.nn = ctk.CTkComboBox(f, values=["Administrador", "Técnico"]); self.nn.pack(pady=5)
        ctk.CTkButton(f, text="Salvar Usuário", command=self.acao_criar_user).pack(pady=20)

    def acao_adicionar(self):
        n, q = self.en_nome.get(), self.en_qtd.get()
        if n and q:
            conn = sqlite3.connect('estoque_ti.db'); cursor = conn.cursor()
            cursor.execute("INSERT INTO produtos (nome, categoria, quantidade) VALUES (?,'TI',?)", (n, int(q)))
            conn.commit(); conn.close()
            self.registrar_log("CADASTRO", f"{n} ({q} un)", "ESTOQUE")
            self.atualizar_lista(); self.en_nome.delete(0,'end'); self.en_qtd.delete(0,'end')

    def acao_saida(self):
        idx = self.en_id.get()
        conn = sqlite3.connect('estoque_ti.db'); cursor = conn.cursor()
        cursor.execute("SELECT nome, quantidade FROM produtos WHERE id=?", (idx,))
        res = cursor.fetchone()
        if res:
            dest = CTkInputDialog(text="Nome de quem está retirando:", title="Auditoria").get_input()
            qtd = CTkInputDialog(text=f"Quantidade (Max: {res[1]}):", title="Qtd").get_input()
            if dest and qtd and int(qtd) <= res[1]:
                cursor.execute("UPDATE produtos SET quantidade = quantidade - ? WHERE id=?", (int(qtd), idx))
                conn.commit()
                self.registrar_log("SAÍDA", f"{qtd}x {res[0]}", dest)
                self.atualizar_lista()
        conn.close()

    def registrar_log(self, acao, item, dest):
        conn = sqlite3.connect('estoque_ti.db'); cursor = conn.cursor()
        dt = datetime.now().strftime("%d/%m/%Y %H:%M")
        cursor.execute("INSERT INTO logs (operador, acao, item, destinatario, data_hora) VALUES (?,?,?,?,?)",
                       (self.usuario_logado, acao, item, dest, dt))
        conn.commit(); conn.close()

    def atualizar_lista(self, event=None):
        self.txt_lista.configure(state="normal"); self.txt_lista.delete("1.0", "end")
        conn = sqlite3.connect('estoque_ti.db'); cursor = conn.cursor()
        b = f"%{self.en_busca.get()}%"
        cursor.execute("SELECT * FROM produtos WHERE nome LIKE ?", (b,))
        for r in cursor.fetchall(): self.txt_lista.insert("end", f"ID: {r[0]} | {r[1]} - Qtd: {r[3]}\n")
        conn.close(); self.txt_lista.configure(state="disabled")

    def acao_gerar_excel(self):
        conn = sqlite3.connect('estoque_ti.db')
        df_est = pd.read_sql_query("SELECT * FROM produtos", conn)
        df_log = pd.read_sql_query("SELECT * FROM logs", conn)
        conn.close()
        fname = f"Relatorio_TI_{datetime.now().strftime('%d%m%Y_%H%M')}.xlsx"
        with pd.ExcelWriter(fname) as writer:
            df_est.to_excel(writer, sheet_name='Estoque', index=False)
            df_log.to_excel(writer, sheet_name='Logs_Auditoria', index=False)
        messagebox.showinfo("Sucesso", f"Salvo como {fname}")

    def acao_criar_user(self):
        u, s, n = self.nu.get(), self.ns.get(), self.nn.get()
        if u and s:
            conn = sqlite3.connect('estoque_ti.db'); cursor = conn.cursor()
            try:
                cursor.execute("INSERT INTO usuarios (username,senha,nivel) VALUES (?,?,?)", (u,s,n))
                conn.commit(); messagebox.showinfo("OK", "Usuário Criado")
            except: messagebox.showerror("Erro", "Usuário já existe")
            conn.close()

if __name__ == "__main__":
    app = SistemaTI()
    app.mainloop()