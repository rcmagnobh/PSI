# PSI — Sistema para Consultório de Psicologia

Sistema web **local** e leve para gestão de um consultório de psicologia: cadastro de pacientes, agenda, prontuário/evolução por sessão, medicações, fluxo de caixa e relatórios.
Roda inteiramente no computador do profissional (sem nuvem, sem servidor externo), com banco SQLite em arquivo único e backup automático.

![Painel inicial](imagens/01-painel.png)

---

## Sumário

- [Manual do usuário](#manual-do-usuário)
- [Funcionalidades](#funcionalidades)
- [Telas](#telas)
- [Tecnologias](#tecnologias)
- [Como executar](#como-executar)
- [Estrutura do projeto](#estrutura-do-projeto)
- [Banco de dados](#banco-de-dados)
- [Validação de dados](#validação-de-dados)
- [Backup e restauração](#backup-e-restauração)
- [Segurança e LGPD](#segurança-e-lgpd)
- [Roadmap](#roadmap)

---

## Manual do usuário

Passo a passo completo de uso do sistema (instalação, rotina diária, agenda, prontuário, caixa, backup e dúvidas frequentes):

- [documentacao/MANUAL_DO_USUARIO.md](documentacao/MANUAL_DO_USUARIO.md)
- [documentacao/MANUAL_DO_USUARIO.pdf](documentacao/MANUAL_DO_USUARIO.pdf) — versão para impressão

## Funcionalidades

| Módulo | O que faz |
|---|---|
| **Início** | Painel do dia: sessões de hoje, próximas sessões, indicadores do mês, sessões sem pagamento e aniversariantes. Ações rápidas (realizada/faltou/recebi). |
| **Agenda** | Visão semanal com cores por paciente, navegação entre semanas e agendamento com **repetição semanal**. Bloqueia conflito de horário. |
| **Pacientes** | Cadastro completo, busca por nome/telefone/CPF/e-mail, filtro ativos/inativos, atalho para WhatsApp. |
| **Prontuário** | Histórico de sessões em linha do tempo com evolução/anotações de cada atendimento. |
| **Medicações** | Medicamentos em uso por paciente (dosagem, frequência, prescritor, período). |
| **Fluxo de caixa** | Entradas e saídas por mês, saldo anterior/final. O pagamento de uma consulta **lança automaticamente** no caixa. |
| **Relatórios** | Entradas × saídas (12 meses), sessões por mês, taxa de comparecimento, recebimentos por forma de pagamento, despesas por categoria, inadimplência. |
| **Configurações** | Informações do banco, backup manual, lista de backups e limpeza do banco (total ou só financeiro). |

Toda tela tem um bloco **"Como usar esta tela"** e cada campo tem ajuda contextual (`?`).

## Telas

| | |
|---|---|
| **Agenda semanal**<br>![Agenda](imagens/02-agenda.png) | **Pacientes**<br>![Pacientes](imagens/03-pacientes.png) |
| **Prontuário do paciente**<br>![Prontuário](imagens/04-paciente-prontuario.png) | **Medicações**<br>![Medicações](imagens/05-paciente-medicacoes.png) |
| **Cadastro de paciente**<br>![Cadastro](imagens/06-cadastro-paciente.png) | **Nova consulta**<br>![Nova consulta](imagens/07-nova-consulta.png) |
| **Fluxo de caixa**<br>![Caixa](imagens/08-fluxo-de-caixa.png) | **Relatórios**<br>![Relatórios](imagens/09-relatorios.png) |
| **Configurações e backup**<br>![Configurações](imagens/10-configuracoes.png) | **Validação no servidor**<br>![Validação](imagens/11-validacao.png) |

> As imagens usam dados **fictícios** gerados por `dados_exemplo.py`.

## Tecnologias

- **Python 3.10+**
- **Flask 3** — rotas e renderização (Jinja2)
- **SQLite** — banco em arquivo único, sem instalação
- HTML + CSS puro (sem framework front-end, sem dependência de CDN — funciona offline)

Única dependência externa: `flask`.

## Como executar

### Windows (recomendado)

1. Dê dois cliques em **`iniciar.bat`**.
2. O script `preparar_ambiente.ps1` verifica e prepara tudo automaticamente:

   | Verificação | Se faltar ou estiver com problema |
   |---|---|
   | Python ≥ 3.10 (launcher `py`, PATH e pastas padrão) | Instala o Python 3.13 **para o usuário atual** (sem administrador) via `winget`; sem winget, baixa o instalador oficial do python.org e instala em modo silencioso |
   | Ambiente virtual `.venv` | Cria; se estiver corrompido ou apontar para um Python removido, apaga e recria |
   | `pip` no ambiente virtual | Restaura com `ensurepip` |
   | Dependências do `requirements.txt` | Instala; reinstala automaticamente quando o arquivo muda (controle por hash SHA-256) |

   Internet só é necessária na primeira execução (ou quando algo precisar ser instalado). Com o ambiente pronto, a verificação leva cerca de 1 segundo.
3. O navegador abre em **http://127.0.0.1:5000**. Para encerrar, feche a janela do terminal.

> O atalho falso `python.exe` da Microsoft Store (pasta `WindowsApps`) é ignorado na detecção.

### Manual (qualquer SO)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    |  Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Variáveis de ambiente opcionais:

| Variável | Padrão | Uso |
|---|---|---|
| `PSI_PORTA` | `5000` | Porta HTTP |
| `PSI_NO_BROWSER` | *(vazia)* | Se definida, não abre o navegador automaticamente |

### Dados de exemplo

```bash
.venv\Scripts\python.exe dados_exemplo.py
```

Popula o banco com pacientes, sessões e lançamentos fictícios (só executa se não houver pacientes). Para voltar ao zero: **Configurações → Zerar banco de dados**, ou apague a pasta `dados`.

## Estrutura do projeto

```
PSI/
├── app.py               # aplicação Flask: rotas, regras de negócio, schema e backup
├── validacao.py         # validação e higienização de formulários (CPF, telefone, e-mail, datas, valores)
├── dados_exemplo.py     # gera dados fictícios para teste/demonstração
├── iniciar.bat          # inicializador Windows: prepara o ambiente e sobe o sistema
├── preparar_ambiente.ps1 # verifica/instala Python, .venv, pip e dependências
├── requirements.txt
├── templates/           # páginas Jinja2 (base, macros e uma por módulo)
├── static/style.css     # tema minimalista em tons neutros
├── imagens/             # capturas de tela usadas nesta documentação
├── documentacao/        # manual do usuário (Markdown e PDF)
├── dados/               # psi.db (criado automaticamente — não versionado)
└── backups/             # cópias do banco (criadas automaticamente — não versionadas)
```

## Banco de dados

SQLite em `dados/psi.db`, com integridade referencial (`PRAGMA foreign_keys = ON`) e `CHECK` constraints.

| Tabela | Conteúdo |
|---|---|
| `pacientes` | Dados pessoais, contato, valor da sessão, queixa, situação (ativo/inativo), cor na agenda |
| `consultas` | Data/hora, duração, status (`agendada`, `realizada`, `faltou`, `cancelada`), valor, pagamento, evolução |
| `medicacoes` | Medicamentos por paciente (dosagem, frequência, prescritor, período) |
| `caixa` | Lançamentos de entrada/saída; vínculo único com a consulta paga (`consulta_id UNIQUE`) |

Exclusões em `pacientes` e `consultas` propagam em cascata para os registros dependentes.

### Criação e recuperação automática

O sistema **não depende de o banco existir**. A cada conexão, `garantir_banco()` verifica o arquivo e age conforme o caso:

| Situação encontrada | Ação |
|---|---|
| Pasta `dados` ou `psi.db` inexistente (ou arquivo com 0 bytes) | Cria um banco novo com todas as tabelas e exibe um aviso na tela |
| Banco existe, mas falta alguma tabela | Recria somente as tabelas ausentes, sem tocar nos dados existentes |
| Arquivo existe, mas não é um SQLite válido (corrompido) | Renomeia para `dados/psi_corrompido_<data>.db` (preservado), cria um banco novo e alerta o usuário |

Isso vale inclusive se o arquivo for apagado **com o sistema aberto** — a próxima tela acessada já recria o banco.

![Banco recriado automaticamente](imagens/12-banco-recriado.png)

## Validação de dados

Nenhum dado é gravado em branco ou fora do padrão. A validação é feita **no servidor** (`validacao.py`), independente do navegador:

- **CPF** — dígitos verificadores e duplicidade entre pacientes
- **Telefone** — DDD válido e 10/11 dígitos
- **E-mail** — formato
- **Datas** — sem nascimento no futuro; término ≥ início
- **Valores** — numéricos e não negativos (aceita `150,00` ou `150.00`)
- **Agenda** — conflito de horário entre sessões
- **Regras de negócio** — coerência entre status e pagamento
- **Higienização** — remove espaços extras e caracteres invisíveis, padroniza nomes

Erros são exibidos junto a cada campo, preservando o que já foi digitado.

## Backup e restauração

- **Automático**: a cada inicialização é gerada uma cópia em `backups/psi_AAAAMMDD_HHMMSS.db` (mantém as 30 últimas).
- **Manual**: botão **"Fazer backup agora"** (menu lateral ou Configurações).
- **Antes de zerar**: cópia `antes_zerar_*.db` é criada automaticamente.
- As cópias usam a API nativa de backup do SQLite (consistentes mesmo com o sistema em uso).

**Restaurar:** feche o sistema, copie o backup desejado para `dados/` e renomeie para `psi.db`.

## Segurança e LGPD

- O servidor escuta apenas em `127.0.0.1` — **não é acessível por outros computadores da rede**.
- Prontuário psicológico é dado pessoal sensível (LGPD, art. 11). A Resolução CFP 001/2009 exige guarda mínima de 5 anos.
- Recomenda-se copiar a pasta `backups` periodicamente para mídia externa ou nuvem **criptografada**.
- As pastas `dados/` e `backups/` estão no `.gitignore` — **nunca versione dados reais de pacientes**.
- Para uso real, troque `app.secret_key` em `app.py` por um valor aleatório.

## Roadmap

- [ ] Restaurar backup pela própria tela de Configurações
- [ ] Senha de acesso ao sistema
- [ ] Criptografia do arquivo de banco
- [ ] Exportação de relatórios (PDF/Excel)
- [ ] Recibo de pagamento para o paciente
- [ ] Empacotamento como executável (`.exe`) dispensando instalação do Python

---

Desenvolvido por **Rodrigo Magno**.
