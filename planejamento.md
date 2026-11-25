# Planejamento — Duno / Regra da Casa (Trabalho A2)

Plano em etapas para levar o código atual do repositório ao backlog do
documento *"Regra da Casa — Backlog do MVP e guia de aplicação no Jira"*,
sem perder o que o Trabalho A2 de Arquitetura e Projeto de Software avalia
(Flask, Clean Architecture, SOLID, testes de use cases, PEP-8, uso de IA).

**Base:** o [README.md](README.md) descreve o estado atual do projeto
(histórias HU1–HU6, telas 1–7, arquitetura, tabela SOLID, testes e uso de
IA). Este planejamento parte dele e **não o substitui**: cada etapa diz que
seção do README precisa ser atualizada, para que o README continue sendo o
documento de entrega do A2.

Cada etapa traz: objetivo, itens do backlog que cobre, o que muda no código,
critério de pronto e o **prompt** para colar no assistente de IA (Claude
Code ou similar). As etapas são pequenas de propósito: uma etapa = uma
sessão = um commit (ou PR) revisado por outra pessoa do grupo.

---

## 1. Resumo executivo

- O repositório **já atende boa parte do A2**: 6 histórias, 3 entidades,
  camadas `domain/ → use_cases/ → infra/ → app/`, portas em
  `use_cases/portas.py`, composition root em `app/container.py`, 97 testes e
  flake8 configurado (segundo o README).
- O que falta é **alinhar regras e números ao backlog** da Sprint 1 e
  Sprint 2 (perfil com avatar, código de 6 caracteres, salas de até 10,
  dois baralhos, expiração de sala, tempo real) e **implementar as regras da
  casa**, que são o diferencial do produto.
- A ordem proposta segue as dependências do backlog: decisões → domínio →
  Sprint 1 (H01, H03, H04, H05, EN01) → Sprint 2 (EN02, H07–H09, EN03) →
  acúmulo (F04) → fechamento da entrega A2.

## 1.1 Linha de base: o que o README já documenta

Resumo do [README.md](README.md), conferido contra o código em 21/11/2026.

**Histórias atuais e correspondência com o backlog**

| README | História atual | Casos de uso (existem no código) | Telas | Backlog |
| ------ | -------------- | -------------------------------- | ----- | ------- |
| HU1 | Entrar com um apelido | `EntrarJogador` | 1 | **H01** (falta avatar e limite de 15) |
| HU2 | Criar sala ou entrar por código | `CriarPartida`, `EntrarNaPartida`, `SairDaPartida`, `ConsultarLobby` | 2, 3 | **H03**, **H04**, parte de H06 |
| HU3 | Anfitrião inicia a partida | `IniciarPartida`, `AdicionarRobo` | 3 | **H05** (robô não está no backlog) |
| HU4 | Jogar carta válida ou comprar | `JogarCarta`, `ComprarCarta`, `ExecutarJogadasDosRobos` | 4, 5 | **H07**, **H08**, **H09**, **H10** (tela 5 = escolher cor) |
| HU5 | Avisar "Duno!" com uma carta | `AvisarDuno` | 4 | **H11** |
| HU6 | Ver resultado e histórico | `ConsultarHistorico`, `ObterPartida` | 6, 7 | **H12** (histórico não está no backlog) |

Consequência: boa parte da Sprint 2 do backlog (H07–H12) **já existe** e
precisa só ser conferida e testada contra os critérios (Etapa 7). O
esforço novo está na Sprint 1 (perfil, código, 10 jogadores, 216 cartas,
tempo real) e nas regras da casa.

**Itens do README que não estão no backlog** — decidir na Etapa 0 se ficam:
lobby de salas públicas (tela 2), jogadores robôs (útil para a demonstração
de 7 minutos) e histórico de partidas (tela 7).

**O que o README já garante para o A2 e deve ser preservado**

| Critério do A2 | Evidência no README hoje | Cuidado durante as etapas |
| -------------- | ------------------------ | ------------------------- |
| ≥ 4 histórias, ≥ 2 entidades (4,0) | HU1–HU6; `Jogador`, `Partida`, `Carta` | Não remover HU sem repor |
| Clean Architecture (2,0) | Seção "Arquitetura" e regra de dependência | Portas novas (`Relogio`, `Sorteador`, `NotificadorSala`) seguem o mesmo padrão de `use_cases/portas.py` |
| SOLID (2,0) | Tabela "SOLID no código" | Acrescentar exemplos novos, sem apagar os atuais |
| Testes de use cases (1,0) | 97 testes, 98% em `domain/` e `use_cases/` (números do README; rodar para confirmar) | Não deixar a cobertura cair abaixo de 80% (DoD) |
| PEP-8 (1,0) | `flake8`, 79 colunas | CI da Etapa 7 passa a verificar sozinho |
| Bônus IA (0,5) | Seção "Uso de IA", 4 pontos de estratégia | Este planejamento é a continuação dessa estratégia (ver Etapa 9) |

**Projeto de telas:** as 7 telas de `docs/telas/` são geradas por
`scripts/gerar_capturas.py`. Toda etapa que muda tela termina regerando as
capturas, e os wireframes do backlog (H01, H03, H04, H05) podem ser essas
mesmas capturas anexadas no Jira.

## 2. Premissas

- Stack obrigatória do A2: Python, Flask, pytest, Git/GitHub. Nada de trocar
  de framework.
- A regra de dependência continua valendo: `domain/` não importa Flask,
  SQLite, `random` nem `datetime.now()` direto; tudo que é externo entra por
  porta (interface).
- Testes de use case usam os fakes de `tests/fakes.py`, nunca SQLite.
- Os números de negócio vêm do backlog (diferenças na seção 3). Quando o código atual
  diverge, **o backlog vence**, salvo decisão diferente registrada pelo
  grupo na Etapa 0.
- Os prompts foram escritos para um assistente com acesso ao repositório.
  Todo código gerado passa por `pytest`, `flake8` e revisão humana antes do
  merge.

## 3. Diferenças entre o código atual e o backlog

Levantamento feito lendo o código em 21/11/2026. Conferir antes de começar.

