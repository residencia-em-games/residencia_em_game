# Corrida do Caldo de Cana (`v1.0.0`)

Projeto oficial em **Godot 4.7.2** (`GL Compatibility`) desenvolvido pela **Equipe 35** (IFPB Campus Santa Rita — Trilha 2).

## Como abrir e jogar

### 1. Pelo Editor Godot (código-fonte)
1. Instale e abra a **Godot 4.7.2** (ou 4.7 Standard).
2. Clique em **Importar** e selecione `corrida-caldo-de-cana/project.godot`.
3. Pressione **F5** para executar a cena principal (`res://scenes/ui/main_menu.tscn`).

### 2. Build WebGL / Executável Windows
- **WebGL:** acessível online em `https://game.italohub.cloud` ou compilando o `Dockerfile` na raiz do repositório (exporta o preset `"Web"` via Godot `4.7.2-stable` e serve com Nginx + headers COOP/COEP/CORP). Requer navegador moderno com WebGL e WebAssembly.
- **Windows:** execute diretamente `CorridaDoCaldoDeCana.exe` publicado na release `v1.0.0` do repositório, sem necessidade de instalação extra.

---

## Controles Reais (`InputMap`)

| Ação | Teclas / Mouse | Função |
| --- | --- | --- |
| **Mover** | `A` / `D` ou `←` / `→` | Caminhar e definir a direção do personagem. |
| **Mirar (8 direções)** | `W` / `S` + `A` / `D` (ou Setas) | Mira em 8 direções pelo teclado (o cursor do mouse não controla a mira). |
| **Pular** | `Espaço` / `C` | Pulo variável com *coyote time* e *jump buffer*. |
| **Descer plataforma** | `S` (ou `↓`) + `Espaço` / `C` | Atravessa plataformas `one_way` (toldos, bancas e mesas) para baixo. |
| **Arremessar Pastel** | `J` / `Z` / Clique Esq. do Mouse | Dispara pastel na direção de mira do teclado. |
| **Granada de Guaraná** | `K` / Clique Dir. do Mouse | Lança granada em arco (até `2` cargas armazenadas). |
| **Pausar** | `Esc` / `P` | Abre a pausa com acesso a Continuar, Reiniciar Fase, Opções e Menu Principal. |

*(Observação: o nó auxiliar `SetaMira` existe em `player.tscn`, mas permanece oculto na `v1.0.0`.)*

---

## Mecânicas, Objetivo e Regras da `v1.0.0`

- **Objetivo & Vitória:** Atravessar as 4 fases urbanas (`A Rua da Vizinhança`, `A Avenida do Meio-Dia`, `O Terminal e a Feira Livre` e `A Porta da Pastelaria`), derrotar o chefe **Crítico Gastronômico** na arena da Fase 4 e entrar na pastelaria (`victory_screen.tscn`) antes do tempo limite.
- **Relógio, Respawn e Derrota:**
  - Ao zerar os **5 pontos de vida** (copos de caldo de cana), Seu Zé **não** perde a partida: ele renasce no último **Orelhão** ativado (ou início da fase) com a vida cheia.
  - A **derrota** (`defeat_screen.tscn` — *"12h00 — A FOME CHEGOU!"*) acontece quando o **cronômetro global de `600s` (10 minutos reais)** termina (`time_up`). Na HUD, o banner exibe o rótulo de horário de cada fase (`11h35`, `11h45`, `11h55`, `12h00`).
- **Itens e Estados:**
  - **Caldo de Cana:** cura `+1 HP`. Se já estiver com vida cheia (`5/5`), dá `+50` pontos e ativa o modo **Turbo** (`140%` de velocidade por `25s`, com barra no HUD).
  - **Estado Crítico (`1 HP`):** velocidade reduzida para `70%`, vinheta vermelha pulsante (ajustável em Opções) e filtro/batimento cardíaco no áudio.
  - **Bandeja Extra:** ativa tiro triplo de pastel forte por `8s`.
  - **Guaraná-granada:** acumula até `2` cargas no HUD (excedente soma `+50` pontos); explode em área (`130 px`, `2` de dano em inimigos, sem ferir o jogador).
- **Inimigos (4 regulares + 1 Boss):** `InimigoBasico`, `FamintoCrianca`, `FamintoRapido` (Motoboy com dash telegrafado), `FamintoTiozao` (arremessa garrafas) e `BossCritico` (investida, chuva de pratos e ondas de choque). Todos contam com proteção contra queda em buracos (`_has_floor_ahead`).
- **Áudio Dinâmico e Opções (`AudioManager.gd` + `SettingsManager.gd`):** 5 trilhas 16-bit com crossfade, 31 SFX, 23 falas autorais sem IA, ducking na pausa/vozes e menu de Opções com volumes/mute por canal (`Geral`, `Música Principal`, `Efeitos e Itens`, `Vozes`), presets de som, tela cheia e redução de alerta em baixa vida.

---

## Equipe 35 (IFPB Campus Santa Rita)

- **Ítalo Jefferson Lima dos Santos (`@Italo520`):** Design de Níveis (4 fases e scripts de ambiente), proteção contra queda de inimigos em buracos, infraestrutura Docker/WebGL, integração e release `v1.0.0`.
- **Ryan de Lima Queiroz (`@ryanl06`):** Game Design, mecânicas centrais (Guaraná-granada, Caldo/Turbo, Estado Crítico, Bandeja Extra, cronômetro global e inimigos), `SettingsManager`, tela de Opções, Pausa, Vitória e Derrota.
- **Rafael Félix Santana (`@raf3nix`):** Arte 16-bit no Aseprite (personagens, itens, efeitos e cenário), sprite sheets animados, camadas parallax, módulos de fachada, fonte bitmap PT-BR (`pixel_br.fnt`) e UI Kit.
- **Joseph Nichollas Abreu Cavalcante (`@josephcavalcante`):** Design de Som (`default_bus_layout.tres`, `AudioManager.gd`, 5 trilhas 16-bit, 30+ SFX em Python, 23 falas autorais sem IA, correção WebGL) e integração dos PRs `#20`, `#21`, `#22`, `#24`, `#25` e `#26`.
