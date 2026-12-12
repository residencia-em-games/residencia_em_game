# PRD v2.1 (`v1.0.0`) — *Corrida do Caldo de Cana*

* **Status do Produto:** **Release `v1.0.0` entregue** (saiu do protótipo *Greybox* inicial para build 16-bit completa com 4 fases jogáveis, Boss final, sistema de áudio dinâmico, vozes autorais, painel de Opções, telas de Vitória/Derrota, build Windows `.exe` e deploy WebGL).
* **Engine Alvo:** **Godot 4.7.2** (`GL Compatibility`, GDScript — multiplataforma WebGL / Windows / Linux).
* **Resolução & Escala:** `1280x720` nativo (`stretch/mode = "canvas_items"`), filtro `Nearest` (`default_texture_filter=0`) com *pixel snap* 2D, Grid base `64x64 px` (`20 x 11.25` tiles visíveis em tela).
* **Gênero & Câmera:** 2D Plataforma Lateral / Run & Gun Arcade com câmera suavizada (`Camera2D` com `position_smoothing_enabled`).
* **Escopo & Duração:** 4 Fases progressivas + Boss Final (`Crítico Gastronômico`), com limite global de tempo de **`600.0s` (10 minutos reais)**.

---

## 1. Visão de Produto, Core Loop e Arco Narrativo

### Premissa
Seu **Zé do Pastel** acorda atrasado às **11h30** de uma sexta-feira no centro urbano. O cheiro da massa fresca escapou pela janela e acordou a **Fome Coletiva** da cidade — transformando moradores, crianças, motoboys e frequentadores em **Famintos** que avançam rumo à sua pastelaria fechada. Com sua bandeja de pastéis crocantes, copos de caldo de cana e garrafas de Guaraná usadas como granadas improvisadas, Seu Zé precisa atravessar o bairro, chegar à loja e derrotar o **Crítico Gastronômico** para ligar a moenda de cana antes que o relógio atinja **12h00**.

### Core Loop
1. **AVANÇAR E LER O TERRENO:** Correr pelas fases escolhendo rotas no chão ou elevadas (carros sólidos, toldos, bancas e mesas `one_way`) e evitando poças de caldo melado.
2. **MIRAR E COMBATER:** Saltar obstáculos e atirar pastéis em **8 direções pelo teclado** (ou arremessar Guaraná-granada em área) para saciar os diferentes tipos de famintos.
3. **GERENCIAR RECURSOS E RISCO:** Coletar **Caldo de Cana** (cura `+1 HP`, ou ativa **Turbo** de `140%` de velocidade com vida cheia), **Bandeja Extra** (tiro triplo por `8.0s`), **Guaraná** (até `2` granadas) e ativar **Orelhões** (checkpoints).
4. **SUPERAR O CHEFE A TEMPO:** Vencer os 4 trajetos antes de estourar o cronômetro global de `600s` (`12h00`), derrotar o Crítico Gastronômico na arena da Fase 4 e entrar na pastelaria.

### Progressão Narrativa por Fase
* **Fase 1 — A Rua da Vizinhança (`11h35`):** Introdução orgânica do movimento, plataformas `one_way`, primeiro vão/buraco de `128 px` no chão, Orelhão de checkpoint, `InimigoBasico` e `FamintoCrianca`.
* **Fase 2 — A Avenida do Meio-Dia (`11h45`):** Trânsito travado com carros sólidos (`CarroBloco`), toldos `one_way`, introdução do **Motoboy (`FamintoRapido`)** com investida telegrafada e do **Tiozão (`FamintoTiozao`)** que arremessa garrafas/projéteis à distância.
* **Fase 3 — O Terminal e a Feira Livre (`11h55`):** Rota pela feira coberta com **Poças de Caldo Melado** (`ObstaculoPoca`, reduzem velocidade para `130 px/s`) no piso e **Bancas de Feira (`one_way`)** como rota superior mais segura.
* **Fase 4 — A Porta da Pastelaria (`12h00`):** Corredor inicial com todos os tipos de inimigos regulares + Orelhão pré-arena, seguido de **Arena Trancada (`x = 2240..3520`)** com 3 plataformas `one_way` contra o **Crítico Gastronômico (`BossCritico`, 15 HP)**. Ao derrotá-lo, a saída da pastelaria é liberada após `0.8s`.

