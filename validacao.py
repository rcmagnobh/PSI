# -*- coding: utf-8 -*-
"""Validação e higienização de dados de formulário (sem dependências externas).

Cada método devolve o valor LIMPO e pronto para gravar, ou None.
Erros ficam em Validador.erros  ->  {campo: mensagem}.
"""
import re
from datetime import date, datetime

_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f​-‏  ﻿]")
RE_NOME = re.compile(r"^[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ'´`\-. ]*$")
RE_EMAIL = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
RE_HORA = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
DDDS = {11, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 24, 27, 28, 31, 32, 33, 34, 35, 37, 38,
        41, 42, 43, 44, 45, 46, 47, 48, 49, 51, 53, 54, 55, 61, 62, 63, 64, 65, 66, 67, 68, 69,
        71, 73, 74, 75, 77, 79, 81, 82, 83, 84, 85, 86, 87, 88, 89, 91, 92, 93, 94, 95, 96, 97,
        98, 99}


def linha(s):
    """Texto de uma linha: remove caracteres de controle e espaços repetidos."""
    s = _CTRL.sub("", str(s or "")).replace("\r", " ").replace("\n", " ").replace("\t", " ")
    return re.sub(r" {2,}", " ", s).strip()


def multilinha(s):
    """Texto longo: mantém quebras de linha, remove lixo e excesso de linhas vazias."""
    s = _CTRL.sub("", str(s or "")).replace("\r\n", "\n").replace("\r", "\n").replace("\t", "    ")
    s = "\n".join(l.rstrip() for l in s.split("\n"))
    return re.sub(r"\n{3,}", "\n\n", s).strip()


def digitos(s):
    return re.sub(r"\D", "", str(s or ""))


def cpf_valido(d):
    if len(d) != 11 or d == d[0] * 11:
        return False
    for n in (9, 10):
        soma = sum(int(d[i]) * (n + 1 - i) for i in range(n))
        dv = (soma * 10) % 11 % 10
        if dv != int(d[n]):
            return False
    return True


def fmt_cpf(d):
    return f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}"


def fmt_tel(d):
    if len(d) == 11:
        return f"({d[:2]}) {d[2:7]}-{d[7:]}"
    if len(d) == 10:
        return f"({d[:2]}) {d[2:6]}-{d[6:]}"
    return d


def nome_proprio(s):
    """Capitaliza nomes mantendo preposições em minúsculo: 'ANA DA SILVA' -> 'Ana da Silva'."""
    minus = {"da", "de", "do", "das", "dos", "e"}
    partes = []
    for i, p in enumerate(s.split(" ")):
        lp = p.lower()
        partes.append(lp if i > 0 and lp in minus else "-".join(x[:1].upper() + x[1:] for x in lp.split("-")))
    return " ".join(partes)


def parse_moeda(v):
    """Aceita '1.234,56', '1234,56', '1234.56', 'R$ 150'. Devolve float ou levanta ValueError."""
    v = str(v or "").replace("R$", "").replace(" ", "").replace(" ", "").strip()
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d{1,2})?|\d+(,\d{1,2})?", v):
        return float(v.replace(".", "").replace(",", "."))
    if re.fullmatch(r"\d+\.\d{1,2}", v):
        return float(v)
    raise ValueError(v)


