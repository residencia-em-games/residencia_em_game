# Corrida do Caldo de Cana - versão do Ryan (mecânicas)

Cópia completa e independente do projeto Godot, com as mecânicas do GDD implementadas pelo Ryan.
Ela **não substitui** a pasta `corrida-caldo-de-cana`: serve para o time abrir, jogar e ver o que mudou.

## Como abrir
1. Abra o Godot 4.7.
2. Em "Importar", escolha o arquivo `project.godot` desta pasta.
3. Aperte F5 para jogar.

## O que foi feito nas mecânicas
- 4 fases com os inimigos do GDD: comum, criança, motoboy (rápido) e tiozão. Sem inimigos de janela.
- 2 caldos de cana por fase (item de cura).
- 1 de vida: tela vermelha pulsando e 70% da velocidade.
- Turbo do caldo com a vida cheia: 140% da velocidade por 25 s, com o contador "TURBO: X s" no HUD.
- Guaraná granada: botão direito do mouse, seta de mira, máximo de 2, dois slots no HUD, explosão em área (dano 2) que nunca machuca o jogador.
- Bandeja de pastel: tiro triplo de pastéis por 8 s (o "pastel forte").
- Relógio de 11h45 a 12h00 no HUD. Se chegar a 12h00, o jogo vai para `res://scenes/ui/defeat_screen.tscn` (tela de derrota, a cargo do Italo) ou, se ela não existir, volta ao menu.

## Arquivos principais
- `scripts/autoload/GameManager.gd` (granadas, turbo, relógio, derrota por tempo)
- `scripts/player/player.gd`, `granada_guarana.gd/.tscn`, `seta_mira.gd`
- `scripts/items/item_guarana.gd`, `item_caldo_cana.gd`
- `scripts/ui/hud.gd`, `scripts/guarana_slots.gd`, `scripts/turbo_label.gd`, `scripts/vinheta_baixa_vida.gd`
- `scenes/levels/` (as 4 fases) e `scenes/enemies/`

## Observação
Esta cópia foi feita antes da entrada do áudio novo (PR #22), então os sons novos do Nicholls não estão aqui.
A integração com a pasta `corrida-caldo-de-cana` é feita em conjunto com o time.