---

## 2. Bíblia de Métricas para Level Design (Grid `64x64 px`)

| Métrica | Valor em Pixels | Equivalência em Tiles (`64x64`) | Regra Prática de Level Design |
| --- | --- | --- | --- |
| **Hitbox do Jogador** | `32 x 64 px` | `0.5` larg. x `1.0` alt. | Passa por vãos de `1` tile (`64 px`); usar `2` tiles (`128 px`) sob plataformas para conforto. |
| **Altura Máxima do Pulo** | `~151 px` | `~2.36` tiles | Altura segura para plataformas alcançáveis: `2` tiles (`128 px`). |
| **Alcance do Projétil (Pastel)** | `600 px` | `~9.37` tiles | Cerca de metade da largura da viewport (`1280 px`). |
| **Velocidade Base do Jogador** | `260 px/s` | `~4.06` tiles/s | Poça: `130 px/s`; Estado Crítico (`1 HP`): `70%`; Turbo: `140%` (`25.0s`). |

---

## 3. Controles, Física e Regras Reais (`v1.0.0`)

### A. Input Map (`corrida-caldo-de-cana/project.godot`)
| Ação (`InputMap`) | Teclas / Botões Configurados | Comportamento Real |
| --- | --- | --- |
| `move_left` | `A` / `Seta Esquerda` | Move para a esquerda e define `facing_dir = -1`. |
| `move_right` | `D` / `Seta Direita` | Move para a direita e define `facing_dir = 1`. |
| `aim_up` | `W` / `Seta Cima` | Mira para cima (ou diagonal superior combinada com `move_left`/`move_right`). |
| `aim_down` | `S` / `Seta Baixo` | Combinada com `jump` desce de plataforma `one_way`; no ar permite mirar diagonal inferior (no chão sem direção horizontal, dispara para frente). |
| `jump` | `Espaço` / `C` | Pulo variável com *Coyote Time* (`0.12s`) e *Jump Buffer* (`0.12s`). |
| `shoot` | `J` / `Z` / `Botão Esq. Mouse` | Arremessa pastel na direção de mira do teclado (**8 direções**; o cursor do mouse não controla a mira). |
| `granada` | `K` / `Botão Dir. Mouse` | Lança **Guaraná-granada** em arco na direção de mira (consome 1 carga do estoque de até `2`). |
| `pause` | `Esc` / `P` | Abre/fecha o menu de pausa (com acesso a Reiniciar Fase, Opções e Menu Principal). |

*(Nota técnica de UI/mira: o nó `SetaMira` (`scripts/player/seta_mira.gd`) existe em `player.tscn`, porém em `v1.0.0` `_update_aim_arrow()` em `player.gd` mantém `_aim_arrow.visible = false`.)*

