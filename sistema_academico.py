import streamlit as st
import sqlite3
import hashlib
import os
import pandas as pd

# -------------------------------------------------
# CONFIGURAÇÃO INICIAL
# -------------------------------------------------
st.set_page_config(page_title="Sistema Acadêmico Verde", page_icon="", layout="centered")

# CSS verde (tema personalizado)
st.markdown("""
    <style>
        .stApp { background-color: #eaf7ea; }
        h1, h2, h3, h4 { color: #2e7d32 !important; }
        div.stButton > button:first-child {
            background-color: #388e3c;
            color: white;
            border-radius: 10px;
            border: none;
            padding: 0.6em 1.2em;
        }
        div.stButton > button:hover {
            background-color: #2e7d32;
            color: #dcedc8;
        }
        section[data-testid="stSidebar"] { background-color: #c8e6c9; }
        p, label, span { color: #1b5e20 !important; }
    </style>
""", unsafe_allow_html=True)

st.title("🌿 Sistema Acadêmico Colaborativo Sustentável")
st.write("Gerencie turmas, alunos e atividades de forma *digital e ecológica*!")

# -------------------------------------------------
# PASTA PARA ARQUIVOS
# -------------------------------------------------
UPLOAD_DIR = "uploads"
if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

# -------------------------------------------------
# BANCO DE DADOS
# -------------------------------------------------
conn = sqlite3.connect("sistema_academico.db", check_same_thread=False)
cursor = conn.cursor()

# tabelas principais (mantive as suas)
cursor.execute("""
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    usuario TEXT UNIQUE NOT NULL,
    senha TEXT NOT NULL,
    tipo TEXT NOT NULL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS turmas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL
)
""")

# nova tabela para vínculo aluno <-> turma
cursor.execute("""
CREATE TABLE IF NOT EXISTS alunos_turmas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    aluno_id INTEGER,
    turma_id INTEGER,
    FOREIGN KEY (aluno_id) REFERENCES usuarios(id),
    FOREIGN KEY (turma_id) REFERENCES turmas(id),
    UNIQUE(aluno_id, turma_id)
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS atividades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo TEXT NOT NULL,
    descricao TEXT,
    turma_id INTEGER,
    arquivo TEXT,
    FOREIGN KEY (turma_id) REFERENCES turmas(id)
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS notas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    aluno_id INTEGER,
    atividade_id INTEGER,
    nota REAL,
    FOREIGN KEY (aluno_id) REFERENCES usuarios(id),
    FOREIGN KEY (atividade_id) REFERENCES atividades(id)
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS respostas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    aluno_id INTEGER,
    atividade_id INTEGER,
    arquivo TEXT,
    FOREIGN KEY (aluno_id) REFERENCES usuarios(id),
    FOREIGN KEY (atividade_id) REFERENCES atividades(id)
)
""")

# diário e presenças já usados antes (mantive)
cursor.execute("""
CREATE TABLE IF NOT EXISTS diario (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    data TEXT NOT NULL,
    turma_id INTEGER,
    conteudo TEXT,
    FOREIGN KEY (turma_id) REFERENCES turmas(id)
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS presencas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    diario_id INTEGER,
    aluno_id INTEGER,
    presente INTEGER,
    FOREIGN KEY (diario_id) REFERENCES diario(id),
    FOREIGN KEY (aluno_id) REFERENCES usuarios(id)
)
""")

conn.commit()

# -------------------------------------------------
# FUNÇÕES
# -------------------------------------------------
def hash_senha(senha):
    return hashlib.sha256(senha.encode()).hexdigest()

def cadastrar_usuario(nome, usuario, senha, tipo):
    try:
        usuario = usuario.lower().strip()
        cursor.execute("INSERT INTO usuarios (nome, usuario, senha, tipo) VALUES (?, ?, ?, ?)",
                       (nome, usuario, hash_senha(senha), tipo))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False

def listar_usuarios():
    cursor.execute("SELECT id, nome, usuario, tipo FROM usuarios")
    return cursor.fetchall()

def listar_alunos():
    cursor.execute("SELECT id, nome FROM usuarios WHERE tipo='aluno'")
    return cursor.fetchall()

def excluir_usuario(user_id):
    cursor.execute("DELETE FROM usuarios WHERE id = ?", (user_id,))
    conn.commit()

