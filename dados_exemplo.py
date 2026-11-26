# -*- coding: utf-8 -*-
"""Popula o banco com dados FICTÍCIOS para testar. Só roda se não houver pacientes.
Uso:  .venv\\Scripts\\python.exe dados_exemplo.py
"""
import random
import sqlite3
import unicodedata
from datetime import date, timedelta

import app as psi

psi.init_db()
con = sqlite3.connect(psi.DB_PATH)
con.row_factory = sqlite3.Row
if con.execute("SELECT COUNT(*) FROM pacientes").fetchone()[0]:
    raise SystemExit("Já existem pacientes cadastrados — nada foi feito.")

random.seed(7)
nomes = ["Ana Beatriz Souza", "Carlos Eduardo Lima", "Fernanda Oliveira", "João Pedro Martins",
         "Mariana Costa", "Rafael Almeida", "Juliana Ferreira", "Lucas Ribeiro"]
hoje = date.today()
for i, n in enumerate(nomes):
    nasc = date(1975 + i * 3, (i % 12) + 1 if i != 2 else hoje.month, 10 + i)
    valor = random.choice([150, 180, 200, 220])
    cur = con.execute("""INSERT INTO pacientes (nome,nascimento,telefone,email,valor_sessao,queixa,cor,ativo)
                         VALUES (?,?,?,?,?,?,?,?)""",
                      (n, nasc.isoformat(), f"(21) 9{random.randint(1000,9999)}-{random.randint(1000,9999)}", unicodedata.normalize("NFKD", n.split()[0].lower()).encode("ascii", "ignore").decode() + "@exemplo.com",
                       valor, "Ansiedade e dificuldades no trabalho (exemplo).", psi.CORES[i], 1 if i < 7 else 0))
    pid = cur.lastrowid
    hora = f"{8 + i}:00".zfill(5)
    d = hoje - timedelta(weeks=20) + timedelta(days=i % 5)
    while d <= hoje + timedelta(weeks=3):
        if d < hoje:
            st = random.choices(["realizada", "faltou", "cancelada"], [85, 10, 5])[0]
        else:
            st = "agendada"
        pago = 1 if st == "realizada" and (d < hoje - timedelta(days=10) or random.random() < .6) else 0
        forma = random.choice(psi.FORMAS_PGTO[:4])
        c = con.execute("""INSERT INTO consultas (paciente_id,data,hora,status,valor,pago,forma_pagamento,anotacoes)
                           VALUES (?,?,?,?,?,?,?,?)""",
                        (pid, d.isoformat(), hora, st, valor, pago, forma,
                         "Sessão de exemplo: paciente relatou melhora no sono." if st == "realizada" else None))
        if pago:
            con.execute("""INSERT INTO caixa (data,tipo,categoria,descricao,valor,forma,consulta_id)
                           VALUES (?, 'entrada','Consulta',?,?,?,?)""",
                        (d.isoformat(), f"Sessão - {n}", valor, forma, c.lastrowid))
        d += timedelta(weeks=1)
    if i % 3 == 0:
        con.execute("""INSERT INTO medicacoes (paciente_id,nome,dosagem,frequencia,prescritor,inicio)
                       VALUES (?,?,?,?,?,?)""", (pid, "Medicamento exemplo", "50 mg", "1x ao dia",
                                                 "Psiquiatra (exemplo)", (hoje - timedelta(days=90)).isoformat()))

for m in range(6):
    dm = date(hoje.year, hoje.month, 5) - timedelta(days=30 * m)
    con.execute("INSERT INTO caixa (data,tipo,categoria,descricao,valor,forma) VALUES (?,?,?,?,?,?)",
                (dm.isoformat(), "saida", "Aluguel", "Aluguel da sala", 1200, "Transferência"))
    con.execute("INSERT INTO caixa (data,tipo,categoria,descricao,valor,forma) VALUES (?,?,?,?,?,?)",
                ((dm + timedelta(days=10)).isoformat(), "saida", "Supervisão", "Supervisão clínica", 300, "Pix"))
con.commit()
print("Dados de exemplo criados! Para começar do zero, apague a pasta 'dados'.")
