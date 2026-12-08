# Plano Oficial de Sound Design & Áudio Dinâmico — *Corrida do Caldo de Cana*

* **Projeto:** *Corrida do Caldo de Cana* (Trilha 2 — Residência em Games)
* **Responsável de Sound Design & Trilha Sonora:** Nichollas
* **Integração com Equipe:** Ryan (Game Design & Programação), Raphael (Arte & Visual), Italo (Level Design)
* **Engine Alvo:** Godot 4.7 (`GL Compatibility` — GDScript)
* **Status do Documento:** Escopo Criativo e Técnico Fechado (v1.0)

---

## 1. Visão Geral e Pilares de Identidade Sonora

O áudio de *Corrida do Caldo de Cana* não funciona apenas como acompanhamento: ele é o motor cômico, cultural e tático da experiência. Todo o design sonoro apoia quatro pilares inegociáveis:

1. **Brasilidade Cotidiana Caótica & Nostálgica:** A sonoridade traduz a pressa bem-humorada de uma manhã brasileira rumo ao meio-dia — misturando feira livre, pastel frito na hora, sineta de balcão, moenda de cana, piseiro/brega em 16-bits e o som clássico e inconfundível do orelhão brasileiro.
2. **Comédia Física Não-Violenta (*"Ninguém Morre"*):** Nenhum som remete a violência ou dor real. Os impactos e reações celebram a fome sendo saciada com crocância, alívio cartunesco e referências gamers bem-humoradas (*Estus Flask* brasileiro no caldo de cana, alerta `!` estilo *Metal Gear / Sentido Aranha* nos executivos e um Crítico Gastronômico inspirado em *Chef Jacquin* e *Anton Ego*).
3. **Zero Fadiga Auditiva (*Game Feel & Juice*):** Ações repetidas centenas de vezes por partida (como arremessar pastéis a cada `0.35s`) utilizam efeitos curtos, orgânicos e com variação procedural de afinação (`pitch_scale`), enquanto falas cômicas ficam reservadas para momentos táticos com trava anti-spam (*cooldown*).
4. **Áudio Dinâmico Reativo ao Gameplay:** A música e os canais de mixagem (*Audio Buses*) respondem em tempo real aos estados do Seu Zé — acelerando durante os `25s` de **Turbo**, abafando e desacelerando com batimento cardíaco no **Estado Crítico (`1 HP`)**, suavizando no **Pause** e escalando na **Arena do Boss**.

---

## 2. Direção Musical e Sistema de Trilha Dinâmica (BGM)