| Item | Backlog | Código atual | Onde |
| ---- | ------- | ------------ | ---- |
| H01 apelido | 3 a 15 caracteres | 3 a 20 | `domain/jogador.py` |
| H01 avatar | 12 opções, a 1ª pré-selecionada | só cor derivada do id (6 cores) | `app/presenters/avatares.py` |
| H01 perfil | convidado, salvo no dispositivo | sessão Flask | `app/routes/auth_routes.py` |
| H03 código | 6 caracteres, sem 0/O/1/I | 4 caracteres (alfabeto já sem 0/O/1/I/L) | `infra/servicos.py` |
| H03 tamanho | 2 a 10 jogadores | 2 a 6 | `domain/regras.py` |
| H03 expiração | sala sem partida expira em 30 min | não existe | — |
| H04 código | não diferencia maiúsculas | a conferir | `use_cases/entrar_na_partida.py` |
| H05 baralho | 2 baralhos = 216 cartas | 1 baralho = 108 | `domain/baralho.py` |
| H05 1ª carta | só coringa e +4 voltam ao monte | qualquer carta não numérica volta | `Partida._virar_primeira_carta` |
| H05 quem começa | sorteado | sempre o índice 0 (anfitrião) | `Partida.iniciar` |
| EN01 tempo real | WebSocket (WSS), ≤ 500 ms p95 | `meta refresh` de 3–5 s | `app/templates/sala.html`, `mesa.html` |
| EN03 CI/CD | pipeline de integração | não existe | — |
| F04 acúmulo | +2 sobre +2, +4 sobre +2 etc. | +2/+4 fazem o próximo comprar na hora | `Partida._aplicar_efeito` |

## 4. Riscos

| Risco | Impacto | Mitigação |
| ----- | ------- | --------- |
| Tempo real (EN01) é a maior incerteza técnica | Atrasa H03–H05 | Etapa 6 começa por uma versão simples (polling JSON) e só depois WebSocket; a interface de tela não muda |
| Regras da casa ainda não decididas | Retrabalho no domínio | Etapa 0 feita em 21/11/2026; os prompts das Etapas 8 e 8b listam o que ainda precisa ser perguntado ao grupo |
| Regras de reação (corte e 9) dependem de tempo real e de ordem de chegada | Disputas injustas ou estado inconsistente | Etapa 8b só começa depois do WebSocket (6b); ordem de chegada resolvida no servidor (EN04) |
| IA gerar código que fura as camadas | Perde nota em Clean Architecture/SOLID | Todo prompt repete as restrições; Etapa 9 tem prompt de auditoria |
| Mudança de esquema SQLite (avatar, expiração) | Banco local quebra | Script de criação idempotente; apagar o `.db` local em desenvolvimento |
| 216 cartas e até 10 jogadores mudam contas de testes antigos | Testes quebram em massa | Etapa 1 parametriza o baralho e ajusta fábricas de teste primeiro |

## 5. Prompt de contexto (colar no início de toda sessão)

```text
Você está trabalhando no repositório "Duno", Trabalho A2 de Engenharia de
Software: app web em Flask com Clean Architecture, SOLID e pytest.

Leia antes de agir: README.md, planejamento.md, use_cases/portas.py,
app/container.py, domain/partida.py e domain/regras.py.

Regras que valem para toda alteração:
1. Dependências apontam para dentro: app/ e infra/ -> use_cases/ -> domain/.
   domain/ nunca importa flask, sqlite3, random ou datetime.now direto;
   o que for externo entra por porta (ABC) e é ligado em app/container.py.
2. Um caso de uso por arquivo em use_cases/, com método executar().
3. Toda regra de negócio nova tem teste em tests/domain/ ou
   tests/use_cases/, usando os fakes de tests/fakes.py (sem SQLite).
4. PEP-8 com flake8 (máximo 79 colunas, ver setup.cfg).
5. Mensagens ao usuário em português, iguais às do backlog quando ele
   define o texto.
6. O README.md é o documento de entrega. Se a mudança afeta histórias,
   telas, entidades, arquitetura, SOLID ou testes, atualize a seção
   correspondente do README na mesma sessão, preservando o que já está lá.
   Se mudar tela, rode `python scripts/gerar_capturas.py`.
7. Não faça commit nem push. Ao final, rode `pytest` e `flake8`, mostre o
   resultado e liste os arquivos alterados com um resumo de cada mudança.

Se algo do pedido conflitar com essas regras ou com o código existente,
pare e me pergunte antes de implementar.
```

---

## 6. Etapas

### Etapa 0 — Decisões do grupo (sem código)

**Objetivo:** fechar os pontos em aberto do backlog antes de mexer em regra.

Decidir e registrar (pode ser no épico MVP do Jira e numa seção do README):

1. Nome do produto no código e nas telas: manter **Duno** ou trocar para
   **Regra da Casa**? (O backlog usa Regra da Casa; o código usa Duno.)
2. O +2 acumula sobre +2 e os valores somam (+2 seguido de +4 = compra 6)?
3. Como funciona o inverter contra o +2 com só dois jogadores?
4. Penalidade (em cartas) para quem bater por último no 9 ou quebrar o
   silêncio do 7?
5. Depois de um corte, o turno continua a partir de quem cortou?
6. Quantos desenvolvedores de fato? Ajustar a capacidade da Sprint 1.
7. Primeira carta da mesa: seguir o backlog (só coringa e +4 voltam) ou
   manter o comportamento atual (qualquer ação volta)?
8. Itens do README fora do backlog (robôs, lobby público, histórico): ficam
   como estão, entram no backlog do Jira ou saem? Recomendação: manter e
   registrar no Jira, porque já funcionam, têm teste e somam histórias para
   o critério de 4,0 pontos do A2.
9. Numeração das histórias: o README usa HU1–HU6 e o backlog usa H01–H26.
   Recomendação: o README passa a mostrar as duas colunas (ver seção 1.1).

**Atualiza no README:** trocar o aviso "As regras específicas do Duno ainda
serão definidas" pelas regras decididas, e o título se o nome mudar.

**Pronto quando:** as respostas estão escritas e o PO validou.

**Decisões registradas (21/11/2026):**

| # | Decisão |
| - | ------- |
| 1 | O nome continua **Duno**. |
| 7 | Primeira carta: só coringa e +4 voltam ao fundo do monte; carta de ação virada no início vale sem aplicar o efeito (comportamento implementado na Etapa 1). |
| 8 | Robôs, lobby de salas públicas e histórico continuam. |
| 9 | O README mantém HU1–HU6 e ganha a coluna com os IDs do backlog. |
| 2 | O +2 acumula sobre o +2, **somando os valores**, desde que o jogador não tenha comprado carta antes de jogar o +2 na mesma vez. |
| 3 | Inverter contra o +2: a compra **volta para o outro jogador**, o que não jogou o inverter (com dois jogadores, quem jogou o +2). |
| 4 | A **regra do 7 (silêncio) sai do produto**: a aplicação não tem voz. Regra do 9: quem **bater na mesa por último compra 1 carta**. |
| 5 | Depois de um corte, **o turno continua a partir de quem cortou**. |
| 6 | O time tem **5 desenvolvedores** (o backlog supôs 4). |

