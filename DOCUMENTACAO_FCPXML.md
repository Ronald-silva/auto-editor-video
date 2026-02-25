# FCPXML - Guia Prático Completo

## Removendo Silêncios e Gerando XMLs para DaVinci Resolve

---

## 📋 Índice

1. [O que é FCPXML?](#o-que-é-fcpxml)
2. [Estrutura Básica](#estrutura-básica)
3. [Tabela de Conversão: Segundos → FCPXML](#tabela-de-conversão)
4. [Exemplo Prático: 3 Segmentos](#exemplo-prático-3-segmentos)
5. [Como Integrar com remove_silence.py](#como-integrar)
6. [Importando em DaVinci Resolve](#importando-em-davinci)
7. [Troubleshooting](#troubleshooting)

---

## O que é FCPXML?

**FCPXML** é um formato XML aberto criado pela Final Cut Pro que descreve projetos de edição de vídeo. É suportado por:

- Final Cut Pro
- DaVinci Resolve (import/export)
- Premiere Pro (com plugins)
- Blackmagic Fusion

Para este projeto, usamos FCPXML para:

- Descrever automaticamente os segmentos mantidos de um vídeo
- Aplicar transições xfade entre segmentos
- Importar em DaVinci Resolve para edição futura

---

## Estrutura Básica

```xml
<fcpxml version="1.9">
  <!-- RESOURCES: Define formatos, mídia, referências -->
  <resources>
    <format id="r1" framerate="30/1" width="1920" height="1080"/>
    <media id="clip1">
      <video format="r1" duration="..."/>
      <audio lane="stereo"/>
    </media>
  </resources>

  <!-- PROJECT: Projeto principal com sequências -->
  <project name="MeuProjeto" format="r1" duration="...">
    <sequence format="r1" duration="...">
      <!-- SPINE: Trilha de vídeo -->
      <spine>
        <clip ref="clip1" ... />
        <transition ... />
        <clip ref="clip1" ... />
      </spine>

      <!-- AUDIO: Trilha(s) de áudio -->
      <audio lane="stereo">
        <clip ref="clip1" ... />
        <transition ... />
        <clip ref="clip1" ... />
      </audio>
    </sequence>
  </project>
</fcpxml>
```

---

## Tabela de Conversão: Segundos → FCPXML

### 🔑 Conceitos Principais

| Conceito           | Valor             | Explicação                                  |
| ------------------ | ----------------- | ------------------------------------------- |
| **Timebase**       | `30/1`            | Assume 30fps (padrão em vídeo profissional) |
| **1 segundo**      | `30 frames`       | Em 30fps, 1s = 30 quadros                   |
| **Formato FCPXML** | `frames/30`       | Exemplo: `750/30` = 25 segundos             |
| **Offset**         | Início no projeto | Onde o clip começa na timeline              |
| **Start**          | Início no arquivo | Onde pegar o áudio/vídeo do original        |
| **Duration**       | Duração do clip   | Quanto tempo o clip dura                    |

### ✅ Exemplos de Conversão

```
SEGUNDOS → FRAMES → FCPXML
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1 segundo    = 1 × 30 = 30 frames       = "30/30"
25 segundos  = 25 × 30 = 750 frames     = "750/30"
45 segundos  = 45 × 30 = 1350 frames    = "1350/30"
80 ms (xfade)= 0.08 × 30 = 2.4 → 3 fr  = "3/30"
120 segundos = 120 × 30 = 3600 frames   = "3600/30"
150 segundos = 150 × 30 = 4500 frames   = "4500/30"
300 segundos = 300 × 30 = 9000 frames   = "9000/30"
```

### 📊 Cálculo Prático: Segmentos 0-25, 45-120, 150-300

```
ENTRADA (em segundos):
  Seg 1: [0s ──────── 25s]     (duração: 25s)
         (silêncio: 20s)
  Seg 2: [45s ─────────────── 120s]  (duração: 75s)
         (silêncio: 30s)
  Seg 3: [150s ──────────────────────── 300s]  (duração: 150s)

FCPXML (com transições xfade de 0.08s entre segmentos):
  Seg 1: offset=0/30,     duration=750/30,     start=0/30
  xfade: offset=750/30,   duration=3/30
  Seg 2: offset=753/30,   duration=2250/30,    start=1350/30
  xfade: offset=3003/30,  duration=3/30
  Seg 3: offset=3006/30,  duration=4500/30,    start=4500/30

CÁLCULO TOTAL:
  Seg 1 duration: 750 frames
  Seg 2 duration: 2250 frames
  Seg 3 duration: 4500 frames
  Xfades: 3 + 3 = 6 frames
  ──────────────────────────
  Total: 750 + 6 + 2250 + 6 + 4500 = 7512 frames = 250.4s
```

---

## Exemplo Prático: 3 Segmentos

### Passo 1: Preparar Dados

```python
# Intervalos de fala detectados em segundos
keep_intervals = [
    (0, 25),        # Segmento 1: 0-25s
    (45, 120),      # Segmento 2: 45-120s (75s de duração)
    (150, 300),     # Segmento 3: 150-300s (150s de duração)
]

fps = 30
xfade_duration = 0.08  # 80ms
```

### Passo 2: Converter para Frames

```python
def sec_to_frames(sec, fps=30):
    return int(sec * fps)

# Segmento 1
seg1_start_frames = sec_to_frames(0)      # = 0
seg1_duration_frames = sec_to_frames(25)  # = 750

# Segmento 2
seg2_start_frames = sec_to_frames(45)     # = 1350
seg2_duration_frames = sec_to_frames(75)  # = 2250

# Segmento 3
seg3_start_frames = sec_to_frames(150)    # = 4500
seg3_duration_frames = sec_to_frames(150) # = 4500

# Xfade
xfade_frames = sec_to_frames(0.08)  # = 2.4, arredonda para 3

# Output no timeline
seg1_offset_frames = 0                  # = 0/30
seg2_offset_frames = 750 + 3            # = 753/30
seg3_offset_frames = 750 + 3 + 2250 + 3  # = 3006/30
```

### Passo 3: Gerar XML

```xml
<clip ref="clip1" name="Seg_1"
      offset="0/30" duration="750/30"
      start="0/30" enabled="1"/>

<transition offset="750/30" duration="3/30">
  <effect name="Cross Dissolve"/>
</transition>

<clip ref="clip1" name="Seg_2"
      offset="753/30" duration="2250/30"
      start="1350/30" enabled="1"/>

<transition offset="3003/30" duration="3/30">
  <effect name="Cross Dissolve"/>
</transition>

<clip ref="clip1" name="Seg_3"
      offset="3006/30" duration="4500/30"
      start="4500/30" enabled="1"/>
```

---

## Como Integrar com remove_silence.py

### Opção 1: Usar fcpxml_generator.py (Recomendado)

```bash
# 1. Detectar silêncios e gerar intervalos
python remove_silence.py input.mov output.mov --method speech

# 2. Gerar FCPXML a partir dos intervalos
python fcpxml_generator.py \
    --segments 0 25 45 120 150 300 \
    --input "file:///C:/videos/original.mov" \
    --output "projeto_editado.fcpxml" \
    --fps 30 \
    --name "Vídeo_Cortado"

# 3. Importar em DaVinci Resolve
# - Abrir DaVinci Resolve
# - File → Import → FCPXML
# - Selecionar "projeto_editado.fcpxml"
```

### Opção 2: Integração Programática

```python
from fcpxml_generator import FCPXMLGenerator

# Depois que remove_silence.py detecta intervalos
keep_intervals = [(0, 25), (45, 120), (150, 300)]

gen = FCPXMLGenerator(
    fps=30,
    input_file="file:///C:/videos/original.mov",
    project_name="Cortado_Automático"
)

gen.save_fcpxml(keep_intervals, "output.fcpxml")
```

### Opção 3: Modificar remove_silence.py

Adicione ao `remover_silencio()`:

```python
from fcpxml_generator import FCPXMLGenerator

# Após extrair keep_intervals:
fcpxml_gen = FCPXMLGenerator(
    fps=30,
    input_file=f"file:///{input_file}",
    project_name="Cortado_Automático"
)
fcpxml_path = output_file.replace(".mp4", ".fcpxml")
fcpxml_gen.save_fcpxml(keep_intervals, fcpxml_path)
print(f"FCPXML gerado: {fcpxml_path}")
```

---

## Importando em DaVinci Resolve

### Passo 1: Preparar os Arquivos

```
📁 Projeto DaVinci
├── original.mov (ou .mp4, .mkv)
└── projeto.fcpxml
```

**Importante:** O arquivo FCPXML deve referenciar o arquivo de mídia com o caminho correto!

```xml
<!-- Usar caminho absoluto com "file:///" -->
<asset-clip ref="file:///C:/videos/original.mov" ... />

<!-- NÃO usar: -->
<!-- <asset-clip ref="original.mov" ... /> -->
```

### Passo 2: Importar em DaVinci

1. Abrir DaVinci Resolve
2. **File → Import → FCPXML Project**
3. Selecionar `projeto.fcpxml`
4. Escolher localização de destino
5. Confirmar

### Passo 3: Verificar na Timeline

- A timeline deve mostrar 3 clips com transições xfade entre eles
- Áudio deve estar sincronizado com vídeo
- Duração total deve ser ~250 segundos

### Passo 4: Editar (Opcional)

- Ajustar transições (se necessário)
- Adicionar títulos, efeitos, cor
- Exportar vídeo final

---

## Troubleshooting

### ❌ "Arquivo de mídia não encontrado"

**Problema:** FCPXML não consegue localizar `original.mov`

**Solução:**

```xml
<!-- Verificar caminho em: -->
<asset-clip ref="file:///C:/videos/original.mov" ... />

<!-- Usar caminho absoluto: -->
<!-- ✅ file:///C:/Users/Nome/Videos/original.mov -->
<!-- ✅ file:///mnt/videos/original.mov (Linux) -->
<!-- ❌ original.mov -->
<!-- ❌ ./original.mov -->
```

### ❌ "Clips não aparecem na timeline"

**Problema:** Clips valem 0 ou têm offset/duration errados

**Solução:**

```python
# Verificar cálculos
print(f"Seg 1: offset={offset}/30, duration={duration}/30, start={start}/30")

# Se duration=0, verificar:
# - start < end? (na sequência original)
# - duration >= 0.5s? (FCPXML pode rejeitar clips muito curtos)
```

### ❌ "Audio/Video dessincronizados"

**Problema:** Audio começa em tempo diferente do vídeo

**Solução:**

```xml
<!-- Certificar que offset e start são iguais para áudio e vídeo: -->
<clip ref="clip1" name="Seg_1"
      offset="0/30" duration="750/30"
      start="0/30"/>       <!-- MESMO AQUI -->
```

### ❌ "Transição não aparece"

**Problema:** xfade não renderiza em DaVinci

**Solução:**

```xml
<!-- Usar duração mínima de 3-5 frames -->
<transition offset="750/30" duration="3/30">  <!-- OK -->
<!-- NÃO usar 1 frame -->
<!-- <transition ... duration="1/30"> -->
```

---

## Resumo: Conversão Tempos

| Tempo em Segundos  | Frames (30fps) | FCPXML    |
| ------------------ | -------------- | --------- |
| 0                  | 0              | `0/30`    |
| 0.08 (xfade)       | 2.4 → 3        | `3/30`    |
| 25                 | 750            | `750/30`  |
| 45                 | 1350           | `1350/30` |
| 75 (duração Seg 2) | 2250           | `2250/30` |
| 120                | 3600           | `3600/30` |
| 150                | 4500           | `4500/30` |
| 300                | 9000           | `9000/30` |

---

## Arquivos Inclusos

- `exemplo_fcpxml_segmentos.xml` - Exemplo completo pré-feito
- `fcpxml_generator.py` - Script para gerar FCPXML automaticamente
- `documentacao_fcpxml.md` - Este arquivo

---

## Links Úteis

- [FCPXML Specification](https://developer.apple.com/documentation/final-cut-pro-xml)
- [DaVinci Resolve Import](https://www.blackmagicdesign.com/support)
- [FFmpeg Timecode](https://trac.ffmpeg.org/wiki/Seeking)
