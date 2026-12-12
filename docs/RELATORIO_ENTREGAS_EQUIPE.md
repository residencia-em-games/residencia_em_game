# Relatório de Entregas por Função — Equipe 35 (*Corrida do Caldo de Cana*)

Documento consolidado com o histórico completo de entregas, responsabilidades por função e mapeamento de cards/issues do repositório [`residencia-em-games/residencia_em_game`](https://github.com/residencia-em-games/residencia_em_game) até a release **`v1.0.0`** (**12/12/2026**).

- **Repositório:** https://github.com/residencia-em-games/residencia_em_game
- **Quadro de Atividades (GitHub Projects):** https://github.com/orgs/residencia-em-games/projects/2
- **Issues (19 cards fechados):** https://github.com/residencia-em-games/residencia_em_game/issues?q=is%3Aissue
- **Release `v1.0.0` (`CorridaDoCaldoDeCana.exe`):** https://github.com/residencia-em-games/residencia_em_game/releases/tag/v1.0.0
- **Build WebGL publicada:** https://game.italohub.cloud

---

## Resumo por Integrante e Função

| Integrante | GitHub | Função | Principais Entregas | Issues / Cards Associados |
| --- | --- | --- | --- | --- |
| **Ítalo Jefferson Lima dos Santos** | `@Italo520` | **Design de Níveis** (e Infra/Integração) | Arquitetura base Godot 4, métricas `64x64`, montagem das 4 fases (`fase_01_rua` a `fase_04_pastelaria`), scripts de níveis e ambiente, proteção contra queda de inimigos em buracos, pipeline Docker/Web e publicação da release `v1.0.0` | `#1`, `#2`, `#3`, `#4`, `#16` (todas fechadas) |
| **Joseph Nichollas Abreu Cavalcante** | `@josephcavalcante` | **Design de Som** (e Integração) | Plano de Sound Design, `AudioBusLayout`, `AudioManager` (pool 12 canais SFX, crossfade dual-deck, DSP dinâmico, auto-hook de botões, APIs de Opções e fix WebGL), 5 BGMs 16-bit + jingle + ambiência, 31 SFXs (`tools/build_sfx_*.py`), 23 falas autorais sem IA e integração dos PRs `#20`, `#21`, `#22`, `#24`, `#25`, `#26` | `#10`, `#11`, `#17`, `#18`, `#19` (todas fechadas) |
| **Ryan de Lima Queiroz** | `@ryanl06` | **Game Design** | Mecânicas completas do GDD (Guaraná-granada até 2 slots, Turbo `140%` 25s, Estado Crítico `1 HP` 70% vel., Bandeja Extra `8s` com tiro triplo `is_strong`, relógio global `600s` com derrota às `12h00`, novos inimigos Criança e Tiozão), atalho `K`, `SettingsManager` e telas de Opções, Pausa, Vitória e Derrota | `#5`, `#6`, `#12`, `#13`, `#14`, `#15` (todas fechadas) |
| **Rafael Félix Santana** | `@raf3nix` | **Arte Design** | 22 itens próprios criados no Aseprite (6 personagens, 6 itens/projéteis, 2 efeitos e 8 elementos de cenário), 14 sprite sheets animados (`sheet_anim.gd`), 12 camadas parallax, 18 módulos de fachada, fonte bitmap PT-BR (`pixel_br.fnt`, 109 glifos), 14 peças UI 9-slice, `theme_16bit.tres` e 11 `style_*.tres` | `#7`, `#8`, `#9` (todas fechadas) |

---

## 1. Ítalo Jefferson Lima dos Santos (`@Italo520`) — Design de Níveis (e Infraestrutura/Integração)

### Entregas integradas na `main` / `v1.0.0`
- **Fundação, Métricas e Arquitetura de Fases (`91ad702`, `a319e71` — Issue `#1` fechada):** estrutura inicial do projeto Godot 4 (`PRD.md`, `docs/PLAN_EXECUCAO.md`), grid `64x64 px`, `TileMapLayer`, `tileset_cidade.tres`, `level_controller.gd`, `level_data.gd`, `level_tile_layout.gd`, `fase_04_arena_controller.gd`, os 7 scripts de `scripts/environment/` (`banca_feira.gd`, `carro_bloco.gd`, `fachada_predio.gd`, `level_exit.gd`, `obstaculo_poca.gd`, `parallax_cidade.gd`, `plataforma_oneway.gd`) e as 4 fases (`fase_01_rua.tscn`, `fase_02_avenida.tscn`, `fase_03_feira.tscn`, `fase_04_pastelaria.tscn`).
- **Infraestrutura Web / Docker e Release (`3e4d2fc`, `2b30ed3`, `v1.0.0` — Issues `#2` e `#16` fechadas):** `Dockerfile` multi-stage com Godot `4.7.2-stable` + templates Web, `nginx.conf` com headers de isolamento (`COOP`/`COEP`/`CORP`), `export_presets.cfg`, deploy em `https://game.italohub.cloud` e publicação da release `v1.0.0` (`0163786`) com o executável Windows `CorridaDoCaldoDeCana.exe` (`112.786.048` bytes).
- **Proteção contra queda de inimigos em buracos e degraus (`0163786`):**
  - `corrida-caldo-de-cana/scripts/enemies/enemy_base.gd`: implementação de `_has_floor_ahead(dir, look_ahead_x, max_drop)` usando raycast na layer `World` à frente dos pés.
  - `corrida-caldo-de-cana/scripts/enemies/faminto_basico.gd`: patrulha inverte direção na borda de vãos/plataformas e perseguição (`CHASE`) para antes de cair no buraco.
  - `corrida-caldo-de-cana/scripts/enemies/faminto_rapido.gd`: Motoboy interrompe o `DASH` e zera velocidade antes da borda.
  - `corrida-caldo-de-cana/scripts/enemies/boss_critico.gd`: proteção de borda adicionada ao ataque `CHARGE`.
- **Integração final e rastreabilidade (`8c700f9`, `72b7d52`, `41d5e83`, `0163786`):** consolidação das entregas finais da equipe na `main` e criação de `docs/RELATORIO_ENTREGAS_EQUIPE.md`.

### Status nos Cards / Issues
- `#1`, `#2`, `#3`, `#4` e `#16`: **Concluídas (Closed)** até a tag `v1.0.0`. *(Nota de playtest pós-release: em `fase_03_feira.tscn`, o nó `ItemCaldoDeCana3` ficou sem propriedade `position` explícita na cena, permanecendo em `(0,0)`.)*

---

## 2. Joseph Nichollas Abreu Cavalcante (`@josephcavalcante`) — Design de Som e Integração

### Entregas integradas na `main` / `v1.0.0`
- **Documentação & Arquitetura (`1186930`, `5e417b0`, PR `#20` — Issues `#17` e `#18` fechadas):** `docs/PLANO_SOUND_DESIGN.md`, `docs/PROMPTS_SUNO_UDIO_TRILHA.md`, `default_bus_layout.tres` (`Master` com `Limiter`, `Music` com `LowPassFilter`, `SFX`, `Voice`, `UI`) e `AudioManager.gd` com pool polifônico de `12` canais SFX, dual-deck BGM com crossfade, auto-hook nos botões de UI e DSP reativo (Pausa, `1 HP` Crítico, Turbo).
- **Trilhas BGM Brasileiras (`36665ce`, PR `#21` — Issue `#10` fechada):** `5` trilhas (`bgm_menu_manha.ogg`, `bgm_corrida_piseiro_16bit.ogg`, `bgm_corrida_piseiro_turbo_16bit.ogg`, `bgm_boss_critico_16bit.ogg`, `bgm_vitoria_expediente.ogg`) + `jingle_fase_concluida.ogg` + stingers (`sfx_boss_transition.ogg`, `sfx_turbo_transition.ogg`), sintetizadas via scripts Python (`tools/build_konoha_br_remix.py`, `tools/build_other_bgms_br.py`) utilizando como base melódica *"Afternoon of Konoha"* (Toshio Masuda / *Naruto*).
- **Suíte Completa de SFX (`ce19140`, PR `#22` — Issue `#11` fechada):** `31` arquivos `sfx_*.ogg` + `amb_moenda_vitoria.ogg` gerados em Python (`tools/build_sfx_suite_br.py` com 30 ativos de combate/mundo/UI/ambiência + `sfx_meter_full.ogg`, `tools/build_sfx_combat.py`, `tools/build_sfx_world.py`), incluindo adaptação do áudio original do orelhão Telebrás (`https://www.youtube.com/watch?v=bAv-4Bv3vVM`) em `sfx_checkpoint_orelhao.ogg`.
- **Dublagens Autorais & Mixagem Vocal (`048d7a4`, `0515f69`, PRs `#25` e `#26` — Issue `#19` fechada):** `23` falas autorais gravadas sem IA com round-robin e sidechain ducking (`vo_executivo_rodizio_01..05` [5], `vo_crianca_01..05` [5], `vo_tiozao_01..06` [6], `vo_boss_*` [7]) e correções de playback WebGL (`default_playback_type.web=0`).
- **Integração de PRs da Equipe:** merge e integração das mecânicas do Ryan (`PR #24` sobre o `PR #23`) e dos sprites iniciais + vozes (`PR #26`).
- **Controles de Áudio para Opções (`72b7d52`):**
  - `corrida-caldo-de-cana/scripts/autoload/AudioManager.gd`: APIs `set_bus_gain_normalized(bus_name, norm_0_to_1)`, `set_bus_muted(bus_name, muted)` e `is_bus_muted(bus_name)`, preservando `_DEFAULT_BUS_DB` em `100%`, proteção para respeitar `_music_muted_by_user` no `_update_dynamic_dsp()`, e suporte a `defeat_screen.tscn` em `_sync_scene_context()`.

### Status nos Cards / Issues
- `#10`, `#11`, `#17`, `#18` e `#19`: **Concluídas (Closed)**.

---

## 3. Ryan de Lima Queiroz (`@ryanl06`) — Game Design

### Entregas integradas na `main` / `v1.0.0`
- **Mecânicas Completas do GDD (`50e7ff4`..`8445b15`, `34f88fb`, PRs `#23` e `#24`):**
  - Sistema de **Guaraná-Granada** (`granada_guarana.gd`, máximo `2` cargas, explosão em área de `130 px` com dano `2` nos inimigos sem ferir o jogador, slots no HUD `guarana_slots.gd`).
  - **Caldo de Cana** (`item_caldo_cana.gd`) com cura `+1 HP` ou **Turbo** (`140%` velocidade por `25s` + `+50` pts quando vida cheia, exibido em `turbo_label.gd`).
  - **Estado Crítico (`1 HP`)**: redução de velocidade para `70%` + vinheta vermelha pulsante (`vinheta_baixa_vida.gd`).
  - **Bandeja Extra (`8s`)**: disparo triplo de pastéis em leque (`-15°`, `0°`, `+15°` em `player.gd`).
  - **Timer Global (`TEMPO_LIMITE = 600.0s` / 10 min reais):** derrota ao atingir `12h00` (`GameManager.gd` → `time_up` → `game_over()`), enquanto zerar os `5 HP` faz respawn no último `checkpoint_orelhao` ativado. *(Observação técnica da `v1.0.0`: `GameManager.get_clock_text()` existe no código para calcular `11h45–12h00`, mas `hud.gd` exibe o `clock_label` estático de cada fase: `11h35`, `11h45`, `11h55`, `12h00`.)*
  - Novos inimigos: **Criança Faminta** (`inimigo_crianca.tscn`, `1 HP`) e **Tiozão da Pelada** (`inimigo_tiozao.tscn`, `3 HP`, com arremesso de garrafa à distância via `boss_projectile.tscn`).
- **Controles, Granada pelo Teclado e Sistema de Configurações (`41d5e83`):**
  - `corrida-caldo-de-cana/project.godot`: adição da tecla `K` à ação `granada` (mantendo clique direito) e registro do autoload `SettingsManager`.
  - `corrida-caldo-de-cana/scripts/player/player.gd`: ocultação intencional da seta de mira (`_aim_arrow.visible = false` em `SetaMira`), arremesso da granada em arco frontal pela direção do teclado (`get_aim_direction()` em 8 direções, sem mira livre por cursor do mouse) e envio do flag `is_strong` ao `pastel_projectile` durante o tiro triplo (`Bandeja Extra`).
  - `corrida-caldo-de-cana/scripts/autoload/SettingsManager.gd`: persistência em `user://settings.cfg`, presets rápidos de som (`Completo`, `Sem Música`, `Só Itens`, `Mudo`), controle individual por canal (`Geral`, `Música`, `Efeitos/Itens`, `Vozes`), modo de tela (`Janela`/`Tela Cheia`) e conforto visual (`Alerta 1 Vida: Normal/Suave`).
  - `corrida-caldo-de-cana/scripts/vinheta_baixa_vida.gd`: suporte ao modo suave (`low_hp_fx_reduced`).
  - `corrida-caldo-de-cana/scripts/ui/options_panel.gd` + `options_panel.tscn`: menu de opções acessível pelo Menu Principal e pela Pausa.
  - `corrida-caldo-de-cana/scripts/ui/defeat_screen.gd` + `defeat_screen.tscn`: tela oficial de derrota das `12h00` referenciada por `GameManager.DEFEAT_SCENE`.
  - Atualização da lógica de `main_menu.gd`, `victory_screen.gd`, `hud.gd` (pausa com `Reiniciar Fase` e `Opções`), `guarana_slots.gd` e `turbo_label.gd`.

### Status nos Cards / Issues
- `#5`, `#6`, `#12`, `#13`, `#14` e `#15`: **Fechadas no GitHub (`Closed`)** após entrega das mecânicas, telas e documentação final de entrega (Ficha de Entrega da Equipe 35).

---

## 4. Rafael Félix Santana (`@raf3nix`) — Arte Design

### Entregas integradas na `main` / `v1.0.0`
- **Sprites iniciais (`0515f69`, PR `#26`):** primeira integração de sprites estáticos de personagens e objetos modulares.
- **Produção Completa em Aseprite (22 itens de arte do jogo) e Integração 16-bit (`8c700f9`):**
  - **6 Personagens:** Seu Zé (`seu_ze_sheet.png`), Criança faminta (`crianca_faminta_sheet.png`), Inimigo comum (`inimigo_comum_sheet.png`), Motoboy (`motoboy_sheet.png`, `96x96`), Tiozão da pelada (`tiozao_sheet.png`, `96x96`) e Crítico gastronômico (`critico_sheet.png`, `144x144`).
  - **6 Itens / Projéteis:** Guaraná (`guarana_sheet.png`), Caldo de cana (`caldo_cana_sheet.png`), Pastel de vento (`pastel_comum_sheet.png`), Pastel de carne e açúcar (`pastel_carne_acucar_sheet.png`), Bandeja de pastéis (`bandeja_pasteis_sheet.png`) e Prato (`prato_sheet.png`).
  - **2 Efeitos (VFX):** Explosão do guaraná (`explosao_guarana_sheet.png`, `192x192`, 7 frames) e Onda do chefão (`onda_chefao_sheet.png`, `48x48`, 5 frames).
  - **8 Elementos de Cenário:** Tileset do chão (`tile_asfalto.png`, `tile_calcada.png` no padrão **Calçadão de Ipanema**, `tile_parede_urbana.png`), Carro (`carro.png`), Orelhão (`orelhao.png`), Tendas/bancas (`toldo.png`, `banca_feira.png`, módulos `barraca_*`), Casas e Prédios (`pastelaria.png` + `18` módulos em `assets/sprites/facades/` + `fachada_predio.gd/.tscn`), Árvores integradas às camadas de cenário/parallax e Céu (`parallax/sky_*.png` + `12` camadas em `assets/sprites/parallax/`). Inclui também `poca_caldo.png`.
  - **Animação e Padrão Pixel Art `2x2`:** `14` sprite sheets animados via `scripts/utils/sheet_anim.gd` + `default_texture_filter=0` (`Nearest`), `snap_2d_transforms_to_pixel=true` e `snap_2d_vertices_to_pixel=true` em `project.godot`.
  - **UI Kit, Fonte Bitmap PT-BR & Telas (`assets/sprites/ui/`, `assets/fonts/`, `resources/`):** `14` peças 9-slice (`ui_btn_primary_*`, `ui_btn_secondary_*`, `ui_panel_wood`, `ui_panel_dark`, `ui_sign_banner`, `ui_slot_frame`, `ui_bar_*`), fonte pixelada `pixel_br.fnt` + `pixel_br.png` (`109` glifos com acentuação completa PT-BR), tema `theme_16bit.tres` + `11` `style_*.tres` aplicados em `main_menu.tscn`, `options_panel.tscn`, `hud.tscn`, `victory_screen.tscn` e `defeat_screen.tscn`.

### Status nos Cards / Issues
- `#7`, `#8` e `#9`: **Fechadas no GitHub (`Closed`)**. Na `v1.0.0`, o estado saciado dos inimigos é exibido com o efeito de coração + salto/fade (`satisfied_heart.gd`).