### 2.1. Conceito Principal: *"Manhã Caótica de Filler"* em Brega-Piseiro Chiptune 16-bits
* **Referência Estética e Emocional:** [*Naruto OST — Afternoon of Konoha (Naruto's Daily Life)*](https://www.youtube.com/watch?v=qAGvQDoL5s4). Essa faixa ficou famosa na cultura de memes por representar o clima cômico e despreocupado de *"lá vamos nós para mais um dia normal que dá tudo errado"*.
* **Tradução Autoral Brasileira:** Criaremos uma **composição 100% original** inspirada nessa mesma energia matinal saltitante e bem-humorada, porém arranjada como um **Brega / Piseiro Chiptune Retrô 16-bits** (timbres estilo Super Nintendo / Mega Drive):
  * **Melodia principal:** Sanfona / sopro 16-bit saltitante e chiclete;
  * **Cozinha rítmica:** Bumbo e caixa sincopados de piseiro + triângulo brilhante marcando o contratempo;
  * **Baixo:** Synth bass 16-bit pulsante puxando a correria do Seu Zé pela calçada.
* **Vantagem Estratégica na Rubrica:** Por ser uma composição original inspirada na levada (e não uma cópia da obra protegida), garante **100% de autoria própria da equipe** na Ficha de Entrega e evita qualquer bloqueio de direitos autorais em builds WebGL/Itch.io ou vídeos de apresentação.

### 2.2. Mapa de Faixas Musicais do Jogo

| ID / Arquivo Sugerido | Onde Toca | Direção Musical & Papel Narrativo | Tipo / Loop |
| :--- | :--- | :--- | :--- |
| `bgm_menu_manha.ogg` | `main_menu.tscn` | Versão mais leve e acolhedora do tema (sanfoninha 16-bit + percussão suave de manhã na rua), preparando o clima antes da correria. | Não-diegético (Loop) |
| `bgm_corrida_piseiro_16bit.ogg` | `fase_01_rua`, `fase_02_avenida`, `fase_03_feira` (e corredor inicial da `fase_04`) | **Tema Principal:** Brega-Piseiro Chiptune 16-bit alegre, urgente e cômico (`~132–140 BPM`), mantendo o fluxo contínuo entre tentativas/checkpoints. | Não-diegético (Loop) |
| `bgm_boss_critico_16bit.ogg` | `fase_04_pastelaria.tscn` (ao travar a Arena do Boss) | **Tema do Crítico Gastronômico:** Fusão cômica de *Forró/Piseiro acelerado com Acordeão Francês dramático em 16-bits* (parodiando a tensão gourmet de *Ratatouille / Jacquin*). | Não-diegético (Loop) |
| `jingle_fase_concluida.ogg` | `level_exit.gd` (fim das Fases 1, 2 e 3) | Vinheta curta (`~2.0s–2.5s`) de sanfona e triângulo celebrando a conclusão do trecho antes de carregar a próxima fase. | Não-diegético (One-shot) |
| `bgm_vitoria_expediente.ogg` | `victory_screen.tscn` | Versão comemorativa e relaxada do tema principal (*"pastelaria salva a tempo!"*), mixada junto com o áudio diegético da moenda ligada. | Híbrido: BGM + Ambiência Diegética |

### 2.3. Estados Dinâmicos da Música em Tempo Real

O sistema global de áudio (`AudioManager.gd`) modulará o canal `Music` automaticamente conforme os sinais e variáveis do `GameManager.gd`:

| Estado do Jogo | Gatilho Técnico (`GameManager`) | Comportamento da Música e Mixagem |
| :--- | :--- | :--- |
| **Normal (`2` a `5 HP`)** | `hp > 1` e `turbo_timer == 0.0` | `pitch_scale = 1.0` \| Filtro Passa-Baixa desligado (`20500 Hz`) \| Volume nominal. |
| **TURBO do Caldo (`25s`)** | `turbo_timer > 0.0` (`140%` vel.) | **Aceleração Energética:** `pitch_scale` sobe suavemente para **`1.18x`** (via `Tween` de `0.25s`), criando o efeito clássico de urgência divertida (*estilo estrela do Super Mario*) durante os 25 segundos. Retorna a `1.0x` ao fim do timer. |
| **Estado Crítico (`1 HP`)** | `health_changed` com `new_hp == 1` (junto à `vinheta_baixa_vida.gd`) | **Desaceleração + Sensação de Pressão Baixa + Batimento Cardíaco:**<br>1. `pitch_scale` reduz de forma controlada para **`0.88x`** (lento e tenso, sem distorcer a música em grave excessivo);<br>2. Liga `AudioEffectLowPassFilter` no bus `Music` (`cutoff_hz ≈ 900 Hz`), abafando os agudos como se o Seu Zé estivesse zonzo;<br>3. Inicia em paralelo o loop `sfx_heartbeat_low_hp.ogg` (**coração batendo** em `~1 Hz`, sincronizado com o pulso vermelho `sin(tempo * 6.0)` da vinheta).<br>*Ao curar (`hp >= 2`) ou respawnar, restaura a música imediatamente.* |
| **Jogo Pausado** | `get_tree().paused == true` (`hud.gd`) | **Audio Ducking de Pause:** Reduz volume da música em `-7 dB` e aplica filtro suave (`1200 Hz`), destacando os sons da interface de Pause. |

---

## 3. Catálogo Completo de Efeitos Sonoros (SFX), Ambiências e Vozes

### 3.1. Jogador — Seu Zé (`player.gd` e `granada_guarana.gd`)

| Arquivo | Ação / Gatilho no Código | Direção Criativa & Referência | Especificação Técnica |
| :--- | :--- | :--- | :--- |
| `sfx_throw_pastel.ogg` | `player.gd` $\rightarrow$ `_shoot()` (tiro normal, cadência `0.35s`) | **"Swish" limpo de bola passando na rede de basquete**, macio, rápido e crocante. **Sem fala**, evitando repetição cansativa. | `~0.12s` \| `pitch_scale = randf_range(0.93, 1.07)` a cada disparo. |
| `sfx_throw_pastel_forte.ogg` | `player.gd` $\rightarrow$ `_shoot()` com `Bandeja Extra` / *Pastel de Carne e Açúcar* ativo | Mesmo *swish* aerodinâmico, porém mais encorpado e com um harmônico dourado/quente que comunica poder triplo no ouvido. | `~0.16s` \| `pitch_scale = randf_range(0.95, 1.05)`. |
| `sfx_throw_guarana.ogg` | `player.gd` $\rightarrow$ `_throw_grenade()` (botão direito) | **Chacoalhada rápida de latinha com gás + arremesso em arco** (*"tchk-tchk-fiuuu!"*), preparando a piada da explosão gasosa. | `~0.28s` \| Separado do som do pastel! |
| `sfx_guarana_explode.ogg` | `granada_guarana.gd` $\rightarrow$ `_explode()` (atualmente mudo no código!) | **Explosão Mentos + Refrigerante Intensificada:**<br>1. *Ataque:* Estouro de lacre pressurizado + *punch* grave de granada;<br>2. *Corpo:* Jato violento de espuma e gás (*"PSSSSSHHH-BOOM!"*);<br>3. *Cauda:* Efervescência borbulhante acompanhando os `0.6s` da nuvem verde. | `~0.70s` \| Alta prioridade na mixagem de SFX. |
| `sfx_jump.ogg` | `player.gd` $\rightarrow$ `_handle_jump_and_drop()` | Impulso ágil e elástico estilo plataforma 16-bit moderno, leve e responsivo. | `~0.14s` \| `pitch_scale = randf_range(0.96, 1.04)`. |
| `sfx_player_damage.ogg` | `player.gd` $\rightarrow$ `take_damage()` | Impacto cartunesco + tilintar rápido da bandeja de alumínio + suspiro curto de susto (*"Ui!"* / impacto cômico), sem tom violento. | `~0.25s` \| Toca junto aos *i-frames*. |
| `sfx_heartbeat_low_hp.ogg` | `AudioManager.gd` quando `GameManager.hp == 1` | Batimento cardíaco orgânico e tenso (*"tum-tum... tum-tum..."*), pulsando em harmonia com a vinheta vermelha da tela e a música desacelerada. | Loop contínuo (`~1.0s` por ciclo) enquanto `hp == 1`. |

---

### 3.2. Itens, Cura *"Estus Flask BR"* e Interações de Cenário

| Arquivo | Ação / Gatilho no Código | Direção Criativa & Referência | Especificação Técnica |
| :--- | :--- | :--- | :--- |
| `sfx_caldo_heal.ogg` | `item_caldo_cana.gd` quando `hp < max_hp` (cura `+1 HP`) | **O "Estus Flask Brasileiro":** Mistura um **gole real e refrescante de caldo de cana (*"glup-aaaah"*)** com o **brilho mágico/cristalino de cura inspirado no [*Estus Flask* de Dark Souls](https://www.youtube.com/watch?v=gUlkNbsFIG0)**. Contraste cômico genial e satisfação instantânea! | `~0.85s` \| Substitui o `sfx_guarana.wav` genérico atual. |
| `sfx_caldo_turbo.ogg` | `item_caldo_cana.gd` quando `hp == max_hp` (`activate_turbo()`) | Gole rápido turbinado seguido de um *synth power-up ascendente* vibrante, anunciando a entrada da música acelerada por `25s`. | `~0.65s` \| Dispara junto à aceleração da BGM. |
| `sfx_pickup_guarana.ogg` | `item_guarana.gd` (`add_grenade()`) | Som gelado e metálico de pegar lata de refrigerante + leve chiado de gás (*"clink-tss!"*). | `~0.25s` \| Diferencia claramente munição de granada vs. cura. |
| `sfx_powerup_bandeja.ogg` | `item_bandeja_extra.gd` (e futuro *Medidor de 5 / Pastel Forte*) | Toque metálico brilhante de bandeja + chiado apetitoso de pastel dourando + acorde 16-bit vitorioso. | `~0.45s` \| Serve tanto para a Bandeja Extra quanto para completar o medidor de 5 famintos. |
| `sfx_checkpoint_orelhao.ogg` | `checkpoint_orelhao.gd` $\rightarrow$ `_on_body_entered()` | **O Som Clássico Oficial do Orelhão Brasileiro** ([referência obrigatória YouTube](https://www.youtube.com/watch?v=bAv-4Bv3vVM)). Patrimônio nostálgico nacional ao acender a luz verde do orelhão! | `~0.7s–1.0s` \| Recortado, limpo e normalizado a partir da referência. |
| `sfx_poca_melada_step.ogg` | `obstaculo_poca.gd` + movimento do player lento (`130 px/s`) | **Passos Pegajosos em Caldo com Açúcar:** Baseado na [referência de caminhar em água/lama](https://www.youtube.com/watch?v=K0dRba3wBG0), porém tratado com mais brilho nos médios-agudos para soar **viscoso e grudento** (solado desgrudando de calda doce). | `~0.22s` por passo (tocado a cada `~0.32s` enquanto o Zé anda dentro da poça). |

---

### 3.3. Inimigos Comuns e o Executivo do Rodízio (`enemy_base.gd`, `faminto_basico.gd`, `faminto_rapido.gd`)

| Arquivo | Ação / Gatilho no Código | Direção Criativa & Referência | Especificação Técnica |
| :--- | :--- | :--- | :--- |
| `sfx_pastel_hit.ogg` | `take_damage()` quando o inimigo **ainda continua com fome** (`hp > 0`) | Impacto curto e crocante de massa folhada acertando o alvo (*"pof-crunch"* leve). | `~0.10s` \| `pitch_scale = randf_range(0.92, 1.08)`. |
| `sfx_faminto_saciado.ogg` | `enemy_base.gd` $\rightarrow$ `_play_satisfied_fade()` (quando `hp <= 0` e sobe o coração!) | **Combo "Fome Saciada" (3 camadas rápidas):**<br>1. Mordida crocante no pastel (*"CRUNCH!"*);<br>2. Suspiro curto e cômico de felicidade (*"Hmmm~!"* / *"Aaaah!"*);<br>3. *"Pling!"* brilhante acompanhando o coração de `satisfied_heart.gd`. | `~0.45s` \| **Pitch por arquétipo:**<br>• Criança: `1.22x`<br>• Básico/Executivo: `1.00x`<br>• Tiozão: `0.82x` |
| `sfx_executivo_alert.ogg` | `faminto_rapido.gd` $\rightarrow$ `_start_telegraph()` (quando aparece o `!` amarelo!) | **Alerta "Sentido Aranha / estilo Metal Gear `!`":** Sting agudo, percussivo e instantâneo em estética 16-bit que avisa o cérebro do jogador em milissegundos sobre o *dash* iminente. | `~0.25s` (duração exata do `dash_telegraph_time`). |
| `vo_executivo_rodizio_01.ogg`<br>`vo_executivo_rodizio_02.ogg` | `faminto_rapido.gd` $\rightarrow$ `_start_dash()` (arrancada do Executivo) | **Piada do Rodízio Brasileiro:**<br>• Var 1: *"É rodízio, quero comer mais!"* (ou versão enxuta *"É rodízio, quero mais!"*)<br>• Var 2: *"É rodízio, quero beber mais!"* | `~0.9s–1.15s` \| **Cooldown global de `2.2s`** (impede que 3 executivos gritem embolados ao mesmo tempo). |
| `sfx_tiozao_throw.ogg` | `faminto_basico.gd` $\rightarrow$ `_jogar_garrafa()` (usado pelo `FamintoTiozao`) | *Whoosh* grave de arremesso pesado alertando que o Tiozão lançou um projétil à distância. | `~0.18s`. |

> **Nota de Playtest A/B (Executivo):** O `AudioManager` terá uma chave simples `@export_enum("ALERT_AND_VOICE", "ONLY_ALERT", "ONLY_VOICE")` para testarmos na prática, dentro da Fase 2 e Fase 3, as três combinações que alinhamos: **(A)** Alerta estilo *Metal Gear `!`* no aviso + fala *"É rodízio!"* na corrida; **(B)** Somente o alerta clássico; ou **(C)** Somente a fala.

---

### 3.4. Boss Final — O Crítico Gastronômico (*"Chef Jacquin + Anton Ego"*)

No arquivo `boss_critico.gd` e em `boss_projectile.gd`, o chefe final ganhará carisma total combinando o temperamento teatral franco-brasileiro à la **Érick Jacquin** com a redenção emocionante à la **Anton Ego (*Ratatouille*)**:

| Arquivo | Momento na Luta (`boss_critico.gd`) | Fala / Efeito Sonoro | Duração Alvo |
| :--- | :--- | :--- | :--- |
| `vo_boss_intro.ogg` | `activate_boss()` (entrada na arena da Fase 4) | *"Atrasado?! Vergonha da profissão!"* (alternativa: *"Vamos ver se tem crocância!"*) | `~1.4s` |
| `sfx_boss_charge.ogg` + `vo_boss_charge.ogg` | Telegraph `! INVESTIDA !` (`AttackType.CHARGE`) | Pisada pesada bufando + grito curto: *"Inaceitável!"* / *"Falta tompero!"* | `~0.5s–0.8s` |
| `vo_boss_plates.ogg` + `sfx_plate_throw.ogg` | Telegraph `! PRATOS !` (`AttackType.THROW_PLATES`) | *"Prato vazio?!"* / *"Cadê meu pedido?!"* + zunido de porcelana sendo lançada | `~0.8s` + `0.15s`/prato |
| `sfx_plate_break.ogg` | `boss_projectile.gd` ao colidir (`mode == "plate"`) | **Estilhaço real/cartunesco de prato de porcelana quebrando (*"CRASH!"*)** no chão ou no jogador. | `~0.35s` |
| `sfx_boss_shockwave.ogg` | Telegraph `! ONDA !` (`AttackType.SHOCKWAVE`) | Pancada sísmica no chão + ronco cavernoso de estômago faminto se espalhando pela arena. | `~0.55s` |
| `vo_boss_defeated.ogg` | `_defeat_boss()` (após comer o 15º pastel!) | **Momento Anton Ego:** Suspiro profundo e emocionado de rendição: *"Hmm... crocante... magnífico!"* | `~1.6s` |

---

### 3.5. Interface (UI), Menu, Pause e Tela de Vitória (`Moenda Diegética`)

| Arquivo | Cena / Gatilho | Direção Criativa (Universo Pastelaria) |
| :--- | :--- | :--- |
| `sfx_ui_hover.ogg` | Foco / mouse sobre botões (`main_menu`, `PauseOverlay`, `victory_screen`) | *"Tic"* curtinho, quente e crocante de madeira/cozinha (`~0.05s`). |
| `sfx_ui_start_bell.ogg` | Clique em **Jogar** / **Jogar Novamente** | **Sineta clássica de balcão de lanchonete (*"PLIM-PLIM!"*) + chiadinho rápido de pastel mergulhando no óleo quente (*"Tssss!"*)** (`~0.6s`). |
| `sfx_ui_pause.ogg` | Abrir / fechar Pause (`Esc` ou `P`) | Toque curto de sineta/comanda de papel (`~0.18s`) acompanhado do abafamento suave da música. |
| `amb_moenda_vitoria.ogg` | `victory_screen.tscn` (acompanha a roda `_moenda_wheel` girando!) | **Áudio Diegético da Pastelaria Aberta:** Som rítmico da moenda elétrica moendo cana, caldo caindo no copo com gelo e burburinho feliz de clientes satisfeitos ao fundo (loop suave sob a música de vitória). |

---

## 4. Laboratório de Vozes: Protocolo Duplo de Teste (Voz Autoral vs. IA)

Para garantir o máximo de qualidade cômica nas falas do **Executivo** e do **Crítico Gastronômico**, executaremos dois testes curtos em paralelo antes de bater o martelo na versão final:

1. **Via A — Gravação Autoral (Voz do Nichollas tratada):**
   * Gravação rápida pelo microfone/celular em ambiente silencioso (2 a 3 takes por frase com bastante atuação caricata).
   * **Cadeia de tratamento (Audacity / Reaper / Python DSP):** Remoção leve de ruído $\rightarrow$ Filtro High-Pass em `100 Hz` $\rightarrow$ Compressão rápida para dar presença na mixagem acima da música 16-bits $\rightarrow$ Leve ajuste de *pitch/formant* para diferenciar o Executivo esbaforido do Crítico pomposo.
   * *Bônus:* Conta como **100% produção autoral original** para destacar na apresentação à banca!
2. **Via B — Geração Assistida por IA / Síntese Vocal Estilizada:**
   * Geração das mesmas linhas com timbres caricatos (executivo apressado brasileiro / chef franco-brasileiro dramático) para comparar clareza, *timing* e humor lado a lado com a Via A.
   * Podemos inclusive escolher a melhor versão de cada personagem após ouvir dentro da fase!

---

## 5. Arquitetura Técnica na Godot 4 (`AudioBusLayout` + `AudioManager.gd`)

Para não espalhar lógica complexa nos scripts do Ryan e manter o projeto limpo e modular, implementaremos:

### 5.1. Estrutura de Canais (`default_bus_layout.tres`)

```mermaid
flowchart TD
    BGM["Bus: Music<br/>(AudioEffectLowPassFilter para 1 HP e Pause)"] --> MASTER["Bus: Master<br/>(AudioEffectLimiter -0.5 dB)"]
    SFX["Bus: SFX<br/>(Pastéis, Explosão Guaraná, Pulo, Itens, Orelhão, Pratos)"] --> MASTER
    VOX["Bus: Voice<br/>(Executivo 'É rodízio!' & Boss Crítico + Cooldown)"] --> MASTER
    UI["Bus: UI<br/>(Sineta de Balcão, Hover, Pause - ignora pause tree)"] --> MASTER
```

### 5.2. Autoload `scripts/autoload/AudioManager.gd`
* Configurado com `process_mode = Node.PROCESS_MODE_ALWAYS` (continua funcionando durante o menu de Pause).
* **Conexão não-invasiva via Signals do `GameManager`:**
  * `GameManager.level_started` $\rightarrow$ toca `bgm_corrida_piseiro_16bit.ogg` sem reiniciar à toa em respawns da mesma fase.
  * `GameManager.health_changed` $\rightarrow$ liga/desliga automaticamente o estado de **1 HP** (`pitch_scale = 0.88`, `LowPassFilter` em `900 Hz` e `sfx_heartbeat_low_hp.ogg`).
  * `GameManager.boss_hp_changed` (primeira ativação) $\rightarrow$ faz *crossfade* imediato para `bgm_boss_critico_16bit.ogg`.
  * `GameManager.boss_defeated` $\rightarrow$ para a música tensa do Boss e destaca `vo_boss_defeated.ogg`.
  * Monitoramento em `_process` de `GameManager.turbo_timer > 0.0` (para acelerar a trilha a `1.18x`) e `get_tree().paused` (para o *ducking* de Pause).
* **Pool Polifônico de SFX (`AudioStreamPlayer`):** Permite que a explosão da Guaraná-granada, múltiplos famintos ficando saciados e pratos quebrando toquem simultaneamente **sem um som cortar o outro** (problema atual do nó único `SfxPlayer` quando vários eventos ocorrem juntos).

### 5.3. Padrão de Arquivos e Otimização
* **Formato Padrão:** `.ogg` (Ogg Vorbis) para todas as trilhas, ambiências e vozes (arquivos leves para build Windows/WebGL e suporte nativo a loop limpo na Godot, alinhado às boas práticas da disciplina de *Áudio para Jogos*), mantendo `.wav` ou `.ogg` sem *padding* inicial (`0 ms` de silêncio no começo) para SFX de resposta instantânea.
* **Equilíbrio de Mixagem (Gain Staging):**
  * Explosão do Guaraná, Dano do Player, Alerta `!` e Vozes do Boss: `-1 dB` a `-3 dB` (frente da mix);
  * Itens, Orelhão, Faminto Saciado: `-3 dB` a `-5 dB`;
  * Arremesso de Pastel e Pulo: `-6 dB` a `-8 dB` (confortáveis na repetição);
  * Trilha Sonora (BGM): `-10 dB` a `-12 dB` (preenche o jogo com energia sem brigar com os feedbacks de gameplay).

---

## 6. Estratégia para Nota Máxima na Rubrica & Apresentação Técnica (6–10 min)

Este plano foi desenhado não só para fechar **`1,0 / 1,0` no critério 4 (Áudio)**, mas também para impulsionar **`Programação/Mecânicas (1,5)`**, **`Design de Níveis (1,5)`** e **`Apresentação (3,5)`**.

**Pontos técnicos de destaque para a fala do Nichollas na apresentação síncrona:**
1. **Identidade Cultural & Autoria:** Transformação do conceito de "manhã cotidiana caótica" em **Brega-Piseiro Chiptune 16-bits** + ícones sonoros brasileiros (Orelhão, Caldo de Cana *"Estus Flask BR"*, Rodízio e Moenda).
2. **Prevenção de Fadiga Auditiva:** Explicação do porquê descartamos falas repetitivas no ataque básico (`0.35s`) em favor de *swish* orgânico com *randomização procedural de pitch*, aplicando *cooldown* global nas vozes cômicas dos inimigos.
3. **Áudio Dinâmico & Processamento DSP na Engine:** Demonstração ao vivo da música acelerando no **Turbo (25s)** e ficando lenta + abafada via **`AudioEffectLowPassFilter`** + batimento cardíaco sincronizado com a vinheta visual em **1 HP**.
4. **Áudio Diegético vs. Não-Diegético:** Citação direta da teoria da disciplina mostrando a **Moenda de Cana diegética** na tela final combinada à trilha não-diegética.

---

## 7. Roteiro Prático de Execução (Próximos Passos)

- [ ] **Etapa 1 — Fundação de Áudio na Godot:** Criar `default_bus_layout.tres` (`Music`, `SFX`, `Voice`, `UI` + `LowPassFilter`) e o Autoload `AudioManager.gd`, conectando os ganchos que hoje estão mudos (`granada_guarana.gd`, `_play_satisfied_fade`, `obstaculo_poca.gd`, `boss_projectile.gd`, UI e `victory_screen.gd`).
- [ ] **Etapa 2 — Extração e Design dos SFX Base & Referências:** Produzir e lapidar os efeitos sonoros (Orelhão clássico, Poça viscosa de açúcar, Explosão Mentos+Guaraná, Caldo *"Estus Flask BR"*, Swish do pastel, Faminto Saciado, Alerta `!` 16-bit, Pratos quebrando, Sineta+Fritura de Menu e Moenda de Cana).
- [ ] **Etapa 3 — Produção da Trilha Sonora 16-bit:** Produzir o loop principal Brega-Piseiro 16-bit (vibe *Afternoon of Konoha*), a variação dramática franco-nordestina do Boss e a vinheta de fim de fase/vitória.
- [ ] **Etapa 4 — Laboratório de Vozes (Teste A/B):** Gravar os takes do Nichollas + gerar os takes comparativos por síntese/IA para o Executivo (*"É rodízio!"*) e para o Crítico Gastronômico (*"Jacquin/Anton Ego"*), testar o modo A/B com o alerta `!` na Godot e fechar a mixagem final!