**Impacto das decisões 4 e 6 no backlog (ajustar no Jira):**

- **H21 "Ficar em silêncio quando sair um 7" sai do backlog.** A feature F06
  passa a cobrir as regras 1 e 5 da casa (corte e 9), não mais a 6.
- **Capacidade da Sprint 1:** os 21 pontos foram calculados para 4
  desenvolvedores. Com 5, a proporção daria cerca de 26 pontos (21 × 5 ÷ 4).
  É só uma estimativa, porque ainda não há velocidade medida: o time pode
  manter os 21 pontos como margem de segurança na primeira sprint ou puxar
  mais um item pequeno, depois de estimá-lo no Planning Poker (candidatos:
  H02 Editar apelido e avatar ou H06 Sair da sala e dono remover jogador).
  A partir da Sprint 2 vale a velocidade real.

**Prompt (opcional, para apoiar a discussão):**

```text
Leia domain/partida.py e domain/regras.py. Para cada pergunta abaixo,
explique em até 5 linhas como o código atual se comporta hoje e qual seria
o impacto de cada resposta possível no domínio (quais métodos mudam, se
cabe numa subclasse de Regras ou exige mexer em Partida). Não altere
arquivos.

Perguntas:
1. +2 acumula sobre +2 e os valores somam?
2. Inverter contra +2 com dois jogadores.
3. Penalidade do 9 e do 7.
4. Turno após um corte.
5. Primeira carta: só coringa/+4 voltam ao monte, ou qualquer ação?
```

---

### Etapa 1 — Domínio configurável (base para H03 e H05) ✅ concluída

**Cobre:** pré-requisito de H03 (até 10 jogadores) e H05 (216 cartas).

**Muda:** `domain/regras.py`, `domain/baralho.py`, `domain/partida.py`,
fábricas e testes.

**Pronto quando:** `Regras` define número de baralhos e máximo de
jogadores; `criar_baralho(2)` devolve 216 cartas com ids únicos; todos os
testes antigos passam ajustados.

**Atualiza no README:** "Entidades" (o baralho deixa de ser de 108 cartas
e passa a ter 2 jogos, 216 cartas).

```text
[cole o prompt de contexto]

Tarefa: tornar o domínio configurável para o backlog da Sprint 1.

1. Em domain/regras.py, adicione em Regras o atributo de classe
   `quantidade_baralhos = 2` e mude `max_jogadores` para 10.
2. Em domain/baralho.py, faça criar_baralho receber `quantidade: int = 1`
   e montar `quantidade` jogos completos de 108 cartas, com ids únicos
   em todo o monte. Atualize a docstring.
3. Em Partida.iniciar, use criar_baralho(self.regras.quantidade_baralhos).
4. Em _virar_primeira_carta, aplique a decisão da Etapa 0 sobre a primeira
   carta. Se não houver decisão, siga o backlog: só CURINGA e
   CURINGA_MAIS_QUATRO voltam ao monte; as demais cartas valem e o efeito
   da primeira carta NÃO é aplicado (registre isso num comentário).
5. Ajuste tests/fabricas.py, tests/fakes.py e os testes que dependiam de
   108 cartas ou de no máximo 6 jogadores.

Testes novos obrigatórios:
- criar_baralho(1) tem 108 cartas e criar_baralho(2) tem 216, ids únicos.
- Uma partida com N jogadores (N = 2 e N = 10) começa com
  monte == 216 - 7*N - 1 cartas.
- Primeira carta curinga ou +4 volta ao monte e outra é virada (use um
  embaralhador determinístico).
```

---

### Etapa 2 — H01 Criar perfil com apelido e avatar (3 pts) ✅ concluída

**Muda:** entidade `Jogador` (novo atributo `avatar`), use case
`EntrarJogador`, repositório SQLite, rota/template de entrada, presenter de
avatares.

**Pronto quando:** os 5 critérios de aceitação da H01 passam e há teste de
use case para apelido curto, longo e com caractere inválido.

**Parte de:** HU1 do README (tela 1, "Entrar").
**Atualiza no README:** linha HU1 da tabela de histórias (passa a citar
avatar), captura `01-entrar.png`.

```text
[cole o prompt de contexto]

Tarefa: implementar a história H01 do backlog.

História: Como jogador, quero criar um perfil com apelido e avatar, para que
meus amigos me reconheçam na sala.

Regras de negócio:
- Apelido de 3 a 15 caracteres, só letras, números e "_".
- O apelido não precisa ser único; o jogador é identificado por id interno.
- Avatar escolhido entre 12 opções predefinidas; a primeira vem selecionada.
- Com perfil salvo, o jogo abre direto na tela inicial.
- No MVP o perfil é de convidado (sem e-mail e senha) e fica salvo no
  dispositivo: use cookie de sessão permanente do Flask.

Critérios de aceitação (Dado/Quando/Então):
1. Primeira abertura -> vejo a tela de criação de perfil.
2. Apelido válido + avatar + "Salvar" -> perfil criado, vou para a tela
   inicial.
3. Apelido com menos de 3 ou mais de 15 caracteres -> mensagem de erro e o
   perfil não é criado.
4. Apelido com espaço ou caractere especial -> mensagem com os caracteres
   permitidos (validação também no cliente, ao digitar).
5. Perfil já salvo -> abro direto na tela inicial.

Wireframe: campo de apelido com contador de caracteres, grade 4 x 3 de
avatares e botão "Salvar" desabilitado até o apelido ser válido.

Pontos de atenção:
- Hoje EntrarJogador busca por apelido e reaproveita o jogador. Como o
  apelido deixa de ser único, avalie se buscar_por_apelido continua
  necessário; se remover, remova também da porta e das implementações.
  Explique a decisão antes de aplicar.
- O avatar é dado do domínio (um identificador, ex.: inteiro 0–11 validado
  na entidade). Cores/ícones de cada avatar ficam no presenter.
- Atualize o esquema SQLite em infra/db/database.py e o repositório.
- Atualize a tela do README e a tabela de histórias se o nome mudar.
```

---

### Etapa 3 — H03 Criar sala privada com código (3 pts) ✅ concluída