def validar_login(usuario, senha):
    usuario = usuario.lower().strip()
    cursor.execute("SELECT * FROM usuarios WHERE usuario = ? AND senha = ?", (usuario, hash_senha(senha)))
    return cursor.fetchone()

def listar_turmas():
    cursor.execute("SELECT * FROM turmas")
    return cursor.fetchall()

def adicionar_turma(nome):
    cursor.execute("INSERT INTO turmas (nome) VALUES (?)", (nome,))
    conn.commit()

def adicionar_atividade(titulo, descricao, turma_id, arquivo=None):
    cursor.execute("INSERT INTO atividades (titulo, descricao, turma_id, arquivo) VALUES (?, ?, ?, ?)",
                   (titulo, descricao, turma_id, arquivo))
    conn.commit()

def listar_atividades_por_turma(turma_id):
    cursor.execute("SELECT id, titulo, descricao, arquivo FROM atividades WHERE turma_id = ?", (turma_id,))
    return cursor.fetchall()

def registrar_nota(aluno_id, atividade_id, nota):
    cursor.execute("INSERT INTO notas (aluno_id, atividade_id, nota) VALUES (?, ?, ?)",
                   (aluno_id, atividade_id, nota))
    conn.commit()

def calcular_media(aluno_id):
    cursor.execute("SELECT AVG(nota) FROM notas WHERE aluno_id = ?", (aluno_id,))
    media = cursor.fetchone()[0]
    return media if media else 0

