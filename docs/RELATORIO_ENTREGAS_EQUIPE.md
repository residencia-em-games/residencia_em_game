# Relatório de Entregas por Função — Equipe 35 (*Corrida do Caldo de Cana*)

Documento consolidado com o histórico completo de entregas, responsabilidades por função e mapeamento de cards/issues do repositório `residencia-em-games/residencia_em_game` até **11/12/2026**.

---

## Resumo por Integrante e Função

| Integrante | GitHub | Função | Principais Entregas | Issues / Cards Associados |
| --- | --- | --- | --- | --- |
| **Italo** | `@Italo520` | **Design de Níveis** (e Infra/Integração) | Arquitetura base Godot 4, métricas `64x64`, montagem das 4 fases, pipeline Docker/Web e proteção contra queda de inimigos em buracos | `#1` (fechada), `#2` (fechada), `#3`, `#4`, `#16` |
| **Nichollas** | `@josephcavalcante` | **Design de Som** | Plano de Sound Design, `AudioBusLayout`, `AudioManager` polifônico com DSP dinâmico, BGMs 16-bit, 30+ SFXs, vozes autorais e controles de volume/mute por canal | `#10` (fechada), `#11` (fechada), `#17` (fechada), `#18` (fechada), `#19` (pronta p/ fechar) |
| **Ryan** | `@ryanl06` | **Game Design** | Mecânicas completas do GDD (Guaraná-granada, Turbo, Estado Crítico 1 HP, Pastel Forte/triplo, relógio 11h45–12h00, novos inimigos), atalho `K`, `SettingsManager`, fluxo de Pausa/Opções/Derrota | `#5`, `#6`, `#12`, `#13`, `#14`, `#15` |
| **Raphael** | `@raf3nix` | **Arte Design** | Cenário completo em 16-bit retrô pixel art (Calçadão de Ipanema, asfalto, tijolos, props limpos, parallax 4 temas, fachadas modulares), conversão dos 14 GIFs em sprite sheets animados, fonte PT-BR, UI Kit 9-slice e tema dos menus/HUD | `#7`, `#8`, `#9` |

---

## 1. Italo (`@Italo520`) — Design de Níveis (e Infraestrutura Base)

### Histórico já integrado na `main`
- **Fundação e Métricas (`91ad702`, `a319e71` — Issue `#1` fechada):** estrutura inicial do projeto Godot 4 (`PRD.md`, `docs/PLAN_EXECUCAO.md`), grid `64x64 px`, `TileMapLayer`, `tileset_cidade.tres`, `level_controller.gd`, `level_data.gd`, `fase_04_arena_controller.gd` e protótipo jogável das 4 fases (`fase_01_rua.tscn`, `fase_02_avenida.tscn`, `fase_03_feira.tscn`, `fase_04_pastelaria.tscn`).
- **Infraestrutura Web / Docker (`3e4d2fc`, `2b30ed3` — Issue `#2` fechada):** `Dockerfile` multi-stage com Godot `4.7.2-stable` + templates Web, `nginx.conf` com headers de isolamento (`COOP`/`COEP`/`CORP`) e `export_presets.cfg`.

### Atualizações desta entrega (`feat/level-design-protecao-bordas`)
- **Proteção contra queda de inimigos em buracos e degraus:**
  - `corrida-caldo-de-cana/scripts/enemies/enemy_base.gd`: implementação de `_has_floor_ahead(dir, look_ahead_x, max_drop)` usando raycast na layer `World` à frente dos pés.
  - `corrida-caldo-de-cana/scripts/enemies/faminto_basico.gd`: patrulha inverte direção na borda de vãos/plataformas e perseguição (`CHASE`) para antes de cair no buraco.
  - `corrida-caldo-de-cana/scripts/enemies/faminto_rapido.gd`: Motoboy interrompe o `DASH` e zera velocidade antes da borda.
  - `corrida-caldo-de-cana/scripts/enemies/boss_critico.gd`: proteção de borda adicionada ao ataque `CHARGE`.
