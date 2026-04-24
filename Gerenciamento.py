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
    # Tabela de Produtos
    cursor.execute('''CREATE TABLE IF NOT EXISTS produtos (
        id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT, categoria TEXT, quantidade INTEGER)''')
    # Tabela de Logs
    cursor.execute('''CREATE TABLE IF NOT EXISTS logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT, operador TEXT, acao TEXT, item TEXT, destinatario TEXT, data_hora TEXT)''')
    # Tabela de Usuários
    cursor.execute('''CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, senha TEXT, nivel TEXT)''')
    
    # Criar admin padrão se não houver usuários
    cursor.execute("SELECT COUNT(*) FROM usuarios")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO usuarios (username, senha, nivel) VALUES (?, ?, ?)", 
                       ('admin', 'ti123', 'Administrador'))
    
    conn.commit()
    conn.close()

# --- 2. CLASSE PRINCIPAL DO SISTEMA ---
class SistemaTI(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("TI Inventory Manager Pro v5.0")
        self.geometry("1100x750")
        ctk.set_appearance_mode("Dark")
        
        self.usuario_logado = ""
        self.nivel_acesso = ""
        
        init_db()
        self.tela_login()

    # --- TELA DE LOGIN ---
    def tela_login(self):
        self.frame_login = ctk.CTkFrame(self)
        self.frame_login.place(relx=0.5, rely=0.5, anchor="center")
        
        ctk.CTkLabel(self.frame_login, text="🔒 ACESSO RESTRITO", font=("Arial", 20, "bold")).pack(pady=20, padx=40)
        
        self.ent_user = ctk.CTkEntry(self.frame_login, placeholder_text="Usuário", width=250)
        self.ent_user.pack(pady=10)
        
        self.ent_pass = ctk.CTkEntry(self.frame_login, placeholder_text="Senha", show="*", width=250)
        self.ent_pass.pack(pady=10)
        
        ctk.CTkButton(self.frame_login, text="Entrar", command=self.validar_login).pack(pady=20)

    def validar_login(self):
        u, s = self.ent_user.get(), self.ent_pass.get()
        conn = sqlite3.connect('estoque_ti.db')
        cursor = conn.cursor()
        cursor.execute("SELECT username, nivel FROM usuarios WHERE username=? AND senha=?", (u, s))
        res = cursor.fetchone()
        conn.close()

        if res:
            self.usuario_logado = res[0]
            self.nivel_acesso = res[1]
            self.frame_login.destroy()
            self.montar_interface_principal()
        else:
            messagebox.showerror("Erro", "Credenciais Inválidas!")

    # --- INTERFACE PRINCIPAL (MENU LATERAL) ---
    def montar_interface_principal(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Menu Lateral
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        
        ctk.CTkLabel(self.sidebar, text="TI CONTROL", font=("Arial", 22, "bold")).pack(pady=30)
        
        buttons = [("📊 Dashboard", self.render_dashboard), 
                   ("📦 Estoque", self.render_estoque), 
                   ("⚙️ Configurações", self.render_config)]
        
        for text, cmd in buttons:
            ctk.CTkButton(self.sidebar, text=text, fg_color="transparent", anchor="w", command=cmd).pack(fill="x", padx=10, pady=5)

        # Containers
        self.main_container = ctk.CTkFrame(self, fg_color="transparent")
        self.main_container.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        
        self.render_dashboard()

    def limpar_tela(self):
        for widget in self.main_container.winfo_children():
            widget.destroy()

    # --- ABA 1: DASHBOARD ---
    def render_dashboard(self):
        self.limpar_tela()
        ctk.CTkLabel(self.main_container, text=f"Bem-vindo, {self.usuario_logado}", font=("Arial", 14, "italic")).pack(anchor="e")
        ctk.CTkLabel(self.main_container, text="Painel de Indicadores", font=("Arial", 26, "bold")).pack(pady=10, anchor="w")

        conn = sqlite3.connect('estoque_ti.db')
        df = pd.read_sql_query("SELECT * FROM produtos", conn)
        total = df['quantidade'].sum() if not df.empty else 0
        baixos = df[df['quantidade'] < 5].shape[0]
        conn.close()

        f_cards = ctk.CTkFrame(self.main_container, fg_color="transparent")
        f_cards.pack(fill="x", pady=20)

        self.criar_card(f_cards, "Total Itens", str(total), "#1f538d")
        self.criar_card(f_cards, "Alertas Críticos", str(baixos), "#b30000")

    def criar_card(self, master, titulo, valor, cor):
        card = ctk.CTkFrame(master, width=250, height=120, fg_color=cor)
        card.pack(side="left", padx=10)
        card.pack_propagate(False)
        ctk.CTkLabel(card, text=titulo, font=("Arial", 14)).pack(pady=10)
        ctk.CTkLabel(card, text=valor, font=("Arial", 32, "bold")).pack()

    # --- ABA 2: ESTOQUE (COM FUNÇÕES INTEGRADAS) ---
    def render_estoque(self):
        self.limpar_tela()
        ctk.CTkLabel(self.main_container, text="Gestão de Inventário", font=("Arial", 26, "bold")).pack(pady=10, anchor="w")

        # Cadastro rápido
        f_add = ctk.CTkFrame(self.main_container)
        f_add.pack(fill="x", pady=10, padx=5)
        self.en_nome = ctk.CTkEntry(f_add, placeholder_text="Item", width=200)
        self.en_nome.pack(side="left", padx=5, pady=10)
        self.en_qtd = ctk.CTkEntry(f_add, placeholder_text="Qtd", width=70)
        self.en_qtd.pack(side="left", padx=5)
        ctk.CTkButton(f_add, text="Cadastrar", width=100, command=self.acao_cadastrar).pack(side="left", padx=5)
        ctk.CTkButton(f_add, text="📊 Excel", fg_color="#1d6f42", width=100, command=self.acao_excel).pack(side="right", padx=10)

        # Busca e Lista
        self.en_busca = ctk.CTkEntry(self.main_container, placeholder_text="🔍 Pesquisar...")
        self.en_busca.pack(fill="x", pady=10)
        self.en_busca.bind("<KeyRelease>", self.atualizar_lista)

        self.lista = ctk.CTkTextbox(self.main_container, height=350, font=("Consolas", 12))
        self.lista.pack(fill="both", expand=True)

        # Rodapé Ações
        f_bot = ctk.CTkFrame(self.main_container, fg_color="transparent")
        f_bot.pack(fill="x", pady=10)
        self.en_id = ctk.CTkEntry(f_bot, placeholder_text="ID", width=60)
        self.en_id.pack(side="left", padx=5)
        ctk.CTkButton(f_bot, text="Registrar Saída/Entrega", fg_color="#d97706", command=self.acao_saida).pack(side="left", padx=5)

        self.atualizar_lista()

    # --- ABA 3: CONFIGURAÇÕES (GESTÃO DE USUÁRIOS) ---
    def render_config(self):
        self.limpar_tela()
        ctk.CTkLabel(self.main_container, text="Configurações e Usuários", font=("Arial", 26, "bold")).pack(pady=10, anchor="w")

        if self.nivel_acesso != "Administrador":
            ctk.CTkLabel(self.main_container, text="Acesso negado: Apenas administradores podem gerenciar usuários.", text_color="red").pack(pady=20)
            return

        f_user = ctk.CTkFrame(self.main_container)
        f_user.pack(pady=10, fill="x", padx=10)
        
        ctk.CTkLabel(f_user, text="Adicionar Novo Operador", font=("Arial", 14, "bold")).pack(pady=10)
        self.new_u = ctk.CTkEntry(f_user, placeholder_text="Nome de Usuário", width=300); self.new_u.pack(pady=5)
        self.new_s = ctk.CTkEntry(f_user, placeholder_text="Senha", show="*", width=300); self.new_s.pack(pady=5)
        self.new_n = ctk.CTkComboBox(f_user, values=["Administrador", "Técnico"], width=300); self.new_n.pack(pady=5)
        
        ctk.CTkButton(f_user, text="Criar Conta", command=self.acao_criar_usuario).pack(pady=20)

    # --- AÇÕES DE BANCO DE DADOS ---
    def acao_cadastrar(self):
        n, q = self.en_nome.get(), self.en_qtd.get()
        if n and q:
            conn = sqlite3.connect('estoque_ti.db')
            cursor = conn.cursor()
            cursor.execute("INSERT INTO produtos (nome, categoria, quantidade) VALUES (?, 'Geral', ?)", (n, int(q)))
            conn.commit()
            self.registrar_log("CADASTRO", f"{n} ({q} un)", "ALMOXARIFADO")
            conn.close()
            self.atualizar_lista()
            messagebox.showinfo("Sucesso", "Item cadastrado!")

    def acao_saida(self):
        id_i = self.en_id.get()
        if not id_i: return
        
        conn = sqlite3.connect('estoque_ti.db')
        cursor = conn.cursor()
        cursor.execute("SELECT nome, quantidade FROM produtos WHERE id=?", (id_i,))
        res = cursor.fetchone()
        
        if res:
            dest = CTkInputDialog(text="Para quem está entregando?", title="Saída").get_input()
            qtd = CTkInputDialog(text=f"Qtd (Estoque: {res[1]}):", title="Qtd").get_input()
            if dest and qtd and int(qtd) <= res[1]:
                cursor.execute("UPDATE produtos SET quantidade = quantidade - ? WHERE id=?", (int(qtd), id_i))
                conn.commit()
                self.registrar_log("SAÍDA", f"{qtd}x {res[0]}", dest)
                self.atualizar_lista()
                messagebox.showinfo("OK", "Saída registrada!")
        conn.close()

    def acao_criar_usuario(self):
        u, s, n = self.new_u.get(), self.new_s.get(), self.new_n.get()
        if u and s:
            try:
                conn = sqlite3.connect('estoque_ti.db')
                cursor = conn.cursor()
                cursor.execute("INSERT INTO usuarios (username, senha, nivel) VALUES (?,?,?)", (u, s, n))
                conn.commit()
                conn.close()
                messagebox.showinfo("Sucesso", f"Usuário {u} criado!")
            except:
                messagebox.showerror("Erro", "Usuário já existe!")

    def registrar_log(self, acao, item, dest):
        conn = sqlite3.connect('estoque_ti.db')
        cursor = conn.cursor()
        dt = datetime.now().strftime("%d/%m/%Y %H:%M")
        cursor.execute("INSERT INTO logs (operador, acao, item, destinatario, data_hora) VALUES (?,?,?,?,?)",
                       (self.usuario_logado, acao, item, dest, dt))
        conn.commit()
        conn.close()

    def atualizar_lista(self, event=None):
        self.lista.configure(state="normal"); self.lista.delete("1.0", "end")
        conn = sqlite3.connect('estoque_ti.db')
        cursor = conn.cursor()
        busca = f"%{self.en_busca.get()}%"
        cursor.execute("SELECT * FROM produtos WHERE nome LIKE ?", (busca,))
        for r in cursor.fetchall():
            self.lista.insert("end", f"ID: {r[0]} | {r[1]} - Qtd: {r[3]}\n")
        conn.close(); self.lista.configure(state="disabled")

    def acao_excel(self):
        conn = sqlite3.connect('estoque_ti.db')
        df = pd.read_sql_query("SELECT * FROM produtos", conn)
        df.to_excel(f"relatorio_{datetime.now().strftime('%d%m%Y')}.xlsx", index=False)
        conn.close()
        messagebox.showinfo("Excel", "Relatório Gerado!")

if __name__ == "__main__":
    app = SistemaTI()
    app.mainloop()