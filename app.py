# -*- coding: utf-8 -*-
"""
PSI - Sistema simples para consultório de psicologia
Flask + SQLite | roda local em http://127.0.0.1:5000
"""
import os
import sqlite3
import threading
import webbrowser
from datetime import date, datetime, timedelta
from threading import Timer
from urllib.parse import quote

from flask import (Flask, flash, g, redirect, render_template, request,
                   url_for)

from validacao import Validador, digitos

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "dados", "psi.db")
BACKUP_DIR = os.path.join(BASE_DIR, "backups")
MAX_BACKUPS = 30

app = Flask(__name__)
app.secret_key = "psi-local-troque-se-quiser"
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024  # 1 MB por envio de formulário

# (rótulo, cor, ícone)
STATUS = {
    "agendada": ("Agendada", "#4a6fa5", "clock"),
    "realizada": ("Realizada", "#2f7d62", "check"),
    "faltou": ("Faltou", "#b7791f", "alert"),
    "cancelada": ("Cancelada", "#9b4d4d", "x"),
}
FORMAS_PGTO = ["Pix", "Dinheiro", "Cartão débito", "Cartão crédito", "Transferência", "Convênio"]
CAT_SAIDA = ["Aluguel", "Supervisão", "Material", "Impostos", "Marketing", "Cursos", "Outros"]
CAT_ENTRADA = ["Consulta", "Avaliação", "Palestra", "Outros"]
# paleta sóbria (tons dessaturados) para identificar pacientes
CORES = ["#4a6fa5", "#2f7d62", "#6b5b95", "#b7791f", "#2c7a7b", "#7b6a58",
         "#56708f", "#8c5a5a", "#5b7f3a", "#475569", "#3f6e8c", "#7a5c7a"]
MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
DIAS = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]
DURACOES = [30, 40, 45, 50, 60, 90, 120]
REPETICOES = [0, 3, 7, 11, 15, 23]

SCHEMA = """
CREATE TABLE IF NOT EXISTS pacientes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL CHECK (length(trim(nome)) >= 3),
    nascimento TEXT,
    cpf TEXT,
    telefone TEXT,
    email TEXT,
    endereco TEXT,
    contato_emergencia TEXT,
    valor_sessao REAL DEFAULT 0 CHECK (valor_sessao >= 0),
    queixa TEXT,
    observacoes TEXT,
    ativo INTEGER DEFAULT 1,
    cor TEXT,
    criado_em TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS consultas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    paciente_id INTEGER NOT NULL REFERENCES pacientes(id) ON DELETE CASCADE,
    data TEXT NOT NULL,
    hora TEXT,
    duracao INTEGER DEFAULT 50,
    status TEXT DEFAULT 'agendada',
    valor REAL DEFAULT 0 CHECK (valor >= 0),
    pago INTEGER DEFAULT 0,
    forma_pagamento TEXT,
    anotacoes TEXT,
    criado_em TEXT DEFAULT (datetime('now','localtime'))
);
CREATE INDEX IF NOT EXISTS ix_consultas_data ON consultas(data);
CREATE INDEX IF NOT EXISTS ix_consultas_pac ON consultas(paciente_id);
CREATE TABLE IF NOT EXISTS medicacoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    paciente_id INTEGER NOT NULL REFERENCES pacientes(id) ON DELETE CASCADE,
    nome TEXT NOT NULL CHECK (length(trim(nome)) >= 2),
    dosagem TEXT,
    frequencia TEXT,
    prescritor TEXT,
    inicio TEXT,
    fim TEXT,
    ativo INTEGER DEFAULT 1,
    obs TEXT
);
CREATE TABLE IF NOT EXISTS caixa (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    data TEXT NOT NULL,
    tipo TEXT NOT NULL CHECK (tipo IN ('entrada','saida')),
    categoria TEXT,
    descricao TEXT,
    valor REAL NOT NULL CHECK (valor > 0),
    forma TEXT,
    consulta_id INTEGER UNIQUE REFERENCES consultas(id) ON DELETE CASCADE,
    criado_em TEXT DEFAULT (datetime('now','localtime'))
);
CREATE INDEX IF NOT EXISTS ix_caixa_data ON caixa(data);
"""
TABELAS = ["caixa", "medicacoes", "consultas", "pacientes"]


# ---------------------------------------------------------------- banco
def get_db():
    if "db" not in g:
        situacao = garantir_banco()
        if situacao == "criado":
            flash("Banco de dados não encontrado — um banco novo e vazio foi criado em dados\\psi.db. "
                  "Se precisar dos dados antigos, restaure um arquivo da pasta backups.", "aviso")
        elif situacao and situacao.startswith("corrompido:"):
            flash(f"O banco de dados estava danificado e foi substituído por um novo e vazio. "
                  f"O arquivo antigo foi preservado como dados\\{situacao.split(':', 1)[1]}. "
                  "Restaure um backup em Configurações se necessário.", "erro")
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def q(sql, args=(), one=False):
    rows = get_db().execute(sql, args).fetchall()
    return (rows[0] if rows else None) if one else rows


def exe(sql, args=()):
    db = get_db()
    cur = db.execute(sql, args)
    db.commit()
    return cur.lastrowid


_lock_banco = threading.Lock()


def _tabelas_existentes(con):
    return {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def garantir_banco():
    """Garante que dados/psi.db existe, é um SQLite válido e tem todas as tabelas.

    Chamada a cada nova conexão (custo desprezível: um stat + uma consulta ao sqlite_master).
    Retorna None (estava ok), "criado" (arquivo ausente/vazio -> criado do zero),
    "reparado" (faltavam tabelas -> recriadas) ou "corrompido:<nome>" (arquivo inválido foi
    renomeado e um banco novo foi criado).
    """
    with _lock_banco:
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        novo = not os.path.isfile(DB_PATH) or os.path.getsize(DB_PATH) == 0
        situacao = "criado" if novo else None
        try:
            con = sqlite3.connect(DB_PATH)
            try:
                faltando = set(TABELAS) - _tabelas_existentes(con)
                if faltando:
                    con.executescript(SCHEMA)
                    con.commit()
                    situacao = situacao or "reparado"
            finally:
                con.close()
        except sqlite3.DatabaseError:
            # arquivo existe mas não é um banco SQLite válido: preserva e recria
            nome = f"psi_corrompido_{datetime.now():%Y%m%d_%H%M%S}.db"
            os.replace(DB_PATH, os.path.join(os.path.dirname(DB_PATH), nome))
            con = sqlite3.connect(DB_PATH)
            con.executescript(SCHEMA)
            con.commit()
            con.close()
            situacao = f"corrompido:{nome}"
        return situacao


def init_db():
    """Criação/atualização do schema na inicialização (CREATE IF NOT EXISTS é idempotente)."""
    situacao = garantir_banco()
    con = sqlite3.connect(DB_PATH)
    con.executescript(SCHEMA)  # garante também índices novos em bancos antigos
    con.commit()
    con.close()
    return situacao


def backup_db(prefixo="psi"):
    """Cópia consistente do banco (API nativa do SQLite); mantém os últimos MAX_BACKUPS automáticos."""
    if not os.path.exists(DB_PATH):
        return None
    os.makedirs(BACKUP_DIR, exist_ok=True)
    nome = f"{prefixo}_{datetime.now():%Y%m%d_%H%M%S}.db"
    n = 1
    while os.path.exists(os.path.join(BACKUP_DIR, nome)):
        n += 1
        nome = f"{prefixo}_{datetime.now():%Y%m%d_%H%M%S}_{n}.db"
    src, dst = sqlite3.connect(DB_PATH), sqlite3.connect(os.path.join(BACKUP_DIR, nome))
    src.backup(dst)
    dst.close()
    src.close()
    auto = sorted(f for f in os.listdir(BACKUP_DIR) if f.startswith("psi_") and f.endswith(".db"))
    for velho in auto[:-MAX_BACKUPS]:
        os.remove(os.path.join(BACKUP_DIR, velho))
    return nome


def sync_caixa(consulta_id):
    """Mantém o lançamento de caixa coerente com o pagamento da consulta."""
    c = q("""SELECT c.*, p.nome FROM consultas c JOIN pacientes p ON p.id=c.paciente_id
             WHERE c.id=?""", (consulta_id,), one=True)
    if not c:
        return
    if c["pago"] and c["valor"] > 0 and c["status"] != "cancelada":
        desc = f"Sessão - {c['nome']}"
        if q("SELECT id FROM caixa WHERE consulta_id=?", (consulta_id,), one=True):
            exe("UPDATE caixa SET data=?, valor=?, forma=?, descricao=? WHERE consulta_id=?",
                (c["data"], c["valor"], c["forma_pagamento"], desc, consulta_id))
        else:
            exe("""INSERT INTO caixa (data,tipo,categoria,descricao,valor,forma,consulta_id)
                   VALUES (?, 'entrada', 'Consulta', ?, ?, ?, ?)""",
                (c["data"], desc, c["valor"], c["forma_pagamento"], consulta_id))
    else:
        exe("DELETE FROM caixa WHERE consulta_id=?", (consulta_id,))


# ---------------------------------------------------------------- filtros
@app.template_filter("brl")
def brl(v):
    s = f"{(v or 0):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {s}"


@app.template_filter("moeda_input")
def moeda_input(v):
    if v is None or v == "":
        return ""
    if isinstance(v, (int, float)):
        return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") if v else ""
    return v


@app.template_filter("dt")
def dt(s):
    if not s:
        return "—"
    try:
        return datetime.strptime(str(s)[:10], "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return s


@app.template_filter("idade")
def idade(s):
    try:
        n = datetime.strptime(s, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return ""
    h = date.today()
    return h.year - n.year - ((h.month, h.day) < (n.month, n.day))


@app.template_filter("iniciais")
def iniciais(nome):
    partes = [p for p in (nome or "?").split() if p.lower() not in ("da", "de", "do", "das", "dos", "e")]
    partes = partes or ["?"]
    return (partes[0][0] + (partes[-1][0] if len(partes) > 1 else "")).upper()


@app.template_filter("whatsapp")
def whatsapp(tel, msg=""):
    """Link wa.me (abre o WhatsApp Web/Desktop). Retorna '' se o número não for válido."""
    d = digitos(tel)
    if len(d) not in (10, 11):
        return ""
    url = f"https://wa.me/55{d}"
    return url + (f"?text={quote(msg)}" if msg else "")


@app.template_filter("primeiro_nome")
def primeiro_nome(nome):
    return (nome or "").split(" ")[0]


@app.context_processor
def globais():
    return dict(STATUS=STATUS, FORMAS_PGTO=FORMAS_PGTO, hoje=date.today().isoformat(),
                CAT_SAIDA=CAT_SAIDA, CAT_ENTRADA=CAT_ENTRADA, DIAS=DIAS, MESES=MESES,
                DURACOES=DURACOES, REPETICOES=REPETICOES)


def mes_range(ano, mes):
    return date(ano, mes, 1).isoformat(), date(ano + (mes == 12), mes % 12 + 1, 1).isoformat()


def form_dict(extra=None):
    d = {k: v for k, v in request.form.items()}
    d.update(extra or {})
    return d


def avisar_erros(v):
    flash(f"Não foi possível salvar: corrija {len(v.erros)} campo(s) destacado(s) em vermelho.", "erro")


# ---------------------------------------------------------------- dashboard
@app.route("/")
def dashboard():
    hoje = date.today()
    ini, fim = mes_range(hoje.year, hoje.month)
    kpi = {
        "ativos": q("SELECT COUNT(*) n FROM pacientes WHERE ativo=1", one=True)["n"],
        "sessoes_mes": q("SELECT COUNT(*) n FROM consultas WHERE status='realizada' AND data>=? AND data<?",
                         (ini, fim), one=True)["n"],
        "receita_mes": q("SELECT COALESCE(SUM(valor),0) v FROM caixa WHERE tipo='entrada' AND data>=? AND data<?",
                         (ini, fim), one=True)["v"],
        "despesa_mes": q("SELECT COALESCE(SUM(valor),0) v FROM caixa WHERE tipo='saida' AND data>=? AND data<?",
                         (ini, fim), one=True)["v"],
        "a_receber": q("SELECT COALESCE(SUM(valor),0) v FROM consultas WHERE status='realizada' AND pago=0",
                       one=True)["v"],
    }
    hoje_lista = q("""SELECT c.*, p.nome, p.cor, p.telefone FROM consultas c
                      JOIN pacientes p ON p.id=c.paciente_id
                      WHERE c.data=? ORDER BY c.hora""", (hoje.isoformat(),))
    proximas = q("""SELECT c.*, p.nome, p.cor, p.telefone FROM consultas c JOIN pacientes p ON p.id=c.paciente_id
                    WHERE c.data>? AND c.status='agendada' ORDER BY c.data, c.hora LIMIT 8""",
                 (hoje.isoformat(),))
    aniversariantes = q("""SELECT id, nome, cor, nascimento, telefone FROM pacientes
                           WHERE ativo=1 AND nascimento IS NOT NULL AND nascimento<>''
                           AND strftime('%m', nascimento)=?
                           ORDER BY strftime('%d', nascimento)""", (f"{hoje.month:02d}",))
    pendentes = q("""SELECT c.*, p.nome, p.cor, p.telefone FROM consultas c JOIN pacientes p ON p.id=c.paciente_id
                     WHERE c.status='realizada' AND c.pago=0 ORDER BY c.data LIMIT 6""")
    h = datetime.now().hour
    return render_template("dashboard.html", kpi=kpi, hoje_lista=hoje_lista, proximas=proximas,
                           aniversariantes=aniversariantes, pendentes=pendentes,
                           saudacao="Bom dia" if h < 12 else "Boa tarde" if h < 18 else "Boa noite",
                           dia_semana=DIAS[hoje.weekday()])


# ---------------------------------------------------------------- pacientes
@app.route("/pacientes")
def pacientes():
    busca = request.args.get("q", "").strip()[:60]
    filtro = request.args.get("f", "ativos")
    sql = """SELECT p.*,
               (SELECT COUNT(*) FROM consultas c WHERE c.paciente_id=p.id AND c.status='realizada') sessoes,
               (SELECT MAX(data) FROM consultas c WHERE c.paciente_id=p.id AND c.status='realizada') ultima,
               (SELECT COUNT(*) FROM medicacoes m WHERE m.paciente_id=p.id AND m.ativo=1) meds,
               (SELECT COALESCE(SUM(valor),0) FROM consultas c WHERE c.paciente_id=p.id
                    AND c.status='realizada' AND c.pago=0) devendo
             FROM pacientes p WHERE 1=1"""
    args = []
    if filtro == "ativos":
        sql += " AND p.ativo=1"
    elif filtro == "inativos":
        sql += " AND p.ativo=0"
    if busca:
        sql += " AND (p.nome LIKE ? OR p.telefone LIKE ? OR p.cpf LIKE ? OR p.email LIKE ?)"
        args += [f"%{busca}%"] * 4
    sql += " ORDER BY p.nome COLLATE NOCASE"
    return render_template("pacientes.html", lista=q(sql, args), busca=busca, filtro=filtro)


def validar_paciente(pid):
    v = Validador(request.form)
    hoje = date.today()
    dados = dict(
        nome=v.nome("nome", "Nome"),
        nascimento=v.data("nascimento", "Data de nascimento", minimo=date(1900, 1, 1), maximo=hoje,
                          msg_max="Data de nascimento não pode ser no futuro."),
        cpf=v.cpf("cpf"),
        telefone=v.telefone("telefone"),
        email=v.email("email"),
        endereco=v.texto("endereco", "Endereço", minimo=5, maximo=200),
        contato_emergencia=v.texto("contato_emergencia", "Contato de emergência", minimo=3, maximo=150),
        valor_sessao=v.moeda("valor_sessao", "Valor da sessão", maximo=50_000),
        queixa=v.texto("queixa", "Queixa principal", maximo=5000, multi=True),
        observacoes=v.texto("observacoes", "Observações", maximo=5000, multi=True),
        ativo=int(v.escolha("ativo", "Situação", ["0", "1"], "1") or 1),
    )
    if dados["cpf"]:
        dup = q("SELECT id, nome FROM pacientes WHERE cpf=? AND id<>?", (dados["cpf"], pid or 0), one=True)
        if dup:
            v._erro("cpf", f"Este CPF já pertence a {dup['nome']}.")
    if dados["nome"] and not v.erros.get("nome"):
        dup = q("SELECT id FROM pacientes WHERE nome=? COLLATE NOCASE AND IFNULL(nascimento,'')=? AND id<>?",
                (dados["nome"], dados["nascimento"] or "", pid or 0), one=True)
        if dup:
            v._erro("nome", "Já existe um paciente com este nome e mesma data de nascimento.")
    if not (dados["telefone"] or dados["email"]) and not v.erros.get("telefone") and not v.erros.get("email"):
        v._erro("telefone", "Informe pelo menos um contato: telefone ou e-mail.")
    return v, dados


@app.route("/pacientes/novo", methods=["GET", "POST"])
@app.route("/pacientes/<int:pid>/editar", methods=["GET", "POST"])
def paciente_form(pid=None):
    p = q("SELECT * FROM pacientes WHERE id=?", (pid,), one=True) if pid else None
    if pid and not p:
        flash("Paciente não encontrado.", "erro")
        return redirect(url_for("pacientes"))
    if request.method == "POST":
        v, d = validar_paciente(pid)
        if not v.ok:
            avisar_erros(v)
            return render_template("paciente_form.html", p=form_dict({"id": pid}), pid=pid, erros=v.erros)
        cols = list(d.keys())
        if pid:
            exe(f"UPDATE pacientes SET {', '.join(c + '=?' for c in cols)} WHERE id=?",
                tuple(d.values()) + (pid,))
            flash("Paciente atualizado.", "ok")
        else:
            total = q("SELECT COALESCE(MAX(id),0) n FROM pacientes", one=True)["n"]
            pid = exe(f"INSERT INTO pacientes ({', '.join(cols)}, cor) VALUES ({', '.join('?' * len(cols))}, ?)",
                      tuple(d.values()) + (CORES[total % len(CORES)],))
            flash("Paciente cadastrado.", "ok")
        return redirect(url_for("paciente_detalhe", pid=pid))
    return render_template("paciente_form.html", p=p, pid=pid, erros={})


def ctx_detalhe(pid, aba="consultas", **extra):
    p = q("SELECT * FROM pacientes WHERE id=?", (pid,), one=True)
    if not p:
        return None
    return dict(
        p=p, aba=aba,
        consultas=q("SELECT * FROM consultas WHERE paciente_id=? ORDER BY data DESC, hora DESC", (pid,)),
        meds=q("SELECT * FROM medicacoes WHERE paciente_id=? ORDER BY ativo DESC, nome", (pid,)),
        resumo=q("""SELECT SUM(status='realizada') realizadas, SUM(status='faltou') faltas,
                    SUM(status='agendada') agendadas,
                    COALESCE(SUM(CASE WHEN pago=1 THEN valor END),0) pago,
                    COALESCE(SUM(CASE WHEN status='realizada' AND pago=0 THEN valor END),0) devendo
                    FROM consultas WHERE paciente_id=?""", (pid,), one=True),
        proxima=q("""SELECT data, hora FROM consultas WHERE paciente_id=? AND status='agendada' AND data>=?
                     ORDER BY data, hora LIMIT 1""", (pid, date.today().isoformat()), one=True),
        **extra)


@app.route("/pacientes/<int:pid>")
def paciente_detalhe(pid):
    ctx = ctx_detalhe(pid, request.args.get("aba", "consultas"), erros={}, med_val={})
    if not ctx:
        flash("Paciente não encontrado.", "erro")
        return redirect(url_for("pacientes"))
    return render_template("paciente_detalhe.html", **ctx)


@app.route("/pacientes/<int:pid>/excluir", methods=["POST"])
def paciente_excluir(pid):
    p = q("SELECT nome FROM pacientes WHERE id=?", (pid,), one=True)
    if not p:
        return redirect(url_for("pacientes"))
    if linha_conf(request.form.get("confirma")) != "EXCLUIR":
        flash("Exclusão cancelada: digite EXCLUIR para confirmar.", "erro")
        return redirect(url_for("paciente_detalhe", pid=pid, aba="dados"))
    backup_db("antes_excluir_paciente")
    exe("DELETE FROM pacientes WHERE id=?", (pid,))
    flash(f"{p['nome']} foi excluído(a) com todo o histórico. Um backup foi feito antes.", "ok")
    return redirect(url_for("pacientes"))


def linha_conf(s):
    return (s or "").strip().upper()


# ---------------------------------------------------------------- consultas
def validar_consulta(cid):
    v = Validador(request.form)
    hoje = date.today()
    pid = v.inteiro("paciente_id", "Paciente", 1, 10**9)
    if pid and not q("SELECT id FROM pacientes WHERE id=?", (pid,), one=True):
        v._erro("paciente_id", "Paciente não encontrado.")
    d = dict(
        paciente_id=pid,
        data=v.data("data", "Data", obrig=True, minimo=date(2000, 1, 1), maximo=hoje + timedelta(days=730),
                    msg_max="Data muito distante (máximo 2 anos à frente)."),
        hora=v.hora("hora", obrig=True),
        duracao=v.inteiro("duracao", "Duração", 10, 300, padrao=50),
        status=v.escolha("status", "Status", list(STATUS), "agendada"),
        valor=v.moeda("valor", "Valor", maximo=50_000),
        pago=v.marcado("pago"),
        forma_pagamento=v.escolha("forma_pagamento", "Forma de pagamento", FORMAS_PGTO, "Pix"),
        anotacoes=v.texto("anotacoes", "Anotações", maximo=20000, multi=True),
    )
    if d["data"] and d["status"] in ("realizada", "faltou") and d["data"] > hoje.isoformat():
        v._erro("status", f"Não dá para marcar como “{STATUS[d['status']][0]}” uma sessão com data futura.")
    if d["pago"] and not d["valor"]:
        v._erro("valor", "Para marcar como pago, informe um valor maior que zero.")
    if d["pago"] and d["status"] == "cancelada":
        v._erro("pago", "Sessão cancelada não pode constar como paga. Desmarque o pagamento ou mude o status.")
    if d["anotacoes"] and d["status"] == "agendada" and d["data"] and d["data"] > hoje.isoformat():
        pass  # permitido: anotações de planejamento
    if d["data"] and d["hora"] and d["status"] != "cancelada":
        conflito = q("""SELECT p.nome FROM consultas c JOIN pacientes p ON p.id=c.paciente_id
                        WHERE c.data=? AND c.hora=? AND c.status<>'cancelada' AND c.id<>?""",
                     (d["data"], d["hora"], cid or 0), one=True)
        if conflito:
            v._erro("hora", f"Já existe sessão neste dia às {d['hora']} com {conflito['nome']}.")
    rep = 0
    if not cid:
        rep = v.inteiro("repetir", "Repetição", 0, 52, padrao=0)
        if rep not in REPETICOES:
            v._erro("repetir", "Selecione uma opção de repetição válida.")
    return v, d, rep or 0


@app.route("/consultas/nova", methods=["GET", "POST"])
@app.route("/consultas/<int:cid>/editar", methods=["GET", "POST"])
def consulta_form(cid=None):
    c = q("SELECT * FROM consultas WHERE id=?", (cid,), one=True) if cid else None
    if cid and not c:
        flash("Consulta não encontrada.", "erro")
        return redirect(url_for("agenda"))
    voltar = request.values.get("voltar", "")
    if not voltar.startswith("/"):
        voltar = ""
    pacs = q("SELECT id, nome, valor_sessao FROM pacientes WHERE ativo=1 OR id=? ORDER BY nome",
             (c["paciente_id"] if c else request.args.get("pid", 0, type=int),))
    if request.method == "POST":
        v, d, rep = validar_consulta(cid)
        if not v.ok:
            avisar_erros(v)
            return render_template("consulta_form.html", c=form_dict(), cid=cid, pacs=pacs,
                                   voltar=voltar, erros=v.erros)
        cols = list(d.keys())
        if cid:
            exe(f"UPDATE consultas SET {', '.join(x + '=?' for x in cols)} WHERE id=?", tuple(d.values()) + (cid,))
            msg = "Consulta atualizada."
        else:
            cid = exe(f"INSERT INTO consultas ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                      tuple(d.values()))
            d0 = datetime.strptime(d["data"], "%Y-%m-%d").date()
            criadas, puladas = 0, []
            for i in range(1, rep + 1):
                di = (d0 + timedelta(weeks=i)).isoformat()
                if q("SELECT 1 FROM consultas WHERE data=? AND hora=? AND status<>'cancelada'", (di, d["hora"]), one=True):
                    puladas.append(di)
                    continue
                exe("""INSERT INTO consultas (paciente_id,data,hora,duracao,status,valor)
                       VALUES (?,?,?,?, 'agendada', ?)""", (d["paciente_id"], di, d["hora"], d["duracao"], d["valor"]))
                criadas += 1
            msg = "Consulta salva." + (f" +{criadas} sessão(ões) semanais agendadas." if criadas else "")
            if puladas:
                msg += f" {len(puladas)} data(s) puladas por conflito de horário: " + ", ".join(dt(x) for x in puladas)
        sync_caixa(cid)
        flash(msg, "ok")
        return redirect(voltar or url_for("paciente_detalhe", pid=d["paciente_id"]))
    pre = {"paciente_id": request.args.get("pid", type=int), "data": request.args.get("data", date.today().isoformat()),
           "hora": request.args.get("hora", ""), "duracao": 50, "status": "agendada"}
    return render_template("consulta_form.html", c=c or pre, cid=cid, pacs=pacs, voltar=voltar, erros={})


@app.route("/consultas/<int:cid>/status/<status>", methods=["POST"])
def consulta_status(cid, status):
    c = q("SELECT data FROM consultas WHERE id=?", (cid,), one=True)
    if c and status in STATUS:
        if status in ("realizada", "faltou") and c["data"] > date.today().isoformat():
            flash("Não dá para marcar sessão futura como realizada/falta.", "erro")
        else:
            exe("UPDATE consultas SET status=? WHERE id=?", (status, cid))
            if status == "cancelada":
                exe("UPDATE consultas SET pago=0 WHERE id=?", (cid,))
            sync_caixa(cid)
    return redirect(request.referrer or url_for("agenda"))


@app.route("/consultas/<int:cid>/pagar", methods=["POST"])
def consulta_pagar(cid):
    c = q("SELECT valor, status FROM consultas WHERE id=?", (cid,), one=True)
    forma = request.form.get("forma")
    if not c:
        return redirect(url_for("dashboard"))
    if forma not in FORMAS_PGTO:
        flash("Forma de pagamento inválida.", "erro")
    elif not c["valor"] or c["valor"] <= 0:
        flash("Esta sessão está sem valor. Abra a consulta e informe o valor antes de registrar o pagamento.", "erro")
    elif c["status"] == "cancelada":
        flash("Sessão cancelada não pode ser paga.", "erro")
    else:
        exe("UPDATE consultas SET pago=1, forma_pagamento=?, status=CASE WHEN status='agendada' "
            "AND data<=date('now','localtime') THEN 'realizada' ELSE status END WHERE id=?", (forma, cid))
        sync_caixa(cid)
        flash("Pagamento registrado e lançado no caixa.", "ok")
    return redirect(request.referrer or url_for("dashboard"))


@app.route("/consultas/<int:cid>/excluir", methods=["POST"])
def consulta_excluir(cid):
    c = q("SELECT paciente_id FROM consultas WHERE id=?", (cid,), one=True)
    exe("DELETE FROM consultas WHERE id=?", (cid,))
    flash("Consulta excluída (e o lançamento no caixa, se havia).", "ok")
    return redirect(url_for("paciente_detalhe", pid=c["paciente_id"]) if c else url_for("agenda"))


# ---------------------------------------------------------------- medicações
@app.route("/pacientes/<int:pid>/medicacoes", methods=["POST"])
@app.route("/pacientes/<int:pid>/medicacoes/<int:mid>", methods=["POST"])
def medicacao_salvar(pid, mid=None):
    if not q("SELECT id FROM pacientes WHERE id=?", (pid,), one=True):
        return redirect(url_for("pacientes"))
    v = Validador(request.form)
    d = dict(
        nome=v.texto("nome", "Medicamento", obrig=True, minimo=2, maximo=100),
        dosagem=v.texto("dosagem", "Dosagem", maximo=60),
        frequencia=v.texto("frequencia", "Frequência", maximo=100),
        prescritor=v.texto("prescritor", "Prescritor", minimo=3, maximo=100),
        inicio=v.data("inicio", "Data de início", minimo=date(1950, 1, 1), maximo=date.today() + timedelta(days=60)),
        fim=v.data("fim", "Data de término", minimo=date(1950, 1, 1), maximo=date.today() + timedelta(days=3650)),
        ativo=int(v.escolha("ativo", "Situação", ["0", "1"], "1") or 1),
        obs=v.texto("obs", "Observação", maximo=500),
    )
    if d["inicio"] and d["fim"] and d["fim"] < d["inicio"]:
        v._erro("fim", "Data de término não pode ser antes do início.")
    if d["nome"] and not mid and q("""SELECT 1 FROM medicacoes WHERE paciente_id=? AND ativo=1
                                      AND nome=? COLLATE NOCASE""", (pid, d["nome"]), one=True):
        v._erro("nome", "Este medicamento já está cadastrado como em uso. Edite o existente.")
    if not v.ok:
        avisar_erros(v)
        return render_template("paciente_detalhe.html",
                               **ctx_detalhe(pid, "medicacoes", erros=v.erros, med_val=form_dict(), med_id=mid))
    cols = list(d.keys())
    if mid:
        exe(f"UPDATE medicacoes SET {', '.join(x + '=?' for x in cols)} WHERE id=? AND paciente_id=?",
            tuple(d.values()) + (mid, pid))
    else:
        exe(f"INSERT INTO medicacoes ({', '.join(cols)}, paciente_id) VALUES ({', '.join('?' * len(cols))}, ?)",
            tuple(d.values()) + (pid,))
    flash("Medicação salva.", "ok")
    return redirect(url_for("paciente_detalhe", pid=pid, aba="medicacoes"))


@app.route("/medicacoes/<int:mid>/excluir", methods=["POST"])
def medicacao_excluir(mid):
    m = q("SELECT paciente_id FROM medicacoes WHERE id=?", (mid,), one=True)
    if not m:
        return redirect(url_for("pacientes"))
    exe("DELETE FROM medicacoes WHERE id=?", (mid,))
    flash("Medicação excluída.", "ok")
    return redirect(url_for("paciente_detalhe", pid=m["paciente_id"], aba="medicacoes"))


# ---------------------------------------------------------------- agenda
@app.route("/agenda")
def agenda():
    try:
        ref = datetime.strptime(request.args.get("d", ""), "%Y-%m-%d").date()
    except ValueError:
        ref = date.today()
    seg = ref - timedelta(days=ref.weekday())
    dias = [seg + timedelta(days=i) for i in range(7)]
    rows = q("""SELECT c.*, p.nome, p.cor, p.telefone FROM consultas c JOIN pacientes p ON p.id=c.paciente_id
                WHERE c.data>=? AND c.data<=? ORDER BY c.hora""",
             (dias[0].isoformat(), dias[-1].isoformat()))
    por_dia = {d.isoformat(): [] for d in dias}
    for r in rows:
        por_dia[r["data"]].append(r)
    return render_template("agenda.html", dias=dias, por_dia=por_dia,
                           ant=(seg - timedelta(days=7)).isoformat(), prox=(seg + timedelta(days=7)).isoformat(),
                           hoje_d=date.today())


# ---------------------------------------------------------------- caixa
def ctx_caixa(m):
    try:
        ano, mes = map(int, m.split("-"))
        date(ano, mes, 1)
    except (ValueError, AttributeError):
        ano, mes = date.today().year, date.today().month
    ini, fim = mes_range(ano, mes)
    lanc = q("SELECT * FROM caixa WHERE data>=? AND data<? ORDER BY data DESC, id DESC", (ini, fim))
    ent = sum(r["valor"] for r in lanc if r["tipo"] == "entrada")
    sai = sum(r["valor"] for r in lanc if r["tipo"] == "saida")
    saldo_ant = q("""SELECT COALESCE(SUM(CASE WHEN tipo='entrada' THEN valor ELSE -valor END),0) v
                     FROM caixa WHERE data<?""", (ini,), one=True)["v"]
    return dict(lanc=lanc, ent=ent, sai=sai, saldo_ant=saldo_ant, m=f"{ano}-{mes:02d}",
                titulo=f"{MESES[mes-1]}/{ano}",
                ant=date(ano - (mes == 1), (mes - 2) % 12 + 1, 1).strftime("%Y-%m"),
                prox=date(ano + (mes == 12), mes % 12 + 1, 1).strftime("%Y-%m"))


@app.route("/caixa", methods=["GET", "POST"])
def caixa():
    m = request.args.get("m") or date.today().strftime("%Y-%m")
    if request.method == "POST":
        v = Validador(request.form)
        tipo = v.escolha("tipo", "Tipo", ["entrada", "saida"])
        d = dict(
            tipo=tipo,
            data=v.data("data", "Data", obrig=True, minimo=date(2000, 1, 1), maximo=date.today() + timedelta(days=366)),
            categoria=v.escolha("categoria", "Categoria", CAT_ENTRADA if tipo == "entrada" else CAT_SAIDA),
            descricao=v.texto("descricao", "Descrição", obrig=True, minimo=3, maximo=150),
            valor=v.moeda("valor", "Valor", obrig=True, positivo=True, maximo=1_000_000),
            forma=v.escolha("forma", "Forma", FORMAS_PGTO, "Pix"),
        )
        if not v.ok:
            avisar_erros(v)
            return render_template("caixa.html", erros=v.erros, val=form_dict(), **ctx_caixa(m))
        cols = list(d.keys())
        exe(f"INSERT INTO caixa ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})", tuple(d.values()))
        flash("Lançamento registrado.", "ok")
        return redirect(url_for("caixa", m=d["data"][:7]))
    return render_template("caixa.html", erros={}, val={}, **ctx_caixa(m))


@app.route("/caixa/<int:lid>/excluir", methods=["POST"])
def caixa_excluir(lid):
    l = q("SELECT consulta_id FROM caixa WHERE id=?", (lid,), one=True)
    if l and l["consulta_id"]:
        exe("UPDATE consultas SET pago=0 WHERE id=?", (l["consulta_id"],))
    exe("DELETE FROM caixa WHERE id=?", (lid,))
    flash("Lançamento excluído.", "ok")
    return redirect(request.referrer or url_for("caixa"))


# ---------------------------------------------------------------- relatórios
@app.route("/relatorios")
def relatorios():
    hoje = date.today()
    serie = []
    for i in range(11, -1, -1):
        y, mth = hoje.year, hoje.month - i
        while mth <= 0:
            mth += 12
            y -= 1
        ini, fim = mes_range(y, mth)
        r = q("""SELECT COALESCE(SUM(CASE WHEN tipo='entrada' THEN valor END),0) e,
                        COALESCE(SUM(CASE WHEN tipo='saida' THEN valor END),0) s
                 FROM caixa WHERE data>=? AND data<?""", (ini, fim), one=True)
        n = q("SELECT COUNT(*) n FROM consultas WHERE status='realizada' AND data>=? AND data<?",
              (ini, fim), one=True)["n"]
        serie.append({"rotulo": f"{MESES[mth-1]}/{str(y)[2:]}", "e": r["e"], "s": r["s"], "n": n})
    ini_ano = date(hoje.year, 1, 1).isoformat()
    status_dist = q("""SELECT status, COUNT(*) n FROM consultas WHERE data>=? AND data<=?
                       GROUP BY status""", (ini_ano, hoje.isoformat()))
    formas = q("""SELECT COALESCE(forma,'Não informado') forma, SUM(valor) v FROM caixa
                  WHERE tipo='entrada' AND data>=? GROUP BY 1 ORDER BY v DESC""", (ini_ano,))
    despesas = q("""SELECT COALESCE(categoria,'Outros') categoria, SUM(valor) v FROM caixa
                    WHERE tipo='saida' AND data>=? GROUP BY 1 ORDER BY v DESC""", (ini_ano,))
    top = q("""SELECT p.id, p.nome, p.cor, COUNT(*) n, SUM(c.valor) v FROM consultas c
               JOIN pacientes p ON p.id=c.paciente_id
               WHERE c.status='realizada' AND c.data>=? GROUP BY p.id ORDER BY n DESC LIMIT 8""", (ini_ano,))
    inad = q("""SELECT p.id, p.nome, p.cor, p.telefone, COUNT(*) n, SUM(c.valor) v, MIN(c.data) desde
                FROM consultas c JOIN pacientes p ON p.id=c.paciente_id
                WHERE c.status='realizada' AND c.pago=0 GROUP BY p.id ORDER BY v DESC""")
    return render_template("relatorios.html", serie=serie,
                           maximo=max([max(x["e"], x["s"]) for x in serie] + [1]),
                           max_n=max([x["n"] for x in serie] + [1]),
                           status_dist=status_dist, total_status=sum(r["n"] for r in status_dist) or 1,
                           formas=formas, total_formas=sum(r["v"] for r in formas) or 1,
                           despesas=despesas, total_desp=sum(r["v"] for r in despesas) or 1,
                           top=top, inad=inad, cores=CORES, ano=hoje.year)


# ---------------------------------------------------------------- configurações / backup / zerar
@app.route("/configuracoes")
def configuracoes():
    contagem = {t: q(f"SELECT COUNT(*) n FROM {t}", one=True)["n"] for t in TABELAS}
    backups = []
    if os.path.isdir(BACKUP_DIR):
        for f in sorted(os.listdir(BACKUP_DIR), reverse=True):
            if f.endswith(".db"):
                st = os.stat(os.path.join(BACKUP_DIR, f))
                backups.append({"nome": f, "kb": st.st_size // 1024,
                                "quando": datetime.fromtimestamp(st.st_mtime).strftime("%d/%m/%Y %H:%M")})
    return render_template("configuracoes.html", contagem=contagem, backups=backups[:40],
                           db_path=DB_PATH, backup_dir=BACKUP_DIR,
                           db_kb=os.path.getsize(DB_PATH) // 1024 if os.path.exists(DB_PATH) else 0)


@app.route("/backup", methods=["POST"])
def backup_manual():
    nome = backup_db("manual")
    flash(f"Backup criado: backups\\{nome}", "ok")
    return redirect(request.referrer or url_for("configuracoes"))


@app.route("/configuracoes/zerar", methods=["POST"])
def zerar_banco():
    escopo = request.form.get("escopo")
    if linha_conf(request.form.get("confirma")) != "ZERAR":
        flash("Nada foi apagado: para confirmar, digite ZERAR (em maiúsculas) no campo de confirmação.", "erro")
        return redirect(url_for("configuracoes"))
    if escopo not in ("tudo", "financeiro"):
        flash("Escolha o que deseja zerar.", "erro")
        return redirect(url_for("configuracoes"))
    nome = backup_db("antes_zerar")
    db = get_db()
    if escopo == "tudo":
        for t in TABELAS:
            db.execute(f"DELETE FROM {t}")
        db.execute("DELETE FROM sqlite_sequence")
    else:  # só financeiro: lançamentos de caixa e marca de pago
        db.execute("DELETE FROM caixa")
        db.execute("UPDATE consultas SET pago=0")
        db.execute("DELETE FROM sqlite_sequence WHERE name='caixa'")
    db.commit()
    db.isolation_level = None
    db.execute("VACUUM")
    flash(f"Banco zerado ({'tudo' if escopo == 'tudo' else 'somente financeiro'}). "
          f"Cópia de segurança salva em backups\\{nome}.", "ok")
    return redirect(url_for("configuracoes"))


@app.errorhandler(413)
def muito_grande(_):
    flash("Texto enviado grande demais (limite de 1 MB).", "erro")
    return redirect(request.referrer or url_for("dashboard"))


# ---------------------------------------------------------------- main
if __name__ == "__main__":
    situacao = init_db()
    if situacao == "criado":
        print("  Banco de dados não encontrado: criado novo em", DB_PATH)
    elif situacao and situacao.startswith("corrompido:"):
        print("  ATENÇÃO: banco danificado preservado como", situacao.split(":", 1)[1], "- criado um novo.")
    backup_db()
    porta = int(os.environ.get("PSI_PORTA", 5000))
    if not os.environ.get("PSI_NO_BROWSER"):
        Timer(1.2, lambda: webbrowser.open(f"http://127.0.0.1:{porta}")).start()
    print(f"\n  PSI rodando em http://127.0.0.1:{porta}  (feche esta janela para encerrar)\n")
    app.run(host="127.0.0.1", port=porta, debug=False)