- **Documentação de rastreabilidade:** criação de `docs/RELATORIO_ENTREGAS_EQUIPE.md`.

### Status nos Cards / Issues
- `#1` e `#2`: **Concluídas (Closed)**.
- `#3` e `#4`: **Em andamento / Validação final** — fases 1–4 estruturadas e jogáveis; ajustar/revisar apenas se houver novos pontos de spawn ou balanceamento de itens após playtest.
- `#16`: **Em validação (QA/Web)** — build Docker/Web validado localmente em `http://localhost:8085`; pendente merge final na `main` e deploy no Coolify.

---

## 2. Nichollas (`@josephcavalcante`) — Design de Som

### Histórico já integrado na `main`
- **Documentação & Arquitetura (`1186930`, `5e417b0`, PR `#20` — Issues `#17` e `#18` fechadas):** `docs/PLANO_SOUND_DESIGN.md`, `docs/PROMPTS_SUNO_UDIO_TRILHA.md`, `default_bus_layout.tres` (`Master`, `Music` com `LowPassFilter`, `SFX`, `Voice`, `UI`) e `AudioManager.gd` com pool polifônico, dual-deck BGM com crossfade e DSP reativo (Pausa, 1 HP Crítico, Turbo).
- **Trilhas BGM Brasileiras (`36665ce`, PR `#21` — Issue `#10` fechada):** `bgm_menu_manha.ogg`, `bgm_corrida_piseiro_16bit.ogg`, `bgm_corrida_piseiro_turbo_16bit.ogg`, `bgm_boss_critico_16bit.ogg`, `bgm_vitoria_expediente.ogg` e geradores em `tools/`.
- **Suíte Completa de SFX (`ce19140`, PR `#22` — Issue `#11` fechada):** 30+ efeitos sonoros (`sfx_pastel_hit`, `sfx_caldo_heal`, `sfx_caldo_turbo`, `sfx_guarana_explode`, `sfx_boss_*`, etc.).
- **Dublagens & Mixagem Vocal (`048d7a4`, `0515f69`, PRs `#25` e `#26` — Issue `#19`):** vozes autorais com round-robin e sidechain ducking (`vo_executivo_rodizio_*`, `vo_crianca_*`, `vo_tiozao_*`, `vo_boss_*`) e correções de playback WebGL (`default_playback_type.web=0`).

### Atualizações desta entrega (`feat/sound-settings-audio`)
- `corrida-caldo-de-cana/scripts/autoload/AudioManager.gd`:
  - Novas APIs para o menu de Opções: `set_bus_gain_normalized(bus_name, norm_0_to_1)`, `set_bus_muted(bus_name, muted)` e `is_bus_muted(bus_name)`, preservando a mixagem original (`_DEFAULT_BUS_DB`) em `100%`.
  - Proteção no `_update_dynamic_dsp()` para respeitar `_music_muted_by_user` sem reativar a música quando mutada pelo jogador.
  - Tratamento de contexto para `defeat_screen.tscn` em `_sync_scene_context()`.

### Status nos Cards / Issues
- `#10`, `#11`, `#17`, `#18`: **Concluídas (Closed)**.
- `#19`: **Pronta para fechar** — dublagens e vozes de Executivo/Motoboy, Criança, Tiozão e Boss já integradas nos PRs `#25` e `#26`.

---

## 3. Ryan (`@ryanl06`) — Game Design

### Histórico já integrado na `main`
- **Mecânicas Completas do GDD (`50e7ff4`..`8445b15`, `34f88fb`, PRs `#23` e `#24`):**
  - Sistema de **Guaraná-Granada** (`granada_guarana.gd`, máximo 2, dano em área 2 sem ferir o jogador, slots no HUD).
  - **Caldo de Cana** (`item_caldo_cana.gd`) com cura `+1 HP` ou **Turbo** (`140%` velocidade por `25s` quando vida cheia + label `TURBO`).
  - **Estado Crítico (`1 HP`)**: redução de velocidade para `70%` + vinheta vermelha pulsante (`vinheta_baixa_vida.gd`).
  - **Bandeja Extra (`8s`)**: disparo triplo de pastéis (`player.gd`).
  - **Relógio (`11h45–12h00`)** com derrota ao atingir `12h00` (`GameManager.gd`).
  - Novos inimigos: **Criança Faminta** (`inimigo_crianca.tscn`) e **Tiozão da Pelada** (`inimigo_tiozao.tscn` com arremesso à distância).