### B. Física, Combate, Itens e Condições de Vitória/Derrota (`GameManager.gd`, `player.gd`)
* **State Machine do Jogador:** `IDLE`, `RUN`, `JUMP`, `FALL`, `HURT`.
* **Pulo & Queda:** `gravity = 1150.0`, `jump_velocity = -590.0`, corte de pulo (`velocity.y *= 0.5` ao soltar `jump` com `velocity.y < -150.0`), `drop_through_duration = 0.15s`. Em `level_controller.gd`, cair abaixo de `fall_limit_y = 820.0` aplica `1` de dano e faz respawn no checkpoint se `hp_before > 1` (ou via `damage_player` se `hp == 0`).
* **Tiro de Pastel (`pastel_projectile.tscn`):** `speed = 550.0`, `max_distance = 600.0`, `damage = 1`, `shoot_cooldown = 0.35s`.
* **Bandeja Extra (`item_bandeja_extra.gd`):** Por `8.0s` (`TRIPLE_SHOT_DURATION`), dispara **3 pastéis** em leque (`-15°`, `0°`, `+15°`) com sprite `pastel_carne_acucar_sheet.png` (substitui o conceito antigo de medidor de 5 famintos do GDD).
* **Caldo de Cana (`item_caldo_cana.gd`):** Cura `+1 HP` (máximo `5`). Se o jogador já estiver com `5/5` HP, concede `+50` pontos e ativa **Turbo** (`140%` de velocidade por `25.0s`, com barra/contador `TURBO: Xs` no HUD e transição musical para `142 BPM`).
* **Estado Crítico (`1 HP`):** `GameManager.get_speed_multiplier()` reduz a velocidade do jogador para `70%` (`0.7`), `vinheta_baixa_vida.gd` exibe vinheta vermelha pulsante (suavizável em Opções via `low_hp_fx_reduced`) e o `AudioManager` aplica filtro passa-baixa + som de batimento cardíaco.
* **Guaraná-Granada (`item_guarana.gd` + `granada_guarana.gd`):** Coletar `item_guarana` adiciona `1` carga ao estoque (máximo `MAX_GRENADES = 2` exibidos em `guarana_slots.gd`; se cheio, dá `+50` pontos). Ao lançar (`grenade_speed = 550.0`, `gravidade = 900.0`), explode ao tocar terreno sólido/inimigo (ignora plataformas `one_way`) ou após `fuse_time = 2.0s`, causando `2` de dano em raio de `130.0 px` nos nós do grupo `inimigos` (nunca fere o jogador).
* **Vida, Checkpoint e Respawn:** Ao sofrer dano, o jogador recebe `1.0s` de invencibilidade e knockback (`180 px/s` em X, `-220 px/s` em Y). Quando `hp == 0`, `GameManager.damage_player()` emite `player_died` e chama `respawn_player()`, **restaurando `5 HP` e reposicionando no último `checkpoint_orelhao` ativado (ou início da fase)**.
* **Vitória:** Cruzar o `LevelExit` de cada fase (na Fase 4, liberado `0.8s` após derrotar o `BossCritico`), levando à `scenes/ui/victory_screen.tscn`. Cada fase concluída soma `TIME_BONUS_BASE (100) + round(max(0, par_time - level_elapsed_time) * 10)`.
* **Derrota:** Ocorre **exclusivamente por limite de tempo global** (`TEMPO_LIMITE = 600.0s` = 10 minutos reais somados entre as fases ativas). Ao atingir `600s`, `GameManager` emite `time_up` e chama `game_over()`, abrindo `scenes/ui/defeat_screen.tscn` ("12h00 — A FOME CHEGOU!"). *(Obs.: `GameManager.get_clock_text()` converte `0..600s` em `"11h45".."12h00"`, mas `hud.gd` exibe o `clock_label` estático configurado por fase em `LEVELS`: `11h35`, `11h45`, `11h55`, `12h00`.)*

---

## 4. Entidades, Inimigos, Camadas e Proteções (`v1.0.0`)

### A. Collision Layers (Godot Physics 2D)
| Layer | Nome | Quem Pertence |
| --- | --- | --- |
| `1` | `World` | `TileMapLayer_Terrain`, `carro_bloco`, `plataforma_oneway`, `banca_feira`, `ArenaGate` |
| `2` | `Player` | `player.tscn` |
| `3` | `Enemies` | `inimigo_basico`, `inimigo_crianca`, `inimigo_rapido`, `inimigo_tiozao`, `boss_critico` |
| `4` | `PlayerProjectiles` | `pastel_projectile.tscn`, `granada_guarana.tscn` |
| `5` | `EnemyProjectiles` | `boss_projectile.tscn` (pratos, garrafas e ondas de choque) |
| `6` | `ItemsAndTriggers` | Itens coletáveis, `obstaculo_poca`, `checkpoint_orelhao`, `ArenaTrigger`, `level_exit` |

### B. Inimigos e Proteção Contra Quedas
Todos os inimigos herdam `enemy_base.gd`, que implementa `_has_floor_ahead()` (raycast na layer `1` World à frente do inimigo) para impedir quedas em buracos ou bordas de plataformas (`0163786`):

