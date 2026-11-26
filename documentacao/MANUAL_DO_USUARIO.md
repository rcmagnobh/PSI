# PSI — Manual do Usuário

Guia prático de uso do **PSI**, sistema para consultório de psicologia. Ele mostra como fazer as tarefas do dia a dia: cadastrar pacientes, agendar e registrar sessões, controlar medicações, receber pagamentos, acompanhar o caixa e cuidar dos backups.

> **Ajuda dentro do sistema:** toda tela tem um bloco **"Como usar esta tela"** (clique em *mostrar*) e cada campo tem um **?** — passe o mouse sobre ele para ver a explicação.

---

## Sumário

1. [Primeiros passos](#1-primeiros-passos)
2. [Visão geral da tela](#2-visão-geral-da-tela)
3. [Início (painel do dia)](#3-início-painel-do-dia)
4. [Pacientes](#4-pacientes)
5. [Ficha do paciente e prontuário](#5-ficha-do-paciente-e-prontuário)
6. [Medicações](#6-medicações)
7. [Nova consulta](#7-nova-consulta)
8. [Agenda](#8-agenda)
9. [Pagamentos e fluxo de caixa](#9-pagamentos-e-fluxo-de-caixa)
10. [Relatórios](#10-relatórios)
11. [Configurações, backup e restauração](#11-configurações-backup-e-restauração)
12. [Regras de validação](#12-regras-de-validação)
13. [Rotina recomendada](#13-rotina-recomendada)
14. [Dúvidas frequentes e problemas](#14-dúvidas-frequentes-e-problemas)

---

## 1. Primeiros passos

### 1.1 Instalação (uma única vez)

1. Copie a pasta do sistema para `C:\PSI`.
2. Esteja conectado à internet na primeira vez que abrir o sistema.

Não é preciso instalar nada manualmente: o próprio sistema verifica e instala o que faltar.

### 1.2 Abrir o sistema

1. Dê dois cliques em **`iniciar.bat`**.
2. Uma janela preta (terminal) mostra a verificação do ambiente:

    - **Python** — se não estiver instalado (ou for uma versão antiga), é instalado automaticamente, só para o seu usuário, sem pedir senha de administrador;
    - **Ambiente do sistema (.venv)** — criado ou reparado se necessário;
    - **Dependências** — instaladas ou atualizadas.

    Na primeira vez isso pode levar alguns minutos. Nas próximas, leva cerca de 1 segundo.

3. O navegador abre sozinho em **http://127.0.0.1:5000**.
    Se não abrir, digite esse endereço no navegador.

Mensagens na janela preta: **[OK]** em verde = tudo certo; **[..]** em amarelo = instalando/reparando; **[ERRO]** em vermelho = leia a explicação (normalmente falta de internet).

A janela preta fica aberta enquanto o sistema está em uso. **Não feche essa janela enquanto estiver usando o sistema.**

### 1.3 Encerrar o sistema

Feche a janela preta. Os dados já ficam gravados a cada operação; não é preciso "salvar ao sair".

### 1.4 Testar com dados fictícios (opcional)

Para conhecer o sistema antes de cadastrar pacientes reais, abra o sistema uma vez, feche-o e, num terminal dentro de `C:\PSI`, execute:

```
.venv\Scripts\python.exe dados_exemplo.py
```

Isso cria 8 pacientes fictícios com sessões, medicação e lançamentos. Para começar de verdade depois, use **Configurações → Zerar banco de dados → Apagar tudo** (veja a [seção 11](#11-configurações-backup-e-restauração)).

---

## 2. Visão geral da tela

![Painel inicial](../imagens/01-painel.png)

- **Menu lateral (esquerda):** Início, Agenda, Pacientes, Nova consulta, Caixa, Relatórios e Configurações.
- **Rodapé do menu:** botão **"Fazer backup agora"**, disponível em qualquer tela.
- **Mensagens no topo:**
  - **verde** — operação concluída;
  - **vermelha** — algo não foi salvo (veja o campo destacado);
  - **amarela** — aviso importante (ex.: banco de dados recriado).
- **Cores dos pacientes:** cada paciente recebe uma cor automaticamente, usada na agenda e nas listas para identificação rápida.

**Status de uma sessão:**

| Status | Significado |
|---|---|
| **Agendada** | Sessão marcada, ainda não aconteceu |
| **Realizada** | Sessão aconteceu |
| **Faltou** | Paciente não compareceu |
| **Cancelada** | Sessão desmarcada (não conta em agenda, conflito nem pagamento) |

---

## 3. Início (painel do dia)

É a tela de trabalho diário. Mostra:

- **Indicadores do mês:** pacientes ativos, sessões no mês, recebido, despesas e valor a receber.
- **Sessões de hoje:** com ações rápidas em cada sessão:
  - **Realizada** / **Faltou** — muda o status com um clique;
  - **Forma de pagamento + Recebi** — registra o pagamento e lança no caixa automaticamente;
  - **Evolução** — abre a sessão para escrever as anotações.
  - **WhatsApp** — abre conversa com o paciente.
- **Próximas sessões:** os próximos atendimentos agendados.
- **Sessões realizadas sem pagamento:** lembrete do que está pendente de receber.
- **Aniversariantes do mês.**
- Atalhos no topo: **Nova consulta**, **Novo paciente** e **Lançar no caixa**.

> Dica: ao clicar em **Recebi** numa sessão de hoje ainda "Agendada", ela passa automaticamente para **Realizada**.

---

## 4. Pacientes

![Lista de pacientes](../imagens/03-pacientes.png)

### 4.1 Consultar

- **Buscar:** por nome, telefone, CPF ou e-mail (pode digitar só parte).
- **Filtro:** *Ativos* (padrão), *Inativos* ou *Todos*.
- Cada cartão mostra contato, idade, número de sessões realizadas, medicações em uso, valor da sessão, valor em aberto e data da última sessão.

### 4.2 Cadastrar um novo paciente

Clique em **Novo paciente**.

![Cadastro de paciente](../imagens/06-cadastro-paciente.png)

| Campo | Observação |
|---|---|
| **Nome completo** * | Obrigatório, mínimo de 3 letras. É padronizado automaticamente (ex.: "ana souza" → "Ana Souza"). |
| Data de nascimento | Não pode ser no futuro. Usada para idade e aniversariantes. |
| CPF | Opcional. Se informado, é conferido (dígitos verificadores) e não pode repetir outro paciente. |
| Celular / WhatsApp | Com DDD válido. Ex.: (21) 99999-8888. |
| E-mail | Formato válido. |
| Endereço, Contato de emergência | Opcionais. |
| **Valor da sessão (R$)** | Preenche automaticamente o valor das novas consultas deste paciente. Aceita `150`, `150,00` ou `1.200,00`. |
| Situação | *Ativo* ou *Inativo*. |
| Queixa principal / Observações | Texto livre. |

**É obrigatório informar pelo menos um contato:** telefone **ou** e-mail.

Clique em **Salvar paciente**. Você é levado à ficha do paciente.

### 4.3 Editar ou inativar

Na ficha do paciente, clique em **Editar cadastro**.
Quando o paciente encerrar o acompanhamento, prefira mudar a **Situação para Inativo** em vez de excluir: o histórico é preservado e ele some da lista de ativos e da seleção de novas consultas.

### 4.4 Excluir

Na aba **Dados e queixa** da ficha, há a opção de exclusão. Para confirmar é preciso **digitar EXCLUIR**.
**Atenção:** a exclusão apaga também todas as sessões, anotações, medicações e lançamentos de caixa do paciente.

---

## 5. Ficha do paciente e prontuário

![Prontuário do paciente](../imagens/04-paciente-prontuario.png)

No topo: nome, idade, contato, data de cadastro, **próxima sessão** e um resumo (sessões realizadas, faltas, agendadas, total pago e em aberto). Botões **Nova consulta** e **Editar cadastro**.

A ficha tem três abas:

- **Histórico / prontuário** — linha do tempo com todas as sessões (mais recentes primeiro), status, pagamento e as anotações de evolução. Em cada sessão:
  - **Abrir** — edita a sessão (status, valor, evolução);
  - **Forma + Recebi** — registra o pagamento sem abrir a sessão.
- **Medicações** — veja a [seção 6](#6-medicações).
- **Dados e queixa** — dados cadastrais, queixa principal, observações e exclusão.

---

## 6. Medicações

![Medicações](../imagens/05-paciente-medicacoes.png)

Na ficha do paciente → aba **Medicações**.

**Adicionar:** preencha o bloco **Adicionar medicação** e clique em **Adicionar medicação**.

| Campo | Observação |
|---|---|
| **Medicamento** * | Obrigatório. Não é permitido cadastrar duas vezes o mesmo medicamento em uso. |
| Dosagem / Frequência | Ex.: 50 mg / 1x ao dia, manhã. |
| Prescritor | Ex.: Dr(a). Nome — Psiquiatra. |
| Início / Término | Término não pode ser anterior ao início. |
| Observação | Efeitos relatados, ajustes etc. |

**Editar ou suspender:** clique em **Editar / suspender** no cartão do medicamento. Quando o paciente parar ou trocar o remédio, mude a situação para **Suspensa** e informe a data de término: ele continua no histórico, sem ser apagado.

---

## 7. Nova consulta

Use o menu **Nova consulta**, o botão na ficha do paciente ou **Agendar** num dia da agenda (já vem com a data preenchida).

![Nova consulta](../imagens/07-nova-consulta.png)

### 7.1 Quando e quem

| Campo | Observação |
|---|---|
| **Paciente** * | Lista de pacientes ativos. Ao escolher, o valor da sessão é preenchido. |
| **Data** * / **Hora** * | Até 2 anos à frente. Não pode haver outra sessão (não cancelada) no mesmo dia e horário. |
| Duração | Em minutos (padrão 50). |
| Status | Agendada, Realizada, Faltou ou Cancelada. |
| **Repetir semanalmente** | Só na criação. Cria automaticamente as próximas sessões semanais, no mesmo horário (3, 7, 11, 15 ou 23 semanas a mais). Datas com conflito de horário são puladas e informadas na mensagem. |

### 7.2 Pagamento

- **Valor (R$)** e **Forma de pagamento** (Pix, Dinheiro, Cartão débito, Cartão crédito, Transferência, Convênio).
- **Pagamento recebido:** ao marcar, o valor é **lançado automaticamente no caixa**. Ao desmarcar, o lançamento é removido.

### 7.3 Evolução / anotações da sessão

Texto livre do prontuário (até 20.000 caracteres): temas trabalhados, intervenções, encaminhamentos, combinados para a próxima sessão.

### 7.4 Regras importantes

- Sessão com **data futura** não pode ser marcada como *Realizada* nem *Faltou*.
- Sessão **cancelada** não pode constar como paga (ao cancelar, o pagamento é desfeito e sai do caixa).
- Para marcar como paga, o **valor precisa ser maior que zero**.

---

## 8. Agenda

![Agenda semanal](../imagens/02-agenda.png)

- Mostra a **semana de segunda a domingo**, com o dia de hoje destacado.
- Navegação: **Anterior**, **Hoje**, **Próxima** ou escolha uma data no calendário.
- Cada sessão aparece com hora, paciente (na cor dele) e status. Clique nela para abrir.
- **Confirmar** — abre o WhatsApp do paciente com mensagem de confirmação da sessão.
- **+ Agendar** (rodapé de cada dia) — abre uma nova consulta já com aquela data.
- Legenda de cores dos status no fim da página.

---

## 9. Pagamentos e fluxo de caixa

![Fluxo de caixa](../imagens/08-fluxo-de-caixa.png)

### 9.1 Como os pagamentos de sessão entram no caixa

Você **não precisa lançar sessões manualmente**. Sempre que uma sessão é marcada como paga (pelo botão **Recebi** ou pela caixa **Pagamento recebido**), o sistema cria uma **entrada** no caixa com a descrição "Sessão – Nome do paciente" e a etiqueta *sessão*.
Se o pagamento for desmarcado, a sessão cancelada ou excluída, o lançamento correspondente é removido.

### 9.2 Lançamentos manuais

Use **Novo lançamento** para tudo que não é sessão:

| Campo | Observação |
|---|---|
| **Tipo** | Entrada ou Saída. |
| **Data** | Até 1 ano à frente. |
| **Categoria** | Entradas: Consulta, Avaliação, Palestra, Outros. Saídas: Aluguel, Supervisão, Material, Impostos, Marketing, Cursos, Outros. |
| **Descrição** | Obrigatória (mínimo 3 caracteres). |
| **Valor** | Maior que zero. |
| Forma | Forma de pagamento. |

### 9.3 Leitura do mês

- **Saldo anterior** — acumulado de todos os meses anteriores.
- **Entradas** e **Saídas** do mês.
- **Resultado do mês** (entradas − saídas) e **saldo final**.
- Troque o mês pelas setas ou pelo seletor de mês.

**Excluir um lançamento** (ícone de lixeira): se ele for de uma sessão, a sessão volta a constar como **não paga**.

---

## 10. Relatórios

![Relatórios](../imagens/09-relatorios.png)

| Relatório | Para que serve |
|---|---|
| Entradas × saídas por mês (12 meses) | Ver a evolução financeira e a sazonalidade |
| Sessões realizadas por mês | Volume de atendimentos |
| Comparecimento no ano | Percentual de presença e distribuição de status (realizadas, faltas, cancelamentos) |
| Recebimentos por forma | Quanto entrou por Pix, cartão, dinheiro etc. |
| Despesas por categoria | Onde está o maior custo |
| Pacientes com mais sessões (ano) | Quem teve mais atendimentos no ano |
| Inadimplência | Sessões realizadas e não pagas, de qualquer data, agrupadas por paciente |

Use o botão **Imprimir** para gerar uma versão em papel ou PDF (o menu e os botões não saem na impressão).

---

## 11. Configurações, backup e restauração

![Configurações](../imagens/10-configuracoes.png)

### 11.1 Banco de dados

Mostra onde está o arquivo (`C:\PSI\dados\psi.db`), o tamanho e a quantidade de registros de cada tipo.

### 11.2 Backups

- **Automático:** toda vez que o sistema é aberto, uma cópia é salva em `C:\PSI\backups` (`psi_AAAAMMDD_HHMMSS.db`). São mantidas as **30 mais recentes**.
- **Manual:** botão **Fazer backup agora** (gera `manual_...db`, que não é apagado automaticamente).
- **Antes de zerar:** uma cópia `antes_zerar_...db` é criada automaticamente.

> **Importante:** o backup fica no mesmo computador. Se o computador quebrar ou for roubado, os dados se perdem. **Copie a pasta `C:\PSI\backups` regularmente para um pendrive ou nuvem com criptografia.**

### 11.3 Restaurar um backup

1. **Feche o sistema** (janela preta).
2. Abra `C:\PSI\backups` e escolha o arquivo pela data/hora.
3. Copie-o para `C:\PSI\dados`.
4. Renomeie o arquivo atual `psi.db` (ex.: `psi_antigo.db`) e depois renomeie a cópia para **`psi.db`**.
5. Abra o sistema novamente pelo `iniciar.bat`.

### 11.4 Zerar banco de dados

Útil, por exemplo, depois de testar com os dados de exemplo.

- **Apagar tudo** — pacientes, sessões, anotações, medicações e caixa. O sistema volta ao estado de recém-instalado.
- **Apagar só o financeiro** — remove todos os lançamentos do caixa e desmarca o "pago" das sessões. Pacientes, sessões e anotações são mantidos.

Para confirmar é preciso **digitar ZERAR** (em maiúsculas). Uma cópia de segurança é feita antes.

### 11.5 Recuperação automática do banco

Se o arquivo `psi.db` for apagado, movido, ficar vazio ou corrompido, o sistema **não trava**: ele cria um banco novo automaticamente e avisa na tela.

![Banco recriado](../imagens/12-banco-recriado.png)

- Se o arquivo estava **corrompido**, ele é preservado como `dados\psi_corrompido_<data>.db`.
- Se faltava apenas alguma tabela, ela é recriada **sem apagar os demais dados**.
- Ao ver esse aviso sem ter feito nada de propósito, **restaure o último backup** (item 11.3).

---

## 12. Regras de validação

O sistema não grava dados em branco ou inconsistentes. Quando algo está errado, aparece uma mensagem vermelha no topo e **cada campo com problema fica destacado com a explicação**. O que já foi digitado é mantido.

![Validação](../imagens/11-validacao.png)

| Dado | Regra |
|---|---|
| Nome | Mínimo de 3 caracteres; não repete nome + data de nascimento de outro paciente |
| CPF | Dígitos verificadores corretos; não pode pertencer a outro paciente |
| Telefone | DDD válido e 10 ou 11 dígitos |
| E-mail | Formato válido (nome@provedor.com.br) |
| Contato | Pelo menos telefone **ou** e-mail |
| Datas | Nascimento não pode ser futuro; término ≥ início |
| Valores | Numéricos e não negativos |
| Agenda | Sem duas sessões no mesmo dia e horário |
| Status × pagamento | Sessão futura não pode ser realizada/falta; cancelada não pode ser paga; paga precisa de valor |
| Textos | Espaços extras e caracteres invisíveis são removidos automaticamente |

---

## 13. Rotina recomendada

**Todo dia**

1. Abra o sistema pelo `iniciar.bat` (o backup automático é feito nessa hora).
2. Na tela **Início**, confira as sessões de hoje.
3. Após cada atendimento: marque **Realizada** ou **Faltou**, registre o pagamento com **Recebi** e escreva a **Evolução**.

**Toda semana**

- Na **Agenda**, confira a semana seguinte e use **Confirmar** para enviar a confirmação por WhatsApp.
- Confira o bloco **Sessões realizadas sem pagamento** no Início.

**Todo mês**

- Lance as despesas fixas no **Caixa** (aluguel, supervisão, impostos…).
- Confira o **Resultado do mês** e os **Relatórios**.
- **Copie a pasta `backups` para um pendrive ou nuvem criptografada.**

---

## 14. Dúvidas frequentes e problemas

**Ao abrir o `iniciar.bat` aparece [ERRO] na instalação do Python ou das dependências.**
Verifique a conexão com a internet e abra o `iniciar.bat` de novo — ele continua de onde parou. Se persistir, instale o Python manualmente em <https://www.python.org/downloads/> marcando **"Add Python to PATH"**.

**Apareceu a mensagem "Ambiente virtual danificado... Recriando".**
Normal após atualizar ou desinstalar o Python. O sistema refaz o ambiente sozinho; nenhum dado é afetado.

**O navegador não abriu.**
Abra manualmente o endereço <http://127.0.0.1:5000> com a janela preta aberta.

**A página não carrega ("não é possível acessar este site").**
O sistema está fechado. Abra novamente pelo `iniciar.bat`.

**Apareceu "Banco de dados não encontrado — um banco novo e vazio foi criado".**
O arquivo `dados\psi.db` foi apagado ou movido. Se havia dados, restaure o backup mais recente (seção 11.3).

**Não consigo marcar a sessão como Realizada.**
A data da sessão é futura. Corrija a data ou aguarde o dia da sessão.

**Não consigo agendar num horário.**
Já existe outra sessão (não cancelada) nesse dia e horário. A mensagem informa com qual paciente.

**O paciente não aparece na lista de Nova consulta.**
Ele está **Inativo**. Edite o cadastro e mude a situação para Ativo.

**Lancei um pagamento errado.**
Abra a sessão e desmarque **Pagamento recebido** (ou exclua o lançamento no Caixa). O caixa e a sessão ficam coerentes automaticamente.

**Posso usar em outro computador da rede ou no celular?**
Não. Por segurança, o sistema só aceita acesso do próprio computador onde está instalado.

---

## Privacidade e sigilo

- Os dados ficam **somente neste computador** (`C:\PSI\dados`); nada é enviado para a internet.
- Prontuário psicológico é **dado pessoal sensível** (LGPD) e deve ser guardado por, no mínimo, **5 anos** (Resolução CFP nº 001/2009).
- Proteja o computador com senha, mantenha os backups em local seguro e criptografado e não compartilhe a pasta `C:\PSI`.