**Muda:** `infra/servicos.py` (código de 6), nova porta `Relogio`,
`Partida` (expiração), use case novo `EncerrarSalasExpiradas`, template da
sala.

**Pronto quando:** código de 6 caracteres único entre salas ativas; sala
sem partida há 30 min é encerrada; testes do domínio usam relógio fake.

**Parte de:** HU2 do README (telas 2 e 3).
**Atualiza no README:** linha HU2 (novo caso de uso
`EncerrarSalasExpiradas`), tabela SOLID (porta `Relogio` como exemplo de
DIP e ISP), capturas `02-partidas.png` e `03-sala-de-espera.png`.

```text
[cole o prompt de contexto]

Tarefa: implementar a história H03 do backlog.

História: Como jogador, quero criar uma sala privada e compartilhar um
código, para jogar só com meus amigos.

Regras de negócio:
- Código de 6 caracteres, letras maiúsculas e números, sem 0, O, 1 e I.
- Código único entre as salas ativas (não finalizadas/expiradas).
- Quem cria é o dono. A sala aceita de 2 a 10 jogadores.
- Sala sem partida iniciada expira após 30 minutos.

Critérios de aceitação:
1. Tela inicial + "Criar sala" -> sala criada, vejo o código e apareço como
   dono.
2. "Copiar código" -> código vai para a área de transferência e vejo
   confirmação.
3. Sala de espera mostra lista de jogadores (avatar + apelido) e contador
   de vagas (ex.: 1/10).
4. Sala aberta há 30 min sem partida -> encerrada; jogadores voltam à tela
   inicial com aviso.

Wireframe: código em destaque, botões "Copiar" e "Compartilhar", lista de
jogadores, contador de vagas, botão "Iniciar partida" só para o dono.

Como implementar respeitando as camadas:
- Mude o tamanho padrão em GeradorCodigoAleatorio para 6.
- Crie a porta `Relogio` (método agora() -> datetime) em use_cases/portas.py
  ou domain/, implementação real em infra/ e fake em tests/fakes.py.
  Partida não pode chamar datetime.now() para decidir expiração: o tempo
  atual entra como parâmetro (ex.: partida.expirada(agora)).
- Adicione o status EXPIRADA (ou equivalente) em StatusPartida.
- Crie o use case EncerrarSalasExpiradas. Ele roda de forma preguiçosa ao
  abrir o lobby/sala (não precisa de agendador). Justifique a escolha num
  comentário curto.
- Decida com base no código se `privada` continua opcional ou se toda sala
  passa a ser privada (o backlog só fala em sala privada). Pergunte se não
  estiver claro.

Testes obrigatórios: código com 6 caracteres e alfabeto válido; sala com
29 min não expira e com 30 min expira (relógio fake); sala com partida
iniciada nunca expira; criar sala com max_jogadores 11 falha.
```

---

### Etapa 4 — H04 Entrar na sala pelo código (2 pts, referência) ✅ concluída

**Pronto quando:** as 4 mensagens de erro aparecem com o texto exato do
backlog e o código é aceito em minúsculas.

**Parte de:** HU2 do README (`EntrarNaPartida`, tela 2).
**Atualiza no README:** só a captura, se a tela mudar.

```text
[cole o prompt de contexto]

Tarefa: alinhar a história H04 ao backlog. Boa parte já existe em
use_cases/entrar_na_partida.py; altere só o necessário.

Regras:
- O código não diferencia maiúsculas de minúsculas (normalize no use case
  ou no repositório, e diga onde e por quê).
- Não é possível entrar em sala cheia nem com partida em andamento.
- A lista de jogadores é atualizada para todos da sala (a atualização em
  tempo real é a Etapa 6; aqui basta o estado estar correto).

Mensagens exatas:
- Código inexistente: "Sala não encontrada"
- Sala com 10 jogadores: "Sala cheia"
- Partida em andamento: "Partida em andamento, aguarde a próxima"

Wireframe: tela inicial com campo de código de 6 caracteres, botão "Entrar"
e, ao lado, "Criar sala"; erros abaixo do campo.

Testes de use case para os 4 cenários (válido, inexistente, cheia, em
andamento) e para código digitado em minúsculas.
```

---

### Etapa 5 — H05 Iniciar a partida e receber as cartas (5 pts) ✅ concluída

**Pronto quando:** dono inicia com ≥ 2 jogadores, quem começa é sorteado
via porta, cada jogador só vê as próprias cartas.

**Parte de:** HU3 do README (`IniciarPartida`, telas 3 e 4).
**Atualiza no README:** tabela SOLID (porta `Sorteador`, se criada), seção
"Testes" (o embaralhador determinístico passa a sortear também), captura
`04-mesa-de-jogo.png`.

```text
[cole o prompt de contexto]

Tarefa: alinhar a história H05 ao backlog.

Regras de negócio:
- Só o dono inicia; mínimo de 2 jogadores.
- Dois baralhos (216 cartas) embaralhados no servidor (feito na Etapa 1).
- 7 cartas por jogador.
- Primeira carta: regra da Etapa 1.
- Ordem dos jogadores = ordem de entrada; QUEM COMEÇA É SORTEADO.
- Cada jogador vê só as próprias cartas; dos adversários, só a quantidade.

Critérios de aceitação:
1. Dono com >= 2 jogadores + "Iniciar partida" -> todos vão para a mesa
   com 7 cartas.
2. Sozinho na sala -> botão desabilitado com a dica "Mínimo de 2 jogadores".
3. Não sou dono -> não vejo o botão e vejo "Aguardando o dono iniciar".
4. Primeira carta coringa ou +4 -> volta ao monte e outra é virada.
5. Partida começou -> vejo minhas cartas, a quantidade de cada adversário e
   o destaque de quem joga primeiro.
6. Com N jogadores, monte = 216 - 7*N - 1.

Como implementar:
- O sorteio de quem começa NÃO pode usar random dentro do domínio. Estenda
  a porta Embaralhador ou crie uma porta `Sorteador` (avalie qual respeita
  melhor ISP e explique), com fake determinístico nos testes.
- Confira em app/presenters/mesa.py que o modelo de tela de um jogador não
  carrega as cartas dos outros (requisito de segurança do DoD). Escreva um
  teste que prove isso.
```

---

### Etapa 6 — EN01 Servidor de partidas em tempo real (8 pts) ✅ concluída (6a e 6b)

