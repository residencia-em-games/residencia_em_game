<p align="center">
  <img src="docs/assets/logo_equipe35.png" alt="Logo Corrida do Caldo de Cana — Equipe 35" width="340" />
</p>

<h1 align="center">Corrida do Caldo de Cana</h1>

<p align="center">
  <strong>Jogo 2D Plataforma Lateral / Run &amp; Gun Arcade</strong> desenvolvido na <strong>Godot 4.7.2</strong> pela <strong>Equipe 35</strong> (Residência em Games — Trilha 2, IFPB Campus Santa Rita).
</p>

---

## Sobre o Jogo

Seu **Zé do Pastel** acorda atrasado antes do meio-dia e precisa atravessar o bairro até a sua pastelaria antes que a multidão de **Famintos Hipnotizados** tome conta da loja. No caminho, ele arremessa pastéis para saciar os famintos, coleta caldo de cana e guaraná e evita obstáculos pela cidade até derrotar o **Crítico Gastronômico** e ligar a moenda de cana.

- **Engine:** Godot 4.7.2 (`GL Compatibility`, resolução base `1280x720`, pixel art `Nearest`)
- **Jogue no navegador (WebGL):** https://game.italohub.cloud
- **Release `v1.0.0` (Windows `CorridaDoCaldoDeCana.exe`):** https://github.com/residencia-em-games/residencia_em_game/releases/tag/v1.0.0
- **Repositório oficial:** https://github.com/residencia-em-games/residencia_em_game
- **Quadro de atividades (GitHub Projects):** https://github.com/orgs/residencia-em-games/projects/2

---

## Mecânicas, Fases e Regras (`v1.0.0`)

- **4 Fases + Chefe Final:** `fase_01_rua` (Vizinhança), `fase_02_avenida` (Avenida), `fase_03_feira` (Feira Livre) e `fase_04_pastelaria` (Pastelaria e Arena do Chefe).
- **5 Tipos de Inimigos no Total:** 4 regulares (**Inimigo Comum**, **Criança Faminta**, **Motoboy** em *dash* após aviso `!` e **Tiozão da Pelada** com arremesso à distância) + **Boss Crítico Gastronômico** (`15 HP`, investida, arremesso de pratos e ondas de choque).
- **Bandeja Extra (`8s`):** ativa disparo triplo em leque com **Pastel de carne e açúcar**.
- **Caldo de Cana:** recupera `+1 HP` (máximo `5 HP`). Quando coletado com vida cheia (`5 HP`), concede `+50` pontos e ativa o modo **Turbo** (`140%` de velocidade por `25s`).
- **Estado Crítico (`1 HP`):** reduz a velocidade para `70%` e ativa alerta visual (vinheta vermelha pulsante, com opção suave nas configurações) e sonoro (filtro passa-baixa + batimento cardíaco).
- **Guaraná-Granada:** armazena até `2` cargas no HUD; arremessada em arco para causar `2` de dano em área (`130 px` de raio) sem ferir o jogador.
- **Vitória e Derrota:**
  - **Vitória:** derrotar o Crítico Gastronômico na Fase 4 e cruzar a saída da pastelaria para ligar a moenda de cana.
  - **Derrota:** atingir o limite global de **10 minutos reais** (`600s` / `12h00` no relógio de corrida).
  - **Respawn:** ao zerar os `5 HP`, Seu Zé retorna ao último **Orelhão** (checkpoint) ativado ou ao início da fase com vida cheia.

---

## Controles

A mira dos ataques é controlada em **8 direções pelo teclado** (sem mira livre pelo cursor do mouse; o ponteiro `SetaMira` permanece oculto na `v1.0.0`, e os botões do mouse atuam como atalhos de disparo/granada além da navegação nos menus).

| Ação | Teclas / Mouse |
| --- | --- |
| Mover | `A` / `D` ou `←` / `→` |
| Mirar (8 direções pelo teclado) | `W` / `S` / `A` / `D` ou `↑` / `↓` / `←` / `→` |
| Pular | `Espaço` ou `C` |
| Descer de plataforma *one-way* | `S` / `↓` + `Espaço` / `C` |
| Arremessar Pastel | `J`, `Z` ou `Clique Esquerdo` |
| Lançar Guaraná-granada (até 2 cargas) | `K` ou `Clique Direito` |
| Pausar / Opções | `Esc` ou `P` |

