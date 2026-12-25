# TuxGuard — Jogo Multiplayer & Auditoria Comportamental (Gamification)

![Python](https://img.shields.io/badge/Python-3.x-blue?logo=python&logoColor=white)
![Pygame](https://img.shields.io/badge/Pygame-Game_Dev-green?logo=python&logoColor=white)
![Architecture](https://img.shields.io/badge/Architecture-Client--Server-orange)

**TuxGuard** é um jogo multiplayer 2D em Python (arquitetura cliente-servidor) desenvolvido com `Pygame` que simula um ambiente real de partida online com movimentação, combate, áudio, radar em tempo real e geração de logs estruturados (`.NDJSON`) para detecção de automações (*bots*).

---

## 📖 Contexto e Motivação (Storytelling)

A motivação do projeto nasceu da escassez de soluções didáticas e nativas de auditoria e *anti-cheat* para sistemas Linux. Originalmente, o **TuxGuard** foi concebido como o módulo de **Gamification** da disciplina isolada (INE410129 Computação Paralela) do mestrado da UFSC (PPGCC); com o objetivo de gerar um ambiente simulado e controlado para produzir datasets reais de telemetria (`player_input`, intervalos de ação e desconexões) antes de avançar para análises em larga escala e paralelismo (HPC, não abordado e compartilhado através deste repositório).

Ao isolar a camada de gamificação, o projeto se torna uma excelente ferramenta prática para o ensino técnico em TI, unindo **lógica de programação**, **redes (cliente-servidor)**, **interface gráfica (Pygame)**, **manipulação de dados estruturados (JSON/NDJSON)** e **estatística básica aplicada** (desvio padrão para diferenciar humanos de bots).

![Fonte: Slide de Apresentação](imagens/motivacao.png)

---

## 🎯 O Problema

Em jogos multiplayer e aplicações interativas, é difícil testar regras de validação e detecção de comportamento anômalo sem uma fonte real de eventos. Como diferenciar, de forma simples e auditável:
- Um **jogador humano**, com intervalos de resposta variáveis e irregulares;
- Um **bot automatizado**, com ações repetitivas e intervalos de tempo quase constantes (`stdev` muito baixo)?

O TuxGuard resolve isso criando o próprio "laboratório vivo": um servidor central recebe os comandos, registra cada evento em formato `.NDJSON`, aplica uma heurística estatística e exibe o banimento em tempo real na tela do cliente infrator.

---

## 🛠️ Tecnologias Utilizadas

- **Linguagem:** Python 3
- **Interface Gráfica e Áudio:** `Pygame` (sprites, animação de ataque, radar 2D, trilha sonora e efeitos sonoros)
- **Comunicação em Rede:** Sockets TCP (arquitetura cliente-servidor)
- **Telemetria e Logs:** `NDJSON` (*Newline Delimited JSON*) gravado diretamente pela saída padrão do servidor
- **Automação de Testes:** Scripts em Python (`bots_circulares_mortais.py`) e Shell (`bots_eternos.sh`) para simular tráfego contínuo de bots

---

## 📂 Estrutura do Projeto

```text
gamification/
├── server.py                    # Servidor central, gerenciamento de sessões, telemetria NDJSON e detecção de bots
├── client.py                    # Cliente gráfico em Pygame (personagem, radar, combate, áudio e tela de banimento)
├── gui_clients.py               # Utilitário para abrir múltiplos clientes gráficos simultaneamente
├── bots_circulares_mortais.py   # Bot de rede com movimentação circular para testes automatizados
├── bots_eternos.sh              # Script shell para manter bots ativos em loop
├── install.txt                  # Instruções rápidas de instalação de dependências
├── imagens/
│   ├── fundo.gif                # Cenário de fundo da arena
│   ├── player.png               # Sprite do jogador
│   └── attack_effect.png        # Efeito visual de ataque/magia
└── audio/
    ├── bgm.mp3                  # Música de fundo
    ├── footstep.wav             # Efeito sonoro de passos
    └── magic.mp3                # Efeito sonoro de ataque
```

---

## 🚀 Como Executar

### 1. Instalação das dependências
Consulte o arquivo `install.txt` ou instale o `pygame` no seu ambiente Python:

```bash
pip install pygame
```

### 2. Iniciar o Servidor (gerando log de telemetria)
Em um terminal, suba o servidor redirecionando a saída para um arquivo `.ndjson`:

```bash
python3 server.py > server_output.ndjson
```

### 3. Iniciar Clientes Humanos
Em outro terminal, inicie um ou mais jogadores:

```bash
# Abrir 1 jogador
python3 client.py

# Ou abrir múltiplos clientes de uma vez (ex.: 2 janelas)
python3 gui_clients.py 2
```

### 4. Simular Bots (Teste de Detecção / Anti-Cheat)
Com o servidor rodando, dispare os bots automatizados para acompanhar a detecção e o banimento automático nos logs e na interface:

```bash
python3 bots_circulares_mortais.py -10 -vel 67
```

Ou utilize o script contínuo:

```bash
chmod +x bots_eternos.sh
./bots_eternos.sh
```

---

## 📊 Exemplo de Telemetria e Classificação

O servidor registra eventos de entrada em `.NDJSON` e calcula a média e o desvio padrão (`stdev`) dos intervalos entre ações (`input_interval_delta`). Veja um exemplo real gerado pela aplicação:

```json
{
  "player_id": 2,
  "actions_analyzed": 44,
  "mean_interval_ms": 492.7,
  "stdev_ms": 3055.93,
  "classification": "COMPORTAMENTO HUMANO"
}
```

```json
{
  "player_id": 3,
  "actions_analyzed": 199,
  "mean_interval_ms": 40.3,
  "stdev_ms": 0.03,
  "classification": "BOT / AUTOMACAO DETECTADA"
}
```

Quando uma automação mecânica é detectada, o servidor envia o comando de desconexão e o cliente exibe imediatamente o aviso de **"VOCÊ FOI BANIDO!"** com o motivo e o `stdev` aferido.

---

## 🎓 Potencial Didático (Participação na Solução)

Desenvolvi integralmente a arquitetura cliente-servidor, a interface em Pygame, o protocolo de mensagens, a geração de logs em NDJSON e os bots de simulação. O projeto pode ser aplicado em aulas de nível técnico em módulos de:
1. **Lógica e Programação Orientada a Eventos:** loop de jogo, colisão, radar e estados do personagem.
2. **Redes e Sistemas:** comunicação cliente-servidor e gerenciamento de múltiplas conexões.
3. **Dados e Automação:** leitura/escrita de logs estruturados (`.NDJSON`), scripts de teste e estatística descritiva básica (`mean`, `stdev`).

---

## ✅ Resultados

- Ambiente multiplayer 2D funcional e leve para Linux, com áudio, radar e feedback visual de ações e banimentos.
- Separação nítida e auditável entre comportamento humano (`stdev` elevado) e automação mecânica (`stdev` próximo de zero).
- Base de código enxuta, visual e pronta para demonstrações em sala de aula e geração de datasets para estudos posteriores.

Obs.: também funciona no Windows! ;( Somente a parte de Paralelismo que é feita exclusivamente para Linux, pois utiliza OpenMP/MPI, CUDA e C; códigos não contemplados neste repositório devido a complexidade e utilizar mais linguagens de programação, fugir do foco didático e aprofundar no nível de Mestrado...*.

---

## 👤 Autor

**Jonathan Wolff Andrade**  
Projeto originalmente concebido no contexto de pesquisa na **UFSC (PPGCC)** e adaptado como material didático de desenvolvimento em Python.