### Atualizações desta entrega (`feat/game-design-controles-opcoes`)
- **Controles & Granada pelo Teclado:**
  - `corrida-caldo-de-cana/project.godot`: adição da tecla `K` à ação `granada` (mantendo clique direito) e registro do autoload `SettingsManager`.
  - `corrida-caldo-de-cana/scripts/player/player.gd`: ocultação da seta de mira (`SetaMira`), arremesso da granada pela direção do teclado (`get_aim_direction()` com arco frontal) e envio do flag `is_strong` ao `pastel_projectile` durante o tiro triplo (`Bandeja Extra`).
- **Sistema de Configurações & Fluxo Completo de Telas:**
  - `corrida-caldo-de-cana/scripts/autoload/SettingsManager.gd`: persistência em `user://settings.cfg`, presets rápidos de som (`Completo`, `Sem Música`, `Só Itens`, `Mudo`), controle individual por canal (`Geral`, `Música`, `Efeitos/Itens`, `Vozes`), modo de tela (`Janela`/`Tela Cheia`) e conforto visual (`Alerta 1 Vida: Normal/Suave`).
  - `corrida-caldo-de-cana/scripts/vinheta_baixa_vida.gd`: suporte ao modo suave (`low_hp_fx_reduced`).
  - `corrida-caldo-de-cana/scripts/ui/options_panel.gd` + `options_panel.tscn`: menu de opções acessível pelo Menu Principal e pela Pausa.
  - `corrida-caldo-de-cana/scripts/ui/defeat_screen.gd` + `defeat_screen.tscn`: implementação oficial da tela de derrota das `12h00` referenciada por `GameManager.DEFEAT_SCENE`.
  - Atualização da lógica de `main_menu.gd`, `victory_screen.gd`, `hud.gd` (pausa com `Reiniciar Fase` e `Opções`), `guarana_slots.gd` e `turbo_label.gd`.

### Status nos Cards / Issues
- `#6`, `#13`, `#14`: **Implementadas em código** (mecânicas + pastel forte/triplo integrados).
- `#15`: **Implementada** — HUD completa, relógio, Vitória e agora **Derrota (`defeat_screen.tscn`)** + **Opções** integradas.
- `#5` e `#12`: **Pendentes de documentação/entrega final** (tabela final de balanceamento e Ficha de Entrega da Equipe 35 / roteiro da apresentação).

---

## 4. Raphael (`@raf3nix`) — Arte Design

### Histórico já integrado na `main`
- **Sprites iniciais (`0515f69`, PR `#26`):** primeira integração de sprites estáticos de personagens e objetos modulares.