| Cena (`.tscn`) | Script | Parâmetros Efetivos na `v1.0.0` |
| --- | --- | --- |
| `inimigo_basico.tscn` | `faminto_basico.gd` | `HP: 2`, `100` pts. Patrulha (`72 px/s`, `patrol_range=110`) e persegue (`135 px/s`, `detection_range=820`); inverte/para na borda com `_has_floor_ahead()`. |
| `inimigo_crianca.tscn` | `faminto_basico.gd` | `HP: 1`, `100` pts. Mais ágil (`move_speed=170`, `patrol_speed=90`, `patrol_range=90`) e hitbox menor (`27x48`). Toca voz `crianca_attack` ao detectar o jogador. |
| `inimigo_rapido.tscn` | `faminto_rapido.gd` | **Motoboy:** `HP: 2` (na `.tscn`), `200` pts. Detecta a `540 px`, telegrafa `!` (`0.25s`), faz dash (`270 px/s`, `1.15s`) com cooldown (`0.35s`); interrompe dash ao detectar parede ou borda (`_has_floor_ahead`). |
| `inimigo_tiozao.tscn` | `faminto_basico.gd` | **Tiozão:** `HP: 3`, `300` pts. Lento (`60/35 px/s`), porém `joga_garrafa=true` a cada `1.2s` dentro de `450 px` usando `boss_projectile.tscn` (modo `"plate"`). |
| `boss_critico.tscn` | `boss_critico.gd` | **Crítico Gastronômico:** `HP: 15`, `1500` pts (`activation_range=850` na Fase 4). Cicla `CHARGE` (`360 px/s`, protegido contra borda via `_has_floor_ahead`), `THROW_PLATES` (3 pratos) e `SHOCKWAVE` (ondas bilaterais no chão a `320 px/s`). |
| *(não instanciado)* | `faminto_janela.gd` / `faminto_janela.tscn` | Implementado no projeto (inimigo fixo que arremessa pratos de cima), porém fora das 4 fases atuais. |

---

## 5. Inventário Real das 4 Fases (`scenes/levels/*.tscn`)

| Fase | Largura (`level_width_px`) | Estrutura e Obstáculos | Itens & Checkpoints | Inimigos Instanciados |
| --- | --- | --- | --- | --- |
| **Fase 1 (`fase_01_rua.tscn`)** | `5504 px` (`86` tiles, `par_time=90s`) | Tema `rua`. Único piso com buraco (`x=57..58`, `128 px` de vão), `4` plataformas `one_way`, `4` fachadas. | `1` Orelhão, `2` Caldos de Cana, `1` Bandeja Extra. | `8` `InimigoBasico` + `6` `FamintoCrianca`. |
| **Fase 2 (`fase_02_avenida.tscn`)** | `7040 px` (`110` tiles, `par_time=120s`) | Tema `avenida`. Piso contínuo, `4` `CarroBloco`, `5` plataformas `one_way`, `5` fachadas. | `2` Orelhões, `2` Caldos de Cana, `2` Bandejas Extra, `1` Guaraná. | `11` `InimigoBasico` + `6` `FamintoCrianca` + `3` `FamintoRapido` + `2` `FamintoTiozao`. |
| **Fase 3 (`fase_03_feira.tscn`)** | `7552 px` (`118` tiles, `par_time=140s`) | Tema `feira`. Piso contínuo, `11` `BancaFeira`, `6` `ObstaculoPoca` (slow `130 px/s`), `6` fachadas. | `2` Orelhões, `3` Caldos de Cana, `2` Bandejas Extra, `1` Guaraná. | `7` `InimigoBasico` + `9` `FamintoCrianca` + `5` `FamintoRapido` + `3` `FamintoTiozao`. |
| **Fase 4 (`fase_04_pastelaria.tscn`)** | `3520 px` (`55` tiles, `par_time=160s`) | Tema `pastelaria`. Corredor inicial + Arena trancada (`2240..3520`) via `ArenaTrigger`/`ArenaGate`, `4` plataformas `one_way`, `5` fachadas. | `1` Orelhão pré-arena, `2` Caldos de Cana, `1` Bandeja Extra na arena, `1` Guaraná. | Corredor: `3` `InimigoBasico`, `3` `FamintoCrianca`, `2` `FamintoRapido`, `2` `FamintoTiozao`; Arena: `1` `BossCritico`. |

