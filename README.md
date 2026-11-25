# Duno

[![CI](https://github.com/lizzienova/EngenhariadeSoftware/actions/workflows/ci.yml/badge.svg)](https://github.com/lizzienova/EngenhariadeSoftware/actions/workflows/ci.yml)

Trabalho 2 de Engenharia de Software: uma aplicação web em **Flask** para
jogar **Duno**, uma variação de jogo de cartas por turnos, construída com
**Clean Architecture**, princípios **SOLID** e testes unitários com **pytest**.

> O jogo usa a mecânica-base (mesma cor, mesmo número/ação ou curinga),
> com dois baralhos (216 cartas), salas de 2 a 10 jogadores e as regras
> da casa: **acúmulo de +2 e +4**, **corte** e **bater na mesa no 9**. As
> regras ficam isoladas em
> `domain/regras.py`; as decisões do grupo e o andamento estão em
> [`planejamento.md`](planejamento.md).

![Mesa de jogo](docs/telas/04-mesa-de-jogo.png)

## Como rodar

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

python -m app.main          # abre em http://127.0.0.1:5000
```

**Homologação e produção.** O tempo real usa WebSocket (`flask-sock`), e os
canais abertos ficam na memória do processo: rode **um processo com
threads** (ex.: `gunicorn -w 1 --threads 50 "app:create_app()"`) atrás de
um proxy reverso com HTTPS, e defina:

| Variável | Para quê |
| -------- | -------- |
| `DUNO_SECRET_KEY` | Chave secreta da sessão (obrigatório trocar). |
| `DUNO_PROXY_REVERSO=1` | Confiar no `X-Forwarded-Proto` do proxy. |
| `DUNO_EXIGIR_WSS=1` | Recusar WebSocket sem criptografia (DoD). |

Para mais de um processo, seria preciso um intermediário de mensagens entre
eles (ex.: Redis pub/sub) no lugar do `NotificadorWebSocket`.

Para jogar sozinho, crie uma sala e use **Adicionar jogador robô**. Para jogar
com outras pessoas, cada uma entra com seu apelido em outro navegador (ou
numa janela anônima) e usa o código da sala.

### Jogar com amigos pela internet (Cloudflare Tunnel)

O jogo roda no seu computador e o [Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/)
cria um link `https://` temporário que funciona de qualquer lugar, no
celular ou no computador. Não precisa de conta no Cloudflare.

**1. Instale o `cloudflared`** (só na primeira vez):

```powershell
winget install --id Cloudflare.cloudflared        # Windows
```

No macOS: `brew install cloudflared`. No Linux, use o pacote da página de
downloads do Cloudflare. Depois de instalar, **feche e abra o terminal (ou
o VS Code inteiro)**; se ainda aparecer "cloudflared não é reconhecido",
rode pelo caminho completo:
`& "C:\Program Files (x86)\cloudflared\cloudflared.exe"`.

**2. Gere uma chave secreta** (só na primeira vez; guarde e use sempre a
mesma, senão os perfis salvos nos navegadores deixam de valer):

```powershell
.venv\Scripts\python -c "import secrets; print(secrets.token_hex(32))"
```

**3. Suba o jogo** (terminal 1):

```powershell
$env:DUNO_SECRET_KEY = "cole-aqui-a-chave"
$env:DUNO_PROXY_REVERSO = "1"   # a conexão chega criptografada pelo túnel
$env:DUNO_EXIGIR_WSS = "1"      # recusa WebSocket sem criptografia
.venv\Scripts\python -m flask --app app.main run --host 127.0.0.1 --port 5000
```

No Linux/macOS, troque `$env:NOME = "valor"` por `export NOME=valor` e
`.venv\Scripts\python` por `.venv/bin/python`.

**4. Abra o túnel** (terminal 2):

```powershell
cloudflared tunnel --url http://localhost:5000
```

Em alguns segundos aparece um endereço como
`https://palavras-aleatorias.trycloudflare.com`. **Mande esse link para os
amigos e jogue você também por ele** (não por `127.0.0.1`), para todos
usarem o WebSocket. Um cria a sala e passa o código; os outros entram pelo
campo *Código da sala*.

**5. Para encerrar**, aperte `Ctrl+C` nos dois terminais.

Cuidados:

- **O link muda a cada vez** que o túnel é aberto. O túnel rápido é para
  testes, sem garantia de ficar no ar; para algo permanente, use a
  configuração de homologação e produção acima.
- **Qualquer pessoa com o link abre o jogo** enquanto o túnel estiver
  aberto: não publique o link em lugar aberto e feche o túnel ao terminar.
- **O computador precisa ficar ligado e conectado** durante a partida.
- **Não use `python -m app.main` nem `--debug` nesse modo:** o modo de
  depuração do Flask permite rodar código no computador a partir da rede.
- Se o WebSocket não conectar pelo túnel, o jogo continua funcionando,
  consultando o servidor a cada segundo (um pouco mais lento).

```bash
pytest                      # testes
pytest --cov=domain --cov=use_cases
flake8                      # PEP-8
python scripts/gerar_capturas.py   # regenera as imagens de docs/telas
```

## Histórias de usuário

| #   | Backlog | História | Caso de uso | Tela |
| --- | ------- | -------- | ----------- | ---- |
| HU1 | H01 | Como jogador, quero criar um perfil com apelido e avatar, para que meus amigos me reconheçam na sala. | `CriarPerfil` | 1 |
| HU2 | H03, H04 | Como jogador, quero criar uma sala ou entrar por código para jogar com a turma. | `CriarPartida`, `EntrarNaPartida`, `SairDaPartida`, `ConsultarLobby`, `EncerrarSalasExpiradas` | 2, 3 |
| HU3 | H05 | Como anfitrião, quero iniciar a partida para que as cartas sejam embaralhadas e distribuídas. | `IniciarPartida`, `AdicionarRobo` | 3 |
| HU4 | H07–H10, H25 | Como jogador, quero descartar uma carta válida (ou várias de mesmo valor) ou comprar do monte na minha vez. | `DescartarCartas`, `JogarCarta`, `ComprarCarta`, `ExecutarJogadasDosRobos` | 4, 5 |
| HU5 | H11 | Como jogador, quero avisar "Duno!" quando ficar com uma carta e denunciar quem esqueceu. | `AvisarDuno`, `DenunciarDuno` | 4 |
| HU6 | H12 | Como jogador, quero ver o resultado e meu histórico de partidas. | `ConsultarHistorico`, `ObterPartida` | 6, 7 |
| HU7 | H13–H16 | Como jogador, quero responder a um +2 ou +4 com outra carta permitida, para passar a compra adiante como fazemos em casa. | `JogarCarta`, `ComprarCarta` (com `RegrasDaCasa`) | 4 |
| HU8 | H19, H20 | Como jogador, quero cortar com uma carta idêntica fora da minha vez e bater na mesa quando sair um 9, como fazemos em casa. | `CortarCarta`, `BaterNaMesa`, `ResolverJanelaDoNove` | 4 |
| HU9 | (fora do Jira) | Como anfitrião, quero remover jogadores da sala ou da mesa; e como jogador, quero um tempo para cada jogada, para que a partida não trave quando alguém some. | `ExpulsarJogador`, `ControlarTempoDaVez` | 3, 4 |

A coluna *Backlog* liga cada história aos IDs do backlog no Jira. O
enabler de tempo real (EN01) tem o caso de uso `SinalizarPresenca`, e o
decorador `RepositorioPartidasQueNotifica` avisa as salas.

**HU1 / H01 — perfil de convidado:** apelido de 3 a 15 caracteres (letras
sem acento, números e `_`), que não precisa ser único, porque o jogador é
identificado pelo id interno; avatar escolhido entre 12 opções, com a
primeira já selecionada. O perfil fica salvo no dispositivo (cookie de
sessão permanente), então quem já tem perfil abre direto na tela de
partidas. O prefixo `robo_` é reservado para os jogadores robôs.

**HU2 / H03 — sala com código:** o código tem 6 caracteres (letras
maiúsculas e números, sem `0`, `O`, `1`, `I` nem `L`) e é único. A sala
aceita de 2 a 10 jogadores, quem cria é o anfitrião, e a sala de espera
mostra o código com os botões *Copiar código* e *Compartilhar* e o contador
de vagas (ex.: 3/4). Uma sala que fica 30 minutos sem a partida começar é
encerrada; quem estava nela volta à tela de partidas com um aviso.

**HU2 / H04 — entrar pelo código:** o código não diferencia maiúsculas
de minúsculas. Os erros aparecem logo abaixo do campo, com o texto do
backlog: *Sala não encontrada*, *Sala cheia* e *Partida em andamento,
aguarde a próxima*.

**HU3 / H05 — iniciar a partida:** só o dono inicia, com pelo menos 2
jogadores; sozinho, o botão fica desabilitado com a dica *Mínimo de 2
jogadores*, e quem não é dono vê *Aguardando o dono iniciar*. O servidor
embaralha os dois baralhos, dá 7 cartas a cada um e vira a primeira
carta (coringa e +4 voltam ao monte). A ordem da mesa é a ordem de
entrada e quem começa é sorteado. Cada jogador recebe só as próprias
cartas; dos adversários, só a quantidade.

**EN01 — tempo real:** a sala de espera e a mesa abrem um WebSocket com o
servidor (`/partidas/<id>/ws`). Quando a partida muda, o servidor avisa só
os jogadores daquela sala, e a tela recarrega. Pelo mesmo canal, a tela
manda um sinal de presença a cada 10 s; quem fica 60 s sem sinal aparece
como *Sem conexão* para os outros e volta ao normal quando a tela reabre.
Antes de aceitar a conexão, o servidor exige login, que o jogador esteja
na sala e, em produção, WSS. Se o WebSocket não abrir, a tela volta a
consultar a versão a cada segundo (`GET /partidas/<id>/versao`).

**HU7 / H13–H16 — acúmulo de compra (regras da casa):** com um +2 ou +4
na mesa, o próximo jogador pode responder em vez de comprar, e os valores
somam (+2 seguido de +4 obriga o seguinte a comprar 6). Respostas
permitidas: +2 sobre +2; +4 sobre +2 de qualquer cor; +2 sobre +4 só na
cor escolhida; inverter ou pular da mesma cor da carta anterior. O
inverter devolve o total para quem passou a compra, e o pular passa a
compra ao jogador seguinte. Quem não responde compra o total e perde a
vez. A mesa mostra a compra acumulada e o botão *Comprar N cartas*.

**HU8 / H19–H20 — regras de reação (regras da casa):** quem tem uma
carta idêntica à do topo (mesma cor e mesmo valor) pode **cortar** fora da
vez; o efeito da carta vale e o turno segue a partir de quem cortou. Com
um +2 acumulado, um +2 idêntico corta e soma. Quando sai um **9**, todos
têm 5 segundos para *Bater na mesa*: quem bate por último compra 1, e quem
não bate a tempo também compra 1. Na janela do 9, só corta quem já bateu.
A regra do 7 (silêncio) foi retirada, porque o jogo não tem voz.

**HU9: tempo da vez e poderes do anfitrião.** cada jogada tem **30
segundos**. Quem não joga a tempo perde a vez e compra, como se tivesse
comprado (1 carta, ou o total de uma compra acumulada). Quem perde a vez
por tempo **3 vezes seguidas** sai da partida por ausência; jogar, comprar,
cortar ou bater na mesa zera a contagem. A mesa mostra uma barra com os
segundos que faltam para todos (com tique sonoro nos 5 últimos para quem
está na vez), e quem já perdeu a vez por tempo vê um aviso. Na janela do 9
e na vez dos robôs, o tempo não conta; quando a janela fecha, a vez recomeça
do zero. O **anfitrião** tem o botão *Remover* na sala de espera e na mesa
(com confirmação). Quem é removido, pelo anfitrião ou por ausência, vê uma
tela com o motivo e não pode voltar para aquela sala (robôs podem). Na
mesa, as cartas de quem saiu voltam para o fundo do monte; se era a vez
dele, ela passa para o seguinte no sentido do jogo, e uma compra acumulada
contra ele é cancelada. Se sobrar um só jogador, ou só robôs, a partida
acaba e vence quem tem menos cartas. Se o anfitrião sai por ausência, o
cargo passa para a primeira pessoa (não robô) da mesa. Os valores ficam em
`Regras.tempo_da_vez` e `Regras.faltas_para_remover`.

**Mesa (regras da casa e interação):**

- **Descartar várias (H25):** cartas de mesmo valor (mesmo número ou mesma
  ação), de qualquer cor, saem juntas. A primeira precisa combinar com a
  mesa e a última define a cor; os efeitos de ações iguais somam (dois
  pular pulam dois jogadores, dois +2 acumulam 4). Contra uma compra
  acumulada, inverter e pular valem um por vez.
- **Duno! por denúncia:** quem fica com 1 carta sem avisar só compra as 2
  cartas de penalidade se outro jogador apertar *Denunciar*, o que vale
  enquanto a pessoa estiver com 1 carta.
- **Como jogar:** toque duplo numa carta descarta só ela; para várias,
  toque nas cartas (a ordem aparece numerada) e em *Descartar*. Com
  curinga, a escolha de cor aparece na própria mesa.
- **Sem recarregar:** a mesa troca só o conteúdo quando alguém joga, com
  animação da carta nova, aviso sonoro de jogada e de "sua vez", e a
  contagem dos 5 segundos do 9 ao vivo. O som começa depois do primeiro
  toque na página (regra dos navegadores) e pode ser desligado no botão
  *Som*. Quem pede menos movimento no sistema não vê as animações.
- **Celular:** as telas funcionam a partir de 360 px; na mesa, adversários
  em duas colunas, tabuleiro compacto e mão logo abaixo.

**Entidades:** `Jogador` (apelido e avatar), `Partida` (agregado com
`Participante` e `Lance`) e
`Carta` (com `Cor`, `TipoCarta` e o monte de dois baralhos, 216 cartas).

## Projeto de telas

As imagens ficam em [`docs/telas/`](docs/telas/). Elas são geradas a partir da
própria aplicação, com dados de exemplo, por `scripts/gerar_capturas.py`.

| | |
| --- | --- |
| ![Entrar](docs/telas/01-entrar.png) | ![Partidas](docs/telas/02-partidas.png) |
| ![Sala de espera](docs/telas/03-sala-de-espera.png) | ![Mesa](docs/telas/04-mesa-de-jogo.png) |
| ![Escolher cor](docs/telas/05-escolher-cor.png) | ![Fim da partida](docs/telas/06-fim-da-partida.png) |
| ![Histórico](docs/telas/07-historico.png) | |

## Arquitetura

```
domain/        Entidades e regras puras (não importa Flask nem SQLite)
use_cases/     Um caso de uso por arquivo + portas (interfaces) em portas.py
infra/         SQLite (repositórios, esquema) e serviços com aleatoriedade
app/           Flask: rotas (controllers), presenters, templates e CSS
  container.py Composition root: único lugar que liga portas a implementações
tests/
  domain/      Regras do jogo
  use_cases/   Casos de uso com repositórios em memória (tests/fakes.py)
  app/         Presenters (modelos de tela)
  infra/       Integração: SQLite, rotas e WebSocket de ponta a ponta
```

A regra de dependência aponta sempre para dentro:

```
app (Flask)  ─┐
              ├──►  use_cases  ──►  domain
infra (SQLite)┘         ▲
     └── implementa as portas de use_cases/portas.py
```

Os presenters (`app/presenters`) também leem as entidades de `domain/`
para montar as telas; isso continua apontando para dentro.

- **Entidades** (`domain/`): `Partida` concentra as regras (vez, efeitos das
  cartas, aviso de Duno!, vitória, reposição do monte, expiração da sala).
  Erros de regra são exceções de domínio com mensagens prontas para o
  jogador. O domínio não lê o relógio nem sorteia nada: o horário e o
  índice de quem começa chegam como parâmetro (`agora`, `primeiro`) e o
  embaralhamento pela porta `Embaralhador`.
- **Casos de uso** (`use_cases/`): carregam a entidade pela porta, chamam um
  método dela e salvam o resultado. Não sabem que existe HTTP ou SQL.
- **Interface adapters** (`app/routes`, `app/presenters`): as rotas traduzem
  o HTTP em chamadas de caso de uso. Os presenters convertem entidades em
  modelos de tela, então o template não decide nada sobre o jogo. Exemplo:
  o domínio guarda só o índice do avatar (0 a 11); cor, símbolo e nome de
  cada avatar ficam em `app/presenters/avatares.py`.
- **Tempo real** (`use_cases/notificacao.py`): o repositório de partidas é
  envolvido por um decorador que, a cada `salvar`, avisa a sala pela porta
  `NotificadorSala`. A implementação é `NotificadorWebSocket`
  (`infra/notificador_websocket.py`), ligada no container; nenhum caso de
  uso conhece WebSocket.
- **Tempo da vez (HU9)** (`use_cases/controlar_tempo_da_vez.py`): como a
  janela do 9, roda de forma preguiçosa. Cada comando que recebe o horário
  marca o início da vez nova (`Partida.vez_desde`); a rota da mesa chama
  `ControlarTempoDaVez` antes dos robôs, e a tela, que recebe do servidor
  quantos segundos faltam (não usa o relógio do aparelho), pede a mesa de
  novo quando a contagem chega a zero. Não há thread nem tarefa agendada no
  servidor.
- **Ordem de chegada (EN04)** (`app/travas.py`): as rotas de uma sala
  passam por uma trava por sala, então duas ações simultâneas na mesma sala
  são processadas uma depois da outra, na ordem de chegada, e nenhuma
  gravação apaga a outra. Um teste dispara quatro batidas na mesa ao mesmo
  tempo; sem a trava, ele falha.
- **Frameworks & drivers** (`infra/`, Flask, SQLite): a partida é guardada
  como JSON numa linha da tabela `partidas`, com colunas extras só para as
  consultas do lobby e do histórico.

## SOLID no código

| Princípio | Onde |
| --------- | ---- |
| **S** — Responsabilidade única | Um caso de uso por classe (`JogarCarta`, `ComprarCarta`…). Presenters só formatam. O serializador só converte JSON. Os repositórios só persistem. |
| **O** — Aberto/fechado | `Regras` (`domain/regras.py`) é uma estratégia: as regras da casa entraram como a subclasse `RegrasDaCasa` (acúmulo de +2 e +4, corte e bater no 9), escolhida no container para as salas novas; `RegrasClassicas` continua igual. `Partida` só ganhou o estado do acúmulo (`compra_acumulada`), e quem decide quais cartas respondem é a estratégia. O mesmo vale para `EstrategiaRobo`. `RepositorioPartidasQueNotifica` acrescenta o aviso de tempo real envolvendo o repositório (decorador), sem alterar nenhum caso de uso. |
| **L** — Substituição de Liskov | `RepositorioPartidasSQLite` e `RepositorioPartidasEmMemoria` são intercambiáveis: os mesmos casos de uso rodam com qualquer um, em produção e nos testes. |
| **I** — Segregação de interfaces | Portas pequenas e separadas: `RepositorioJogadores`, `RepositorioPartidas`, `GeradorCodigo`, `Embaralhador`, `Relogio`, `Sorteador`, `NotificadorSala`. Um caso de uso recebe só as portas que usa. Sortear quem começa (`Sorteador`) ficou separado de embaralhar cartas (`Embaralhador`), porque são necessidades diferentes. A porta de jogadores só tem a busca que algum caso de uso usa: `buscar_robo_por_apelido` existe porque `AdicionarRobo` precisa dela; não há busca de pessoas por apelido, que não é único. |
| **D** — Inversão de dependência | Casos de uso e entidades dependem de abstrações (`use_cases/portas.py`, `Embaralhador`). As implementações concretas só são escolhidas em `app/container.py`. Exemplo: os casos de uso pedem o horário à porta `Relogio`; em produção ela é `RelogioDoSistema` (`infra/servicos.py`) e nos testes é `RelogioFixo`, que só anda quando o teste manda, o que permite testar a expiração de 30 minutos sem esperar. |

## Testes

- `tests/use_cases/`: a lógica de negócio é testada **isolada da
  infraestrutura**, com repositórios em memória, um embaralhador
  determinístico, um relógio fixo e um sorteador fixo (`tests/fakes.py`).
- `tests/app/`: presenters; por exemplo, que o modelo da mesa não leva as
  cartas dos adversários (requisito de segurança do DoD).
- `tests/domain/`: as regras do jogo (efeitos, Duno!, vitória, baralho).
- `tests/infra/`: integração do SQLite e das rotas, e o WebSocket de ponta
  a ponta: um servidor real numa thread e clientes WebSocket reais medem
  se a mudança chega aos outros da sala em até 500 ms, se a sala B não
  recebe eventos da sala A e se WS sem criptografia é recusado.

362 testes, com 99% de cobertura em `domain/` e `use_cases/`. O estilo é
verificado com `flake8` (PEP-8, até 79 colunas).

**Integração contínua (EN03):** a cada push e pull request para a `main`,
o GitHub Actions ([`.github/workflows/ci.yml`](.github/workflows/ci.yml))
roda o `flake8` e os testes em Python 3.12 e 3.14, e falha se a
cobertura de `domain/` e `use_cases/` ficar abaixo de 80% (Definition of
Done). O workflow só lê o repositório: não faz deploy nem usa segredos.

## Uso de IA

Usamos o Claude (Anthropic), um assistente de IA, como par de programação.
A estratégia foi:

1. **Projeto de telas antes do código.** As 7 telas foram desenhadas primeiro
   como protótipo clicável, já ligadas às histórias de usuário. O protótipo
   serviu de especificação para os templates.
2. **Arquitetura definida antes da implementação.** Combinamos as camadas, as
   portas e onde fica cada regra. Só depois a IA gerou o código, camada por
   camada (domínio → casos de uso → infra → Flask).
3. **Verificação, não confiança.** Todo o código gerado passou por `pytest`,
   `flake8` e por um teste que joga uma partida inteira contra um robô
   pelas rotas HTTP, com as regras da casa
   (`tests/infra/test_partida_completa.py`). As telas foram conferidas
   pelas capturas.
4. **Decisões de regra ficam com o grupo.** As regras da casa ficaram
   isoladas em `domain/regras.py` até o grupo decidir cada ponto em aberto
   (acúmulo, inverter contra +2, penalidade do 9, turno após o corte). A IA
   perguntava antes de implementar uma regra não decidida, e as respostas
   estão registradas no [`planejamento.md`](planejamento.md).
5. **Planejamento por etapas com prompt fixo.** O
   [`planejamento.md`](planejamento.md) divide o backlog em etapas pequenas
   (uma etapa, uma sessão, um commit) e traz um prompt de contexto que
   repete as regras de arquitetura em toda sessão: dependências para
   dentro, um caso de uso por arquivo, testes com fakes, PEP-8 e README
   atualizado.
6. **Auditoria independente antes da entrega.** Na Etapa 9, uma sessão de
   IA que não participou do desenvolvimento avaliou o repositório contra
   os critérios do A2 sem alterar nada. Ela confirmou as camadas, os testes
   e o PEP-8 e apontou divergências no README, que corrigimos.

**Erros da IA que a verificação pegou** (exemplos reais, corrigidos):

- **O domínio lia o relógio.** O código gerado no início chamava
  `datetime.now()` dentro de `domain/partida.py`, contra a regra de
  dependência. A conferência dos critérios do A2 apontou o problema, e a
  Etapa 3 criou a porta `Relogio`: o horário passou a chegar como
  parâmetro, e os testes usam um relógio fixo.
- **Endereço do WebSocket.** Na Etapa 6b, a IA supôs que o Flask geraria um
  endereço relativo para a rota de WebSocket, mas ele gera um absoluto
  (`ws://localhost/...`). O teste de ponta a ponta, com servidor e clientes
  reais, falhou, e o JavaScript passou a montar o endereço a partir da
  página.

**Limites conhecidos** (apontados na auditoria e aceitos pelo grupo):
`Partida` é uma classe grande, porque concentra as regras da partida de
propósito (agregado); a porta `RepositorioPartidas` tem 7 métodos, mais do
que alguns casos de uso precisam; e a trava por sala e o WebSocket valem
dentro de um processo.