### Atualizações desta entrega (`feat/arte-cenario-16bit-animacoes-ui`)
- **Padrão Pixel Art `2x2` na Engine (`project.godot`):** `default_texture_filter=0` (`Nearest`), `snap_2d_transforms_to_pixel=true` e `snap_2d_vertices_to_pixel=true`.
- **Cenário 16-bit Retrô Completo:**
  - **Tiles (`64x64`, `32x32` → `2x NEAREST`, emenda contínua):** `tile_asfalto.png`, `tile_calcada.png` (padrão **Calçadão de Ipanema** em paleta suave para leitura dos personagens) e `tile_parede_urbana.png`.
  - **Props com bordas limpas (alpha binário):** `carro.png`, `toldo.png`, `banca_feira.png`, `orelhao.png`, `poca_caldo.png` e `pastelaria.png`.
  - **Parallax da Cidade (`assets/sprites/parallax/` + `parallax_cidade.gd/.tscn`):** 12 camadas pixel art (céu com dithering 16-bit, sol/nuvens pixeladas, horizonte distante com caixas d'água/antenas e camada média) para os 4 temas (`rua`, `avenida`, `feira`, `pastelaria`).
  - **Fachadas Modulares (`assets/sprites/facades/` + `fachada_predio.gd/.tscn`):** 18 módulos 16-bit para `sobrado`, `comercio`, `predio` e `barraca_fundo` preservando `width`, `height` e `wall_color`.
- **Animação dos 14 GIFs em Sprite Sheets (`assets/sprites/sheets/` + `scripts/utils/sheet_anim.gd`):**
  - Personagens & Inimigos: `seu_ze_sheet.png`, `inimigo_comum_sheet.png`, `crianca_faminta_sheet.png`, `motoboy_sheet.png` (`96x96`), `tiozao_sheet.png` (`96x96`) e `critico_sheet.png` (`144x144`).
  - Itens, Projéteis & VFX: `caldo_cana_sheet.png`, `guarana_sheet.png`, `bandeja_pasteis_sheet.png`, `pastel_comum_sheet.png`, `pastel_carne_acucar_sheet.png`, `prato_sheet.png`, `onda_chefao_sheet.png` (`48x48`, 5f) e `explosao_guarana_sheet.png` (`192x192`, 7f) integrados em suas cenas/scripts.
- **UI Kit, Fonte Bitmap PT-BR & Telas (`assets/sprites/ui/`, `assets/fonts/`, `resources/`):**
  - 14 peças 9-slice (`ui_btn_primary_*`, `ui_btn_secondary_*`, `ui_panel_wood`, `ui_panel_dark`, `ui_sign_banner`, `ui_slot_frame`, `ui_bar_*`).
  - Fonte pixelada `pixel_br.fnt` + `pixel_br.png` (109 glifos com acentuação completa PT-BR).
  - Tema compartilhado `theme_16bit.tres` + 11 `style_*.tres` aplicados em `main_menu.tscn`, `options_panel.tscn`, `hud.tscn` (copos de caldo animados + latinhas de guaraná), `victory_screen.tscn` e `defeat_screen.tscn`.

### Status nos Cards / Issues
- `#7` (Seu Zé animado) e `#9` (itens, VFX, ícones do HUD e cenário 16-bit): **Implementadas**.
- `#8` (sprites dos inimigos): **Parcial/avançada** — todos os 4 inimigos + Crítico estão animados; falta apenas definir se haverá sprite separado de "saciado/feliz" além da animação atual de coração + salto/fade.

---

## 5. Guia de Separação em Commits / PRs por Responsabilidade

Caso o push via `github-mcp-server` esteja disponível ou seja feito via Git CLI local, a divisão recomendada em 4 branches/PRs independentes para a `main` é:

1. **`feat/arte-cenario-16bit-animacoes-ui` (Raphael — Arte Design):** `assets/sprites/**`, `assets/fonts/**`, `resources/theme_16bit.tres` + `style_*.tres`, `scripts/utils/sheet_anim.gd`, `scripts/environment/**`, `scenes/environment/**`, cenas/visuais de sprites animados e `[rendering]` em `project.godot`.
2. **`feat/audio-controles-opcoes` (Nichollas — Design de Som):** `scripts/autoload/AudioManager.gd`.
3. **`feat/game-design-controles-opcoes-fluxo` (Ryan — Game Design):** `scripts/autoload/SettingsManager.gd`, `[autoload]`/`[input]` em `project.godot`, `scripts/player/player.gd`, `scripts/vinheta_baixa_vida.gd`, `scenes/ui/*.tscn` e `scripts/ui/*.gd`, `scripts/guarana_slots.gd`, `scripts/turbo_label.gd`.
4. **`feat/level-design-protecao-bordas-docs` (Italo — Design de Níveis):** `_has_floor_ahead` em `enemy_base.gd`, `faminto_basico.gd`, `faminto_rapido.gd`, `boss_critico.gd` e `docs/RELATORIO_ENTREGAS_EQUIPE.md`.