class Validador:
    def __init__(self, form):
        self.f = form
        self.erros = {}

    def _erro(self, campo, msg):
        self.erros.setdefault(campo, msg)
        return None

    @property
    def ok(self):
        return not self.erros

    # ---------- tipos ----------
    def texto(self, campo, rotulo, obrig=False, minimo=0, maximo=200, multi=False):
        v = (multilinha if multi else linha)(self.f.get(campo))
        if not v:
            return self._erro(campo, f"O campo “{rotulo}” é obrigatório.") if obrig else None
        if len(v) < minimo:
            return self._erro(campo, f"{rotulo} deve ter pelo menos {minimo} caracteres.")
        if len(v) > maximo:
            return self._erro(campo, f"{rotulo} pode ter no máximo {maximo} caracteres (tem {len(v)}).")
        if not multi and not re.search(r"[A-Za-zÀ-ÿ0-9]", v):
            return self._erro(campo, f"{rotulo} não parece válido (só símbolos).")
        return v

    def nome(self, campo, rotulo="Nome", obrig=True):
        v = linha(self.f.get(campo))
        if not v:
            return self._erro(campo, f"O campo “{rotulo}” é obrigatório.") if obrig else None
        if not RE_NOME.match(v):
            return self._erro(campo, f"{rotulo}: use apenas letras, espaço, hífen ou apóstrofo (sem números/símbolos).")
        letras = re.sub(r"[^A-Za-zÀ-ÿ]", "", v)
        if len(letras) < 3:
            return self._erro(campo, f"{rotulo} muito curto.")
        if len(v) > 120:
            return self._erro(campo, f"{rotulo} pode ter no máximo 120 caracteres.")
        return nome_proprio(v)

    def cpf(self, campo, obrig=False):
        bruto = linha(self.f.get(campo))
        if not bruto:
            return self._erro(campo, "CPF é obrigatório.") if obrig else None
        d = digitos(bruto)
        if not cpf_valido(d):
            return self._erro(campo, "CPF inválido — confira os números (os dígitos verificadores não batem).")
        return fmt_cpf(d)

    def telefone(self, campo, obrig=False):
        bruto = linha(self.f.get(campo))
        if not bruto:
            return self._erro(campo, "Telefone é obrigatório.") if obrig else None
        d = digitos(bruto)
        if d.startswith("55") and len(d) in (12, 13):
            d = d[2:]
        if len(d) not in (10, 11):
            return self._erro(campo, "Telefone deve ter DDD + número (10 ou 11 dígitos). Ex.: (21) 99999-8888")
        if int(d[:2]) not in DDDS:
            return self._erro(campo, f"DDD {d[:2]} não existe.")
        if len(d) == 11 and d[2] != "9":
            return self._erro(campo, "Celular com 11 dígitos deve começar com 9 após o DDD.")
        if len(set(d[2:])) == 1:
            return self._erro(campo, "Telefone com todos os dígitos iguais não é válido.")
        return fmt_tel(d)

    def email(self, campo, obrig=False):
        v = linha(self.f.get(campo)).lower().replace(" ", "")
        if not v:
            return self._erro(campo, "E-mail é obrigatório.") if obrig else None
        if len(v) > 120 or not RE_EMAIL.match(v) or ".." in v:
            return self._erro(campo, "E-mail inválido. Ex.: nome@provedor.com.br")
        return v

    def data(self, campo, rotulo, obrig=False, minimo=None, maximo=None, msg_min=None, msg_max=None):
        v = linha(self.f.get(campo))
        if not v:
            return self._erro(campo, f"O campo “{rotulo}” é obrigatório.") if obrig else None
        try:
            d = datetime.strptime(v, "%Y-%m-%d").date()
        except ValueError:
            return self._erro(campo, f"{rotulo} inválida.")
        if minimo and d < minimo:
            return self._erro(campo, msg_min or f"{rotulo} não pode ser antes de {minimo:%d/%m/%Y}.")
        if maximo and d > maximo:
            return self._erro(campo, msg_max or f"{rotulo} não pode ser depois de {maximo:%d/%m/%Y}.")
        return d.isoformat()

    def hora(self, campo, obrig=False):
        v = linha(self.f.get(campo))[:5]
        if not v:
            return self._erro(campo, "Hora é obrigatória.") if obrig else None
        if not RE_HORA.match(v):
            return self._erro(campo, "Hora inválida (use HH:MM, de 00:00 a 23:59).")
        return v

    def inteiro(self, campo, rotulo, minimo, maximo, padrao=None):
        v = linha(self.f.get(campo))
        if not v:
            if padrao is not None:
                return padrao
            return self._erro(campo, f"O campo “{rotulo}” é obrigatório.")
        if not re.fullmatch(r"\d+", v):
            return self._erro(campo, f"{rotulo} deve ser um número inteiro.")
        n = int(v)
        if not minimo <= n <= maximo:
            return self._erro(campo, f"{rotulo} deve estar entre {minimo} e {maximo}.")
        return n

    def moeda(self, campo, rotulo, obrig=False, minimo=0.0, maximo=1_000_000.0, positivo=False):
        bruto = linha(self.f.get(campo))
        if not bruto:
            return self._erro(campo, f"O campo “{rotulo}” é obrigatório.") if obrig else 0.0
        try:
            v = round(parse_moeda(bruto), 2)
        except ValueError:
            return self._erro(campo, f"{rotulo} inválido. Use números, ex.: 150,00 ou 1.250,50")
        if positivo and v <= 0:
            return self._erro(campo, f"{rotulo} deve ser maior que zero.")
        if v < minimo or v > maximo:
            return self._erro(campo, f"{rotulo} fora do limite permitido (até R$ {maximo:,.2f}).".replace(",", "X").replace(".", ",").replace("X", "."))
        return v

    def escolha(self, campo, rotulo, opcoes, padrao=None):
        v = linha(self.f.get(campo))
        if not v and padrao is not None:
            return padrao
        if v not in opcoes:
            return self._erro(campo, f"Selecione uma opção válida em {rotulo}.")
        return v

    def marcado(self, campo):
        return 1 if self.f.get(campo) in ("1", "on", "true", "sim") else 0