---

## Equipe 35

| Integrante | GitHub | Papel e Entregas |
| --- | --- | --- |
| **Ítalo Jefferson Lima dos Santos** | `@Italo520` | **Design de Níveis** (e Infraestrutura/Integração): arquitetura base Godot 4, métricas `64x64`, montagem das 4 fases, scripts de ambiente, proteção contra queda de inimigos em buracos (`_has_floor_ahead`), pipeline Docker/Web e release `v1.0.0` |
| **Ryan de Lima Queiroz** | `@ryanl06` | **Game Design** (e Mecânicas/UI): relógio global `600s` e derrota às `12h00`, inimigos Criança e Tiozão, Bandeja Extra (`8s`), Caldo de Cana (cura/Turbo `25s`/estado crítico `1 HP`), Guaraná-granada (`K`/Clique Direito), `SettingsManager`, Opções, Pausa, Vitória e Derrota |
| **Rafael Félix Santana** | `@raf3nix` | **Arte Design**: 22 itens criados no Aseprite (6 personagens, 6 itens/projéteis, 2 efeitos e 8 elementos de cenário), 14 sprite sheets animados, 12 camadas parallax, 18 módulos de fachada, fonte bitmap PT-BR (`pixel_br.fnt`, 109 glifos) e UI Kit 9-slice (`theme_16bit.tres`) |
| **Joseph Nichollas Abreu Cavalcante** | `@josephcavalcante` | **Design de Som** (e Integração): `default_bus_layout.tres`, `AudioManager.gd` (12 canais SFX, crossfade dual-deck, DSP dinâmico, fix WebGL), 5 trilhas BGM 16-bit + jingle + ambiência, 31 SFXs em Python, 23 dublagens autorais sem IA e integração dos PRs `#20`–`#22` e `#24`–`#26` |

---

## Como Executar

### 1. Navegador (WebGL)
- Acesse diretamente: https://game.italohub.cloud (requer navegador moderno com suporte a WebGL e WebAssembly).

### 2. Executável Windows (`v1.0.0`)
1. Baixe `CorridaDoCaldoDeCana.exe` na página da release: https://github.com/residencia-em-games/residencia_em_game/releases/tag/v1.0.0
2. Execute o arquivo diretamente no Windows x64 (não requer extração nem arquivos externos).

### 3. Projeto-fonte (Godot 4.7.2) ou Docker
1. Abra a **Godot 4.7.2-stable** (`GL Compatibility`).
2. Importe `corrida-caldo-de-cana/project.godot` e execute a cena principal (`res://scenes/ui/main_menu.tscn`).
3. Para build Web em container, utilize o `Dockerfile` e o `nginx.conf` na raiz do repositório.

---

## Créditos e Assets de Terceiros

- **Arte e Animações:** 100% autorais em pixel art no **Aseprite** (por Rafael Félix Santana).
- **Vozes e Efeitos Sonoros:** 23 falas autorais gravadas sem IA e efeitos sintetizados em Python (por Joseph Nichollas Abreu Cavalcante), com adaptação de áudio original de telefone orelhão Telebrás (`https://www.youtube.com/watch?v=bAv-4Bv3vVM`) para `sfx_checkpoint_orelhao.ogg`.
- **Trilha Sonora (BGM):** composições e arranjos 16-bit gerados via scripts Python do projeto utilizando como base melódica a música *"Afternoon of Konoha"* (Toshio Masuda / *Naruto*).
- **Tecnologias Utilizadas:** Godot Engine `4.7.2-stable`, Aseprite, Python (`numpy`, `scipy`, `soundfile`, `Pillow`, `imageio-ffmpeg`), Docker/Nginx e Git/GitHub.

Documentação complementar no repositório:
- [PRD do Projeto](PRD.md)
- [Plano de Execução](docs/PLAN_EXECUCAO.md)
- [Plano de Sound Design](docs/PLANO_SOUND_DESIGN.md)
- [Relatório de Entregas da Equipe](docs/RELATORIO_ENTREGAS_EQUIPE.md)