**Como o 6a foi feito (21/11/2026):** em vez de cada caso de uso chamar
o `NotificadorSala`, o repositório de partidas é envolvido por um
decorador (`use_cases/notificacao.py`) que avisa a sala a cada `salvar`.
Nenhum caso de uso mudou, e o 6b só troca o `NotificadorNulo` pelo de
WebSocket no container. O sinal de presença é gravado no máximo a cada
15 s por jogador, para a consulta de versão não virar uma escrita por
segundo no SQLite.

**Limitações conhecidas do 6a:** a consulta a cada 1 s não cumpre os
500 ms do DoD; navegadores reduzem timers de abas em segundo plano, o
que pode marcar como desconectado quem só trocou de aba por muito
tempo.

**Como o 6b foi feito (21/11/2026):** `NotificadorWebSocket`
(`infra/notificador_websocket.py`) guarda um canal por tela aberta, sob o
código da sala, e substitui o `NotificadorNulo` no container. A rota
`/partidas/<id>/ws` (`app/routes/tempo_real_routes.py`) verifica login,
participação e WSS **antes** de aceitar a conexão. O sinal de presença
passa a ir pelo canal a cada 10 s, e a consulta a cada segundo fica como
alternativa quando o WebSocket não abre. Um teste de ponta a ponta com
servidor e clientes reais confere os 500 ms, o isolamento entre salas e a
recusa de WS sem TLS.

**Riscos que continuam:** os canais ficam na memória de um processo
(produção com um worker e threads; para escalar, Redis pub/sub); abas em
segundo plano por muito tempo podem ter o sinal de presença atrasado pelo
navegador.

**Objetivo técnico:** substituir o `meta refresh` por atualização imediata
da sala e da mesa.

**Decisão recomendada (validar com o grupo):** fazer em dois passos.
1. **6a — Polling leve:** endpoint JSON `GET /salas/<codigo>/versao` que
   devolve um número de versão; o navegador consulta a cada ~1 s e recarrega
   o trecho da tela só quando a versão muda. Simples, testável, sem
   dependência nova. Não cumpre os 500 ms p95 do DoD.
2. **6b — WebSocket com `flask-sock`:** o servidor avisa "versão mudou" pelo
   canal da sala. Cumpre o requisito de desempenho; WSS depende de HTTPS no
   ambiente de homologação (proxy reverso com TLS).

Alternativa: Flask-SocketIO (mais recursos, mais dependências e mais
complexo de testar). Para o escopo do A2, `flask-sock` é suficiente.

**Pronto quando:** os 4 critérios do EN01 passam (eventos isolados por sala,
desconexão após 60 s avisada aos demais, conexão sem criptografia recusada
em produção) — a recusa de WS sem TLS é configuração de infraestrutura e
deve ser documentada, não só codificada.

**Atualiza no README:** "Como rodar" (nova dependência, se 6b), seção
"Arquitetura" (o WebSocket é *framework & driver*; a porta
`NotificadorSala` fica em `use_cases/portas.py`), tabela SOLID (OCP: o
notificador nulo é trocado pelo de WebSocket sem mexer nos use cases).

```text
[cole o prompt de contexto]

Tarefa: implementar o enabler EN01 em dois passos. Faça SÓ o passo 6a nesta
sessão e me mostre antes de seguir.

Objetivo: comunicação em tempo real entre jogadores de uma sala.
Regras técnicas:
- O servidor é a única fonte da verdade do estado da sala e da partida.
- Eventos de uma sala só chegam aos jogadores daquela sala.
- Jogador sem resposta por 60 s é considerado desconectado e os demais
  são avisados.

Passo 6a (agora):
1. Adicione à Partida um contador `versao` que aumenta a cada mudança de
   estado (entrada, saída, início, jogada, compra). Persistir no SQLite.
2. Crie a porta `NotificadorSala` (método notificar(codigo, versao)) com
   implementação nula por enquanto, chamada pelos use cases que alteram a
   partida. Isso prepara o passo 6b sem mexer nos use cases de novo (OCP).
3. Crie a rota GET /salas/<codigo>/versao (JSON) acessível só a quem está
   na sala.
4. Troque o meta refresh de sala.html e mesa.html por um script pequeno
   (sem framework JS) que consulta a versão e recarrega a página quando ela
   muda.
5. Registre `ultimo_sinal` por participante (via Relogio da Etapa 3);
   participante sem sinal há 60 s aparece como desconectado.

Passo 6b (próxima sessão, não faça agora): implementar NotificadorSala com
flask-sock, um canal por sala, e o cliente trocar polling por WebSocket
com fallback para polling.

Testes: versão aumenta a cada comando; rota de versão recusa quem não está
na sala; participante sem sinal há 61 s é marcado desconectado (relógio
fake); jogadores da sala B não são notificados por mudanças da sala A
(notificador fake que registra chamadas).
```

---

### Etapa 7 — Sprint 2: EN02, H07, H08, H09 e EN03 ✅ concluída

A mecânica básica já existe (`RegrasClassicas`, `jogar_carta`,
`comprar_carta`, inverter e pular). Pela seção 1.1, as HU4, HU5 e HU6 do
README já cobrem H07–H12. O trabalho é **conferir contra o backlog, cobrir
com testes e criar o CI**.

**Atualiza no README:** tabela de histórias (coluna com H07–H12), badge do
CI, números de testes e cobertura.

**7a feita (21/11/2026):** as histórias H07 a H12 já existiam. Faltavam
testes para: monte e descarte vazios e +2 com o monte acabando (H08);
pular com 2 jogadores e a vez no sentido invertido (H09); +4 sem cor
(H10); aviso com 2 cartas fora da vez (H11); a tela de resultado (H12);
e a validação pela rota (EN02). Um teste revelou um defeito na rota de
jogar: quem estava fora da vez e escolhia um curinga era levado à tela de
escolher a cor antes de a jogada ser recusada. Corrigido; o servidor já
recusava a jogada no fim.

**Prompt 7a — Conferência das regras básicas:**

```text
[cole o prompt de contexto]

Tarefa: conferir as histórias da Sprint 2 contra o código, sem implementar
regras da casa ainda.

- EN02 Motor de regras e validação de jogadas: toda jogada é validada no
  servidor (domínio), nunca só no cliente.
- H07 Jogar carta compatível por cor, número ou símbolo.
- H08 Comprar carta do monte (inclusive quando o monte acaba e o descarte
  é reembaralhado).
- H09 Jogar inverter e pular (inclusive com 2 jogadores).
- H10 Jogar coringa e +4 escolhendo a cor (tela 5 do README).
- H11 Avisar última carta e ser penalizado se esquecer (HU5, AvisarDuno).
- H12 Vencer a partida e ver o resultado (HU6, tela 6).

Use a tabela de histórias do README como ponto de partida: para cada
HU do README, diga a quais IDs do backlog ela corresponde.

Para cada história: liste os testes existentes que a cobrem, aponte
lacunas e escreva os testes que faltam. Só altere código de produção se um
teste revelar um defeito; nesse caso, explique o defeito antes de corrigir.
Ao final, rode `pytest --cov=domain --cov=use_cases` e mostre a cobertura.
```

**Prompt 7b — EN03 Pipeline de CI:**

```text
[cole o prompt de contexto]

Tarefa: criar o enabler EN03, pipeline de integração contínua no GitHub
Actions.

Crie .github/workflows/ci.yml que, em push e pull_request para main:
1. Usa Python 3.12 com cache de pip.
2. Instala requirements.txt.
3. Roda flake8.
4. Roda pytest com cobertura em domain/ e use_cases/ e falha se ficar
   abaixo de 80% (--cov-fail-under=80, alinhado ao DoD).

Use permissões mínimas (permissions: contents: read) e versões fixas das
actions. Não inclua deploy nem segredos. Explique como ver o resultado no
GitHub e adicione o badge do workflow no README.
```

---

### Etapa 8 — F04 Acúmulo de compra (H13–H16) ✅ concluída

**Decisões tomadas antes de implementar (21/11/2026):**

| Pergunta | Decisão |
| -------- | ------- |
| O +4 também soma? | Sim: +2 seguido de +4 obriga o seguinte a comprar 6. |
| O inverter devolve o total? | Sim, o total acumulado volta para quem passou a compra. |
| Quem recebe de volta pode responder? | Sim, com +2, +4 ou inverter; o inverter só vale na mesma cor da carta anterior. |
| Pular contra o +2? | Passa a compra ao jogador seguinte (com 2 jogadores, volta para quem jogou o +2). |

**Como ficou:** `RegrasDaCasa` (subclasse de `RegrasClassicas`) decide
quais cartas respondem à compra; `Partida` guarda `compra_acumulada` e
quem passou a compra. As regras de cada sala são gravadas com a partida,
e as salas novas usam `RegrasDaCasa` (escolha no container). Contra um
+4, inverter e pular não valem (o backlog só os prevê contra o +2); +4
sobre +4 vale, porque o +4 é curinga. Como comprar encerra a vez, a
condição "não ter comprado antes de jogar o +2" é garantida.

**Depende de:** respostas da Etapa 0 (perguntas 2 e 3).

**Abordagem:** nova estratégia `RegrasDaCasa(Regras)`; a pilha de compra
acumulada vira estado da `Partida` (`compra_acumulada`). É o melhor exemplo
de OCP do trabalho — vale mostrar na apresentação. É exatamente o que a
tabela SOLID do README já promete: "as regras do Duno entram como nova
subclasse, sem mexer em `Partida`". Se o desenho exigir mexer em `Partida`,
o README precisa explicar por quê.

**Atualiza no README:** nova HU (ex.: HU7 — acúmulo de compra, H13–H16),
linha "O" da tabela SOLID apontando para `RegrasDaCasa`, remoção do
marcador `[A DEFINIR]` nas telas.

```text
[cole o prompt de contexto]

Tarefa: implementar a feature F04 (acúmulo de compra) conforme as decisões
do grupo abaixo.

Decisão 2: o +2 acumula sobre o +2 e os valores somam (+2 sobre +2 obriga o
próximo a comprar 4, e assim por diante), desde que o jogador não tenha
comprado carta antes de jogar o +2 na mesma vez.
Decisão 3: inverter contra o +2 faz a compra voltar para o outro jogador,
o que não jogou o inverter (com dois jogadores, quem jogou o +2).

Pontos que as decisões não fecham e que você deve me perguntar antes de
implementar (não decida sozinho):
- Quando a compra volta pelo inverter, o valor acumulado volta inteiro?
- Quem recebe a compra de volta pode responder de novo (outro +2 ou outro
  inverter) ou é obrigado a comprar?
- Com 3 ou mais jogadores, "o outro jogador" é quem jogou o último +2?

Histórias:
- H13 Acumular +2 sobre +2.
- H14 Jogar +4 sobre +2 de qualquer cor.
- H15 Jogar +2 sobre +4 só na cor escolhida.
- H16 Usar inverter ou pular da mesma cor contra o +2.

Antes de codar, proponha o desenho e espere minha aprovação:
1. Quais métodos novos entram em Regras (ex.: pode_responder_compra) e
   como RegrasClassicas continua com o comportamento atual (sem acúmulo).
2. Onde fica o estado `compra_acumulada` em Partida e quando zera.
3. O que acontece quando o jogador da vez não tem resposta: compra o total
   acumulado e perde a vez.
4. Como a regra é escolhida por sala (por enquanto fixa no container;
   a escolha pelo dono é a H22, Incremento 2).
5. Impacto na serialização (infra/repositories/serializador_partida.py)
   e no robô (domain/robo.py).

Depois da aprovação, implemente com testes de domínio para cada história,
cobrindo fluxo principal, resposta inválida e jogador sem resposta.
```

---

### Etapa 8b — F06 Regras de reação: corte e 9 (EN04, H19, H20) ✅ concluída

**Decisões tomadas antes de implementar (21/11/2026):**

| Pergunta | Decisão |
| -------- | ------- |
| Tempo para bater no 9 | 5 segundos. |
| Quem compra se alguém não bate | Cada um que não bateu compra 1; se todos bateram, só o último compra 1. |
| Corte na janela do 9 | Só depois de bater na mesa. |
| Corte com +2 acumulado | Vale com +2 idêntico, e o valor soma. |
| Como garantir a ordem de chegada (EN04) | Trava por sala. |

**Como ficou:** `Partida.cortar` é separado de `jogar_carta` (a
validação de vez das jogadas normais não mudou) e `RegrasDaCasa` decide
o que corta. A janela do 9 segura a partida até todos baterem ou o
tempo acabar; os robôs batem na hora, e a tela recarrega ao fim do
tempo para o servidor fechar a janela. A trava por sala
(`app/travas.py`) envolve as rotas da partida e o canal WebSocket; o
teste com 4 batidas simultâneas falha sem ela (10 de 10 execuções) e
passa com ela.

**Riscos que continuam:** a trava vale num processo (como o WebSocket);
a expiração de salas, que mexe em várias salas de uma vez, não passa
pela trava de cada sala, o que deixa uma janela pequena de conflito no
minuto em que uma sala expira.

**Depende de:** Etapa 6b (WebSocket). As duas regras dependem de saber
quem agiu primeiro ou por último; com polling de 1 s a disputa seria
injusta. **H21 (regra do 7) foi retirada** pela decisão 4.

**Abordagem:** as regras de reação são jogadas **fora da vez**, então não
cabem no fluxo atual de `Partida`, que exige a vez em toda jogada. O
servidor ordena as ações pela chegada (EN04) e o tempo entra pela porta
`Relogio` da Etapa 3, nunca por `datetime.now()` no domínio.

**Atualiza no README:** nova HU (ex.: HU8 — regras de reação, H19 e H20),
tabela SOLID se surgir nova estratégia ou porta, captura da mesa.

```text
[cole o prompt de contexto]

Tarefa: implementar a feature F06 (regras de reação) com as decisões do
grupo abaixo. A regra do 7 (H21) NÃO entra: foi retirada do produto.

Decisão 4: quando sai um 9, todos devem "bater na mesa"; quem bater por
último compra 1 carta.
Decisão 5: depois de um corte, o turno continua a partir de quem cortou.

Itens:
- EN04 Resolver jogadas simultâneas no servidor (quem chega primeiro).
- H19 Cortar com carta idêntica (mesma cor e mesmo valor) fora da minha
  vez.
- H20 Bater na mesa quando sair um 9.

Antes de codar, proponha o desenho e espere minha aprovação:
1. Como Partida aceita uma jogada fora da vez (corte) sem enfraquecer a
   validação das jogadas normais. Avalie um método separado
   (ex.: cortar(jogador_id, carta_id)) em vez de relaxar _exigir_vez.
2. Como o domínio representa a "janela do 9": quando abre, quem já bateu,
   como e quando fecha (todos bateram ou acabou o tempo).
3. Quem é "o último" quando alguém não bate dentro do tempo: proponha um
   tempo-limite e me pergunte o valor antes de usar.
4. Se um corte pode acontecer durante a janela do 9 ou durante um acúmulo
   de +2 (Etapa 8), e o que acontece nesses casos. Pergunte-me; não decida.
5. Como o servidor garante a ordem de chegada (EN04) com mais de uma
   requisição ao mesmo tempo: o que fica no domínio e o que fica na
   infraestrutura (ex.: trava por sala no repositório ou no notificador).
6. Impacto no robô (domain/robo.py), na serialização e na tela da mesa
   (botão "Bater na mesa" e aviso de corte).

Depois da aprovação, implemente com testes de domínio cobrindo: corte
válido com o turno seguindo a partir de quem cortou; corte com carta
diferente recusado; 9 com todos batendo e o último comprando 1; 9 com
jogador que não bate até o fim do tempo (relógio fake); duas ações
chegando "ao mesmo tempo" resolvidas pela ordem de chegada.
```

---

### Etapa 9 — Fechamento da entrega A2 ✅ concluída

**Como foi feita (21/11/2026):** a auditoria 9a rodou numa sessão de IA
separada, sem alterar arquivos. Resultado: nenhuma violação da regra de
dependência, nenhum uso de `random`, `datetime.now`, Flask ou SQLite
fora de `infra/` e `app/`, todos os casos de uso com teste isolado,
`flake8` limpo, 277 testes e 99% de cobertura. Ela apontou só
divergências no README (frase desatualizada sobre `[A DEFINIR]`, ordem
HU7/HU8, casos de uso sem menção, `tests/app/` fora da árvore), todas
corrigidas na 9b. Os pontos fracos de SOLID que ela listou (tamanho de
`Partida`, flags das regras lidas em `Partida`, porta
`RepositorioPartidas` com 7 métodos) foram classificados como aceitáveis
e ficaram registrados no README como limites conhecidos.

**Prompt 9a — Auditoria de arquitetura e SOLID (rodar em sessão nova):**

```text
Leia o repositório inteiro, sem alterar nada. Atue como avaliador do
Trabalho A2 (Clean Architecture, SOLID, testes de use cases, PEP-8).

1. Liste todo import que viola a regra de dependência
   (domain -> use_cases/infra/app, use_cases -> infra/app).
2. Liste uso de random, datetime.now, flask ou sqlite3 fora de infra/ e
   app/.
3. Para cada princípio SOLID, aponte 1 exemplo forte e 1 ponto fraco, com
   arquivo e linha.
4. Liste use cases sem teste em tests/use_cases/.
5. Rode flake8 e pytest --cov=domain --cov=use_cases e mostre o resumo.

Classifique cada achado como "corrigir antes da entrega" ou "aceitável".
Não invente problemas: se algo está correto, diga que está.
```

**Prompt 9b — README e uso de IA:**

```text
[cole o prompt de contexto]

Revise o README.md seção por seção, mantendo a estrutura atual (Como
rodar, Histórias de usuário, Projeto de telas, Arquitetura, SOLID no
código, Testes, Uso de IA). Não reescreva do zero; ajuste o que mudou.
- Título e aviso inicial: nome decidido na Etapa 0 e regras da casa
  implementadas (o aviso "ainda serão definidas" sai).
- Histórias: manter HU1..HUn e acrescentar a coluna com os IDs do backlog
  (H01, H03, ...), caso de uso e tela.
- Entidades e arquitetura: incluir portas novas e o canal de tempo real.
- SOLID: manter os exemplos atuais e acrescentar os novos (RegrasDaCasa
  como OCP; Relogio, Sorteador e NotificadorSala como DIP/ISP, se
  existirem). Cada exemplo deve apontar para arquivo real.
- Testes: números atuais de testes e cobertura (rode os comandos; não
  copie os números antigos de 97 testes e 98%).
- Uso de IA: manter os 4 pontos atuais e acrescentar um 5º e um 6º:
  "planejamento por etapas com prompt de contexto fixo (planejamento.md)"
  e "auditoria independente da arquitetura antes da entrega (Etapa 9a)".
  Inclua exemplos do que a IA errou e foi corrigido — pergunte-me esses
  exemplos; não invente.
Regere as capturas com scripts/gerar_capturas.py se as telas mudaram.
```

**Checklist final do A2:**

- [ ] ≥ 4 histórias implementadas e ≥ 2 entidades (critério de 4,0 pts)
- [ ] Nenhuma violação na auditoria 9a (Clean Architecture, 2,0 pts)
- [ ] Tabela SOLID com exemplos reais (2,0 pts)
- [ ] Todos os use cases com teste isolado de infraestrutura (1,0 pt)
- [ ] `flake8` sem erros (1,0 pt)
- [ ] Seção de uso de IA com estratégia e exemplos verdadeiros (bônus 0,5)
- [ ] CI verde na `main`
- [ ] README atualizado: histórias com IDs do backlog, capturas regeradas,
      números de testes e cobertura conferidos

---

### Leva extra — pedidos do grupo depois da entrega (21/11/2026) ✅ concluída

**Pedidos:** descartar várias cartas (inclusive pular e inverter); toque
duplo para jogar; botão *Descartar* no lugar de *Jogar carta*; penalidade
do Duno! só por denúncia; som e animação para jogada, vez e contagem do 9;
e conferir o jogo no celular.

| Pergunta | Decisão |
| -------- | ------- |
| Quais cartas descartam juntas? | Mesmo valor (mesmo número ou mesma ação), de qualquer cor. |
| Efeitos de ações iguais juntas | Somam (dois pular pulam dois; dois inverter voltam ao sentido; dois +2 valem 4). |
| Até quando denunciar o Duno! | Enquanto a pessoa estiver com 1 carta sem ter avisado. |
| Ajustar para celular junto? | Sim. |

**Como ficou:** `Partida.descartar` (H25) e `Partida.denunciar_duno`, com as
regras ligadas em `RegrasDaCasa` (`permite_descarte_multiplo`,
`duno_por_denuncia`); as regras clássicas não mudaram. A mesa passou a se
atualizar e a enviar jogadas sem recarregar a página, o que mantém o som
liberado durante a partida. Decisões tomadas sem perguntar: contra uma
compra acumulada, inverter e pular valem um por vez; se a primeira carta
tocada só acompanha, a tela põe uma jogável na frente.

**Verificação:** além dos testes automatizados, dois roteiros num navegador
real (Edge sem janela, controlado pelo protocolo de depuração) conferiram
toque duplo, seleção numerada, descarte de várias, curinga com cor na mesa,
denúncia, atualização por WebSocket sem recarregar, contagem do 9 e
ausência de erros de JavaScript. O som não pôde ser ouvido no navegador
sem janela. Uma conferência anterior de "celular" estava errada: o navegador
sem janela não desce abaixo de ~492 px, então as fotos cortavam a página;
as fotos corretas, com a página num quadro de 360 px, mostram que as telas
cabem.

### Leva extra 2: tempo da vez e remover jogadores (25/11/2026) ✅ concluída

**Pedidos:** o anfitrião poder remover jogadores; um tempo para cada
jogada; e tirar da partida quem perde a vez por tempo 2 ou 3 vezes seguidas.

| Pergunta | Decisão |
| -------- | ------- |
| Tempo para jogar | 30 s. Dá para descartar várias cartas e escolher a cor do curinga no celular; com 10 jogadores, uma volta na mesa com todos esgotando o tempo leva 5 min. Com 15 a 20 s, o descarte de várias aperta; com 60 s, a partida arrasta. |
| Quantas vezes seguidas até sair | 3. Com 2, uma queda de conexão mais uma distração já tiram a pessoa; 3 vezes de 30 s dão 90 s de ausência, acima dos 60 s que já marcam *Sem conexão*. |
| O que acontece quando o tempo acaba | Perde a vez e compra como se tivesse comprado (1 carta, ou o total da compra acumulada), para que esperar o tempo acabar não seja um jeito de fugir da compra. |

**Decisões tomadas sem perguntar:** quem é removido (pelo anfitrião ou por
ausência) não pode voltar para a mesma sala, porque senão a remoção não
adiantaria numa sala com código; robôs podem voltar. As cartas de quem sai
vão para o fundo do monte. Se era a vez de quem saiu, a vez passa para o
seguinte no sentido do jogo, e uma compra acumulada contra ele é cancelada.
Se sobrar só uma pessoa, ou só robôs, a partida acaba e vence quem tem menos
cartas. Na janela do 9 e na vez dos robôs, o tempo não conta. Jogar,
comprar, cortar ou bater na mesa zera a contagem de vezes sem jogar.

**Como ficou:** `Partida.expulsar` e `Partida.estourar_tempo_da_vez`, com
os valores em `Regras.tempo_da_vez` e `Regras.faltas_para_remover`; casos
de uso `ExpulsarJogador` e `ControlarTempoDaVez`; rota `POST
/partidas/<id>/remover`; barra de tempo na mesa, botões *Remover* na sala e
na mesa e a tela `removido.html`. `ComprarCarta` passou a receber o
`Relogio`, para marcar o início da vez seguinte.

**Verificação:** 362 testes (49 novos) e `flake8`. Além disso, a mesa foi
aberta num DOM simulado (jsdom), com o `tempo_real.js` da própria página e a
vez reduzida para 6 s só nesse teste: a contagem desceu até zero, a tela pediu
a mesa de novo, o servidor passou a vez três vezes e tirou o jogador, que
passou a ver o aviso de ausência. As imagens de `docs/telas/` não foram
regeneradas (o script precisa de um navegador, que não estava disponível).

## 7. Mapa etapa × Jira

| Etapa | Itens do backlog | Sprint |
| ----- | ---------------- | ------ |
| 0 | Pontos em aberto | antes da Sprint 1 |
| 1 | pré-requisito de H03/H05 (subtarefa técnica) | 1 |
| 2 | H01 | 1 |
| 3 | H03 | 1 |
| 4 | H04 | 1 |
| 5 | H05 | 1 |
| 6 | EN01 | 1 (fazer primeiro o 6a, por dependência) |
| 7 | EN02, H07, H08, H09, EN03 | 2 |
| 8 | H13–H16 (F04) | 3+ |
| 8b | EN04, H19, H20 (F06; H21 retirada) | depois da 6b |
| 9 | entrega A2 | antes do prazo |

Observação: no backlog, EN01 vem primeiro por dependência. Aqui a Etapa 6
fica depois de 2–5 porque o código já tem uma atualização funcional (meta
refresh) e as histórias podem ser entregues sobre ela. Se o grupo preferir
seguir o backlog à risca, inverta a ordem: 1 → 6a → 2 → 3 → 4 → 5 → 6b.

## 8. Próximos passos

1. Fazer a reunião da Etapa 0 e registrar as decisões.
2. Criar no Jira as subtarefas de cada etapa da Sprint 1.
3. Rodar a Etapa 1 numa branch própria e abrir PR para revisão.
4. Seguir uma etapa por vez; não juntar etapas numa sessão só.
