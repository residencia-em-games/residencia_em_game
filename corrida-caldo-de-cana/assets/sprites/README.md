# Sprites — Corrida do Caldo de Cana (`equipe-base` Greybox)

Esta branch usa placeholders visuais (`ColorRect` / `GradientTexture2D`) para permitir o desenvolvimento e testes sem os PNGs finais.
Para integrar os sprites gerados pela equipe de Arte ou pelo script `tools/colab_asset_generator.py`, salve os arquivos nesta pasta respeitando exatamente os nomes, transparências e dimensões do `PRD.md`:

## Grupo A — Personagens & Itens (RGBA com fundo transparente)
- `player_idle.png` — `64x64` px
- `faminto_basico.png` — `64x64` px
- `faminto_rapido.png` — `64x64` px
- `boss_critico.png` — `128x128` px
- `pastel.png` — `32x32` px
- `guarana.png` — `32x32` px
- `bandeja_extra.png` — `48x48` px

## Grupo B — Objetos Modulares (RGBA com fundo transparente)
- `carro.png` — `192x96` px
- `toldo.png` — `192x64` px
- `banca_feira.png` — `192x128` px
- `orelhao.png` — `64x128` px
- `poca_caldo.png` — `128x32` px
- `pastelaria.png` — `320x256` px

## Grupo C — Tiles do `TileMapLayer` (RGB opaco, sem transparência)
- `tile_asfalto.png` — `64x64` px
- `tile_calcada.png` — `64x64` px
- `tile_parede_urbana.png` — `64x64` px