def salvar_arquivo(uploaded_file):
    caminho = os.path.join(UPLOAD_DIR, uploaded_file.name)
    with open(caminho, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return caminho

def enviar_resposta(aluno_id, atividade_id, arquivo):
    caminho = salvar_arquivo(arquivo)
    cursor.execute("INSERT INTO respostas (aluno_id, atividade_id, arquivo) VALUES (?, ?, ?)",
                   (aluno_id, atividade_id, caminho))
    conn.commit()

def verificar_envio(aluno_id, atividade_id):
    cursor.execute("SELECT arquivo FROM respostas WHERE aluno_id = ? AND atividade_id = ?", (aluno_id, atividade_id))
    return cursor.fetchone()

# ---- novas funções para vínculo e consultas por turma ----
def vincular_aluno_turma(aluno_id, turma_id):
    try:
        cursor.execute("INSERT INTO alunos_turmas (aluno_id, turma_id) VALUES (?, ?)", (aluno_id, turma_id))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False

def turma_do_aluno(aluno_id):
    cursor.execute("SELECT t.id, t.nome FROM turmas t JOIN alunos_turmas at ON t.id = at.turma_id WHERE at.aluno_id = ?", (aluno_id,))
    return cursor.fetchone()  # retorna (id, nome) ou None

def alunos_da_turma(turma_id):
    cursor.execute("""
        SELECT u.id, u.nome FROM alunos_turmas at
        JOIN usuarios u ON at.aluno_id = u.id
        WHERE at.turma_id = ?
    """, (turma_id,))
    return cursor.fetchall()  # lista de (id, nome)

# -------------------------------------------------
# LOGIN E CADASTRO
# -------------------------------------------------
menu = st.sidebar.selectbox("📋 Menu", ["Login", "Cadastrar Novo Usuário"])

if menu == "Cadastrar Novo Usuário":
    st.subheader("👤 Criar uma nova conta")
    nome = st.text_input("Nome completo:", key="cad_nome")
    usuario = st.text_input("Usuário (sem espaços):", key="cad_usuario")
    senha = st.text_input("Senha:", type="password", key="cad_senha")
    tipo = st.selectbox("Tipo de usuário:", ["aluno", "professor", "admin"], key="cad_tipo")

    if st.button("Cadastrar", key="btn_cadastrar_principal"):
        if nome and usuario and senha:
            if cadastrar_usuario(nome, usuario, senha, tipo):
                st.success("✅ Usuário cadastrado com sucesso!")
            else:
                st.warning("⚠ Esse usuário já existe.")
        else:
            st.error("Por favor, preencha todos os campos!")

elif menu == "Login":
    st.subheader(" Acesso ao Sistema")
    usuario = st.text_input("Usuário:", key="login_usuario")
    senha = st.text_input("Senha:", type="password", key="login_senha")

    if st.button("Entrar", key="btn_login"):
        user = validar_login(usuario, senha)
        if user:
            st.session_state["usuario"] = user
            st.session_state["logado"] = True
            st.success(f"Bem-vindo(a), {user[1]}!")
        else:
            st.error("Usuário ou senha incorretos.")

# -------------------------------------------------
# ÁREA INTERNA
# -------------------------------------------------
if "logado" in st.session_state and st.session_state["logado"]:
    usuario = st.session_state["usuario"]
    tipo = usuario[4]

    st.sidebar.markdown("---")
    st.sidebar.write(f" Logado como: *{usuario[1]} ({tipo})*")

    # ---------------- ADMIN ----------------
    if tipo == "admin":
        st.header("⚙ Painel do Administrador")
        acao = st.selectbox("Escolha uma ação:", ["Gerenciar Usuários", "Gerenciar Turmas", "Vincular Aluno a Turma", "Relatórios"])

        if acao == "Gerenciar Usuários":
            st.subheader("👥 Gerenciar Usuários")

            with st.expander("➕ Cadastrar novo usuário"):
                nome_n = st.text_input("Nome do novo usuário:", key="adm_nome")
                novo_user = st.text_input("Nome de login:", key="adm_usuario")
                senha_n = st.text_input("Senha:", type="password", key="adm_senha")
                tipo_novo = st.selectbox("Tipo de usuário:", ["aluno", "professor", "admin"], key="adm_tipo")
                if st.button("Cadastrar Usuário", key="adm_btn_cadastrar"):
                    if cadastrar_usuario(nome_n, novo_user, senha_n, tipo_novo):
                        st.success("Usuário adicionado com sucesso!")
                    else:
                        st.warning("Usuário já existe.")

            st.markdown("---")
            st.subheader("📋 Lista de Usuários")
            usuarios = listar_usuarios()
            if usuarios:
                for u in usuarios:
                    col1, col2, col3, col4 = st.columns([3, 2, 2, 1])
                    col1.write(f"👤 *{u[1]}* ({u[2]})")
                    col2.write(f"🧩 Tipo: {u[3]}")
                    if col4.button("Excluir", key=f"del_user_{u[0]}"):
                        excluir_usuario(u[0])
                        st.success(f"Usuário '{u[1]}' excluído com sucesso!")
                        st.experimental_rerun()
            else:
                st.info("Nenhum usuário cadastrado ainda.")

        elif acao == "Gerenciar Turmas":
            st.subheader("📚 Gerenciar Turmas")
            nome_turma = st.text_input("Nome da nova turma:", key="adm_nome_turma")
            if st.button("Adicionar Turma", key="adm_add_turma"):
                if nome_turma:
                    adicionar_turma(nome_turma)
                    st.success("Turma cadastrada com sucesso!")
                else:
                    st.error("Digite o nome da turma.")
            st.write("📚 Turmas cadastradas:")
            for turma in listar_turmas():
                st.write(f"- {turma[1]} (ID: {turma[0]})")

        elif acao == "Vincular Aluno a Turma":
            st.subheader(" Vincular aluno a turma")
            alunos = listar_alunos()
            turmas = listar_turmas()
            if alunos and turmas:
                aluno_sel = st.selectbox("Selecione o aluno:", alunos, format_func=lambda x: x[1], key="adm_sel_aluno")
                turma_sel = st.selectbox("Selecione a turma:", turmas, format_func=lambda x: x[1], key="adm_sel_turma")
                if st.button("Vincular", key="adm_vincular"):
                    ok = vincular_aluno_turma(aluno_sel[0], turma_sel[0])
                    if ok:
                        st.success(f"✅ {aluno_sel[1]} vinculado(a) à turma {turma_sel[1]} com sucesso!")
                    else:
                        st.warning("Esse vínculo já existe.")
            else:
                st.info("Cadastre alunos e turmas primeiro.")

            st.markdown("---")
            st.subheader("👥 Alunos por turma")
            for t in listar_turmas():
                alunos_t = alunos_da_turma(t[0])
                lista_nomes = ", ".join([a[1] for a in alunos_t]) if alunos_t else "Nenhum aluno"
                st.write(f"{t[1]}:** {lista_nomes}")

        elif acao == "Relatórios":
            st.subheader(" Relatórios de Notas e Presenças")
            # notas
            df_notas = pd.read_sql_query("""
                SELECT n.id, u.nome AS aluno, a.titulo AS atividade, n.nota
                FROM notas n
                JOIN usuarios u ON n.aluno_id = u.id
                JOIN atividades a ON n.atividade_id = a.id
            """, conn)
            if not df_notas.empty:
                st.write("📘 Notas registradas:")
                st.dataframe(df_notas)
                st.download_button("Baixar notas (CSV)", df_notas.to_csv(index=False).encode(), "relatorio_notas.csv")
            else:
                st.info("Nenhuma nota registrada ainda.")

            # presenças
            df_pres = pd.read_sql_query("""
                SELECT p.id, u.nome AS aluno, d.data AS data_aula, p.presente
                FROM presencas p
                JOIN usuarios u ON p.aluno_id = u.id
                JOIN diario d ON p.diario_id = d.id
            """, conn)
            if not df_pres.empty:
                df_pres["presente"] = df_pres["presente"].apply(lambda x: "Sim" if x == 1 else "Não")
                st.write(" Presenças registradas:")
                st.dataframe(df_pres)
                st.download_button("Baixar presenças (CSV)", df_pres.to_csv(index=False).encode(), "relatorio_presencas.csv")
            else:
                st.info("Nenhuma presença registrada ainda.")

    # ---------------- PROFESSOR ----------------
    elif tipo == "professor":
        st.header("👨 Painel do Professor")
        acao = st.selectbox(
            "Escolha uma ação:",
            ["Cadastrar Atividade", "Lançar Notas (por turma)", "Ver Envios de Alunos", "📘 Registrar Aula / Diário Eletrônico"]
        )

        if acao == "Cadastrar Atividade":
            st.subheader("Cadastrar nova atividade")
            titulo = st.text_input("Título:", key="prof_titulo")
            descricao = st.text_area("Descrição:", key="prof_descricao")
            turmas = listar_turmas()
            if turmas:
                turma_escolhida = st.selectbox("Turma:", turmas, format_func=lambda x: x[1], key="prof_turma")
                arquivo = st.file_uploader("Arquivo (opcional)", key="prof_arquivo")
                if st.button("Salvar Atividade", key="prof_salvar_atividade"):
                    arquivo_path = salvar_arquivo(arquivo) if arquivo else None
                    adicionar_atividade(titulo, descricao, turma_escolhida[0], arquivo_path)
                    st.success("Atividade salva com sucesso!")
            else:
                st.warning("Nenhuma turma cadastrada ainda.")

        elif acao == "Lançar Notas (por turma)":
            st.subheader("Lançar nota por turma")
            turmas = listar_turmas()
            if not turmas:
                st.warning("Cadastre turmas antes.")
            else:
                turma_sel = st.selectbox("Escolha a turma:", turmas, format_func=lambda x: x[1], key="prof_sel_turma")
                alunos_t = alunos_da_turma(turma_sel[0])
                cursor.execute("SELECT id, titulo FROM atividades WHERE turma_id = ?", (turma_sel[0],))
                atividades = cursor.fetchall()
                if alunos_t and atividades:
                    aluno_escolhido = st.selectbox("Aluno:", alunos_t, format_func=lambda x: x[1], key="prof_sel_aluno")
                    atividade_escolhida = st.selectbox("Atividade:", atividades, format_func=lambda x: x[1], key="prof_sel_atividade")
                    nota = st.number_input("Nota:", 0.0, 10.0, step=0.5, key="prof_nota")
                    if st.button("Salvar Nota", key="prof_salvar_nota"):
                        registrar_nota(aluno_escolhido[0], atividade_escolhida[0], nota)
                        st.success("Nota registrada com sucesso!")
                else:
                    st.info("Cadastre atividades para esta turma e vincule alunos a ela.")

        elif acao == "Ver Envios de Alunos":
            st.subheader(" Envios Recebidos")
            cursor.execute("""
                SELECT u.nome, a.titulo, r.arquivo 
                FROM respostas r
                JOIN usuarios u ON r.aluno_id = u.id
                JOIN atividades a ON r.atividade_id = a.id
                ORDER BY r.id DESC
            """)
            respostas = cursor.fetchall()
            if respostas:
                for nome, atividade, arquivo in respostas:
                    st.write(f" *{atividade}* — enviado por *{nome}*")
                    if arquivo and os.path.exists(arquivo):
                        st.download_button(f"Baixar envio - {nome}", open(arquivo, "rb"), file_name=os.path.basename(arquivo), key=f"down_{arquivo}")
                    else:
                        st.write("Arquivo não encontrado.")
            else:
                st.info("Nenhum envio recebido ainda.")

        # diário / presenças
        elif acao == " Registrar Aula / Diário Eletrônico":
            st.header(" Registro de Aulas e Presenças")

            turmas = listar_turmas()
            if not turmas:
                st.warning("Nenhuma turma cadastrada ainda.")
            else:
                turma_escolhida = st.selectbox("Selecione a turma:", turmas, format_func=lambda x: x[1], key="diario_turma")
                data_aula = st.date_input("Data da aula:", key="diario_data")
                conteudo = st.text_area("Conteúdo da aula:", key="diario_conteudo")
                alunos_t = alunos_da_turma(turma_escolhida[0])

                if alunos_t:
                    st.markdown("### ✅ Marcar presenças")
                    presencas = {}
                    for aluno in alunos_t:
                        presencas[aluno[0]] = st.checkbox(f"{aluno[1]}", key=f"pres_{aluno[0]}")
                    if st.button("Salvar Registro", key="diario_salvar"):
                        cursor.execute(
                            "INSERT INTO diario (data, turma_id, conteudo) VALUES (?, ?, ?)",
                            (str(data_aula), turma_escolhida[0], conteudo)
                        )
                        diario_id = cursor.lastrowid
                        for aluno_id, presente in presencas.items():
                            cursor.execute(
                                "INSERT INTO presencas (diario_id, aluno_id, presente) VALUES (?, ?, ?)",
                                (diario_id, aluno_id, 1 if presente else 0)
                            )
                        conn.commit()
                        st.success("Registro de aula salvo com sucesso!")
                else:
                    st.info("Nenhum aluno vinculado a esta turma para marcar presença.")

            st.markdown("---")
            st.subheader(" Aulas registradas recentemente:")
            cursor.execute("""
                SELECT d.id, d.data, t.nome, d.conteudo 
                FROM diario d
                JOIN turmas t ON d.turma_id = t.id
                ORDER BY d.id DESC LIMIT 10
            """)
            registros = cursor.fetchall()
            if registros:
                for rid, data, turma, conteudo in registros:
                    st.write(f"🗓 *{data}* — Turma: {turma}")
                    st.caption(conteudo)
            else:
                st.info("Nenhuma aula registrada ainda.")

    # ---------------- ALUNO ----------------
    elif tipo == "aluno":
        st.header(" Painel do Aluno")

        # encontra turma do aluno
        t = turma_do_aluno(usuario[0])
        if t:
            st.write(f"👩‍🏫 Turma: *{t[1]}*")
            media = calcular_media(usuario[0])
            st.write(f" Sua média atual: *{media:.2f}*")
            if media >= 7:
                st.success("✅ Parabéns! Você está aprovado!")
            elif media > 0:
                st.warning("⚠ Sua média está abaixo de 7. Continue se esforçando!")
            else:
                st.info("Nenhuma nota lançada ainda.")

            st.markdown("---")
            st.subheader("📚 Atividades disponíveis na sua turma:")
            atividades = listar_atividades_por_turma(t[0])
            if atividades:
                for a in atividades:
                    st.write(f"### {a[1]}")
                    st.write(a[2] if a[2] else "")
                    if a[3] and os.path.exists(a[3]):
                        st.download_button("Baixar atividade", open(a[3], "rb"), file_name=os.path.basename(a[3]), key=f"down_act_{a[0]}")
                    enviado = verificar_envio(usuario[0], a[0])
                    if enviado:
                        st.success("✅ Você já enviou esta atividade.")
                        if enviado[0] and os.path.exists(enviado[0]):
                            st.download_button("Ver seu envio", open(enviado[0], "rb"), file_name=os.path.basename(enviado[0]), key=f"down_env_{a[0]}")
                    else:
                        arquivo_envio = st.file_uploader(f"📤 Enviar resposta para '{a[1]}'", key=f"envio_{a[0]}")
                        if arquivo_envio and st.button(f"Enviar {a[1]}", key=f"btn_enviar_{a[0]}"):
                            enviar_resposta(usuario[0], a[0], arquivo_envio)
                            st.success("Envio realizado com sucesso!")
            else:
                st.info("Nenhuma atividade disponível para sua turma no momento.")
        else:
            st.info("Você ainda não está vinculado(a) a nenhuma turma. Peça ao administrador para vinculá-lo(a).")