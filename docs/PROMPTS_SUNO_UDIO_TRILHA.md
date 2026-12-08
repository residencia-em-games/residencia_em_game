# Prompts Suno / Udio + Conversor Híbrido — *Corrida do Caldo de Cana*

Este guia acompanha a **Issue #10** para permitir que você teste versões geradas por IA (**Suno** ou **Udio**) e converta qualquer faixa aprovada diretamente para o formato `.ogg` com loop perfeito e volume normalizado na Godot 4.

> **Importante para a Rubrica:** A trilha base em 16-bits já gerada pelo script autoral `tools/generate_bgm_16bit.py` é 100% original da equipe. Se você gerar takes no Suno/Udio e aprovar algum, lembre-se de marcar como **Instrumental** (sem vocais) e registrar na Ficha de Entrega se utilizou geração assistida por IA.

---

## 1. Prompts Prontos (Suno / Udio — Modo *Instrumental*)

### 1.1. `bgm_corrida_piseiro_16bit.ogg` (Fases 1, 2 e 3)
* **Título sugerido:** `Manhã na Pastelaria (Piseiro 16-bit)`
* **Style / Tags:**
  ```text
  16-bit SNES chiptune, Brazilian Piseiro, Forro, Brega, upbeat playful morning arcade theme, cheerful synth flute lead, 16-bit accordion sanfona, bouncy synth bass, nordestino triangle percussion, comedic daily slice of life energy, 136 BPM, G major, instrumental, no vocals
  ```
* **Dica de corte:** Pegue um trecho de `24s` a `32s` com batida contínua do começo ao fim.

---

### 1.2. `bgm_menu_manha.ogg` (Menu Principal)
* **Título sugerido:** `Abrindo a Loja (Menu 16-bit)`
* **Style / Tags:**
  ```text
  16-bit SNES chiptune, cozy Brazilian acoustic baião meets chiptune, gentle cheerful flute and soft accordion, light triangle shaker, warm sunny neighborhood morning vibe, 114 BPM, G major, instrumental, no vocals, loopable
  ```

---

### 1.3. `bgm_boss_critico_16bit.ogg` (Arena do Crítico Gastronômico — Fase 4)
* **Título sugerido:** `A Fúria do Crítico (Boss 16-bit)`
* **Style / Tags:**
  ```text
  16-bit SNES boss battle theme, dramatic Parisian French accordion musette colliding with fast Brazilian Piseiro percussion, baroque 16-bit harpsichord arpeggios, urgent galloping synth bass, intense comedic culinary showdown, 148 BPM, D harmonic minor, instrumental, no vocals
  ```

---

### 1.4. `bgm_vitoria_expediente.ogg` (Tela de Vitória — Pastelaria Salva)
* **Título sugerido:** `Moenda Ligada! (Vitória 16-bit)`
* **Style / Tags:**
  ```text
  16-bit SNES victory celebration theme, sunny Brazilian Forro and Piseiro groove, joyful synth flute and accordion harmony, agogo bells, celebratory arcade ending music, 122 BPM, C major, instrumental, no vocals
  ```

---

### 1.5. `jingle_fase_concluida.ogg` (Vinheta de Fim de Fase — ~2.5s)
* **Dica:** Para vinhetas curtas de 2,5 segundos, o sintetizador autoral `tools/generate_bgm_16bit.py` costuma ser muito mais preciso no *timing* que Suno/Udio. Se quiser extrair de um áudio externo, use `--no-loop` e `--duration 2.5`.

---

## 2. Como Converter e Fazer Loop Perfeito no Projeto

1. Baixe o arquivo `.wav` (preferencial) ou `.ogg` do Suno/Udio.
2. Rode o utilitário [`tools/prepare_external_bgm.py`](../tools/prepare_external_bgm.py) a partir da raiz do repositório:

```bash
# Exemplo: recortar do segundo 4.0 por 28.2 segundos com crossfade de loop de 1.5s
python tools/prepare_external_bgm.py raw_suno.wav bgm_corrida_piseiro_16bit.ogg --start 4.0 --duration 28.2 --crossfade 1.5

# Exemplo para vinheta one-shot sem loop
python tools/prepare_external_bgm.py raw_jingle.wav jingle_fase_concluida.ogg --start 0.0 --duration 2.5 --no-loop
```

O script automaticamente:
* Recorta exatamente o trecho desejado em `44.1 kHz` estéreo;
* Aplica *equal-power crossfade* nas pontas para eliminar qualquer estalo de transição no loop;
* Normaliza para `-1.5 dBFS` (compatível com a mixagem do `AudioManager.gd`);
* Salva direto em `corrida-caldo-de-cana/assets/audio/<nome>.ogg`.
