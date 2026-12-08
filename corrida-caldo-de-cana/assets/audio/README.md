# Áudio (SFX) — Corrida do Caldo de Cana (`equipe-base` Greybox)

Nesta branch os arquivos de áudio foram removidos para trabalho em equipe. Todas as cenas carregam os efeitos sonoros condicionalmente via `ResourceLoader.exists()`, portanto o jogo executa sem erros mesmo sem os `.wav`.

Ao adicionar os efeitos sonoros definitivos (ou gerados via `tools/colab_asset_generator.py`), mantenha exatamente os nomes abaixo nesta pasta:

- `sfx_jump.wav`
- `sfx_throw.wav`
- `sfx_hit.wav`
- `sfx_guarana.wav`
- `sfx_powerup.wav`
- `sfx_checkpoint.wav`
- `sfx_damage.wav`
- `sfx_boss_charge.wav`