---

## 6. Arquitetura de Pastas e Áudio/UI (`v1.0.0`)

```text
corrida-caldo-de-cana/
├── project.godot                  # Godot 4.7 / GL Compatibility, InputMap (8 ações), 3 Autoloads
├── export_presets.cfg             # Preset Web (build/web/index.html, COOP/COEP)
├── default_bus_layout.tres        # Buses Master (Limiter), Music (LPF), SFX, Voice, UI
├── LEIAME.md                      # Guia rápido do projeto
├── assets/
│   ├── audio/                     # 5 BGMs, jingle/ambiência, 31 SFX e 23 falas autorais (.ogg)
│   ├── fonts/                     # pixel_br.fnt + pixel_br.png (fonte bitmap 16-bit PT-BR)
│   └── sprites/                   # Tiles, props, parallax/, facades/, sheets/ (14 sheets) e ui/
├── resources/                     # tileset_cidade.tres, theme_16bit.tres e 11 style_*.tres
├── scenes/
│   ├── player/                    # player.tscn, pastel_projectile.tscn
│   ├── enemies/                   # inimigo_basico, inimigo_crianca, inimigo_rapido, inimigo_tiozao, boss_critico, boss_projectile (+ faminto_*)
│   ├── items/                     # item_caldo_cana, item_guarana, item_bandeja_extra, checkpoint_orelhao
│   ├── environment/               # parallax_cidade, fachada_predio, plataforma_oneway, banca_feira, carro_bloco, obstaculo_poca, level_exit
│   ├── levels/                    # fase_01_rua.tscn a fase_04_pastelaria.tscn
│   └── ui/                        # main_menu, hud, options_panel, victory_screen, defeat_screen
└── scripts/
    ├── autoload/                  # GameManager.gd, AudioManager.gd, SettingsManager.gd
    ├── enemies/                   # enemy_base.gd (com _has_floor_ahead), faminto_*, boss_*
    ├── environment/               # scripts modulares de cenário e saída
    ├── items/                     # scripts dos coletáveis e orelhão
    ├── levels/                    # level_controller.gd, fase_04_arena_controller.gd, level_data.gd, level_tile_layout.gd
    ├── player/                    # player.gd, pastel_projectile.gd, granada_guarana.gd/.tscn, seta_mira.gd
    ├── ui/                        # main_menu.gd, hud.gd, options_panel.gd, victory_screen.gd, defeat_screen.gd
    └── utils/                     # sheet_anim.gd (+ guarana_slots.gd, turbo_label.gd, vinheta_baixa_vida.gd em scripts/)
```

### Sistema de Áudio, Configurações e UI
* **`AudioManager.gd`:** Pool polifônico de `12` canais SFX, reprodução dual-deck BGM com crossfade, DSP dinâmico (LPF `1200 Hz` e `-7 dB` na pausa; LPF `900 Hz`, pitch `0.94` e batimento cardíaco em `1 HP`; troca para BGM Turbo `142 BPM` durante Turbo/Bandeja; *ducking* `-3.5 dB` durante falas) e auto-hook em botões de UI.
* **`SettingsManager.gd` + `options_panel.tscn`:** Persiste em `user://settings.cfg` volumes e mutes por canal (`Geral`, `Música Principal`, `Efeitos e Itens`, `Vozes`), presets rápidos (`Completo`, `Sem Música`, `Só Itens`, `Mudo`), modo de tela (`Janela`/`Tela Cheia`) e redução de efeito visual em baixa vida (`low_hp_fx_reduced`).
* **Build & Deploy:** Suporta execução direta no Godot **4.7.2**, binário Windows (`CorridaDoCaldoDeCana.exe` na release `v1.0.0`) ou container WebGL via `Dockerfile` + `nginx.conf` (servindo `.wasm` com headers COOP/COEP/CORP).
