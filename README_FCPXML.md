# 🎬 FCPXML - Remoção de Silêncios com Geração de XML

## 📦 O que foi criado?

5 arquivos novos para trabalhar com FCPXML e remover silêncios:

| Arquivo                              | Descrição                                          | Uso                             |
| ------------------------------------ | -------------------------------------------------- | ------------------------------- |
| **`exemplo_fcpxml_segmentos.xml`**   | FCPXML pronto para importar (3 segmentos padrão)   | Teste direto em DaVinci         |
| **`exemplo_fcpxml_alternativo.xml`** | Variações: 4K/24fps, HD/60fps, Vertical/mobile     | Referência para outros formatos |
| **`fcpxml_generator.py`**            | Gera FCPXML automaticamente a partir de segmentos  | Uso programático                |
| **`integrador_fcpxml.py`**           | Pipeline completo: detecta + edita + gera FCPXML   | Uso end-to-end                  |
| **`test_fcpxml_conversao.py`**       | Script de teste interativo e tabelas de referência | Educacional + teste             |
| **`DOCUMENTACAO_FCPXML.md`**         | Guia completo com explicações detalhadas           | Consulta                        |

---

## 🚀 Início Rápido

### Opção 1: Apenas Gerar FCPXML (Segmentos Conhecidos)

Se você já sabe quais são os segmentos a manter:

```bash
python fcpxml_generator.py \
    --segments 0 25 45 120 150 300 \
    --input "file:///C:/videos/original.mov" \
    --output "meu_projeto.fcpxml" \
    --fps 30
```

**Resultado:** `meu_projeto.fcpxml` pronto para importar em DaVinci Resolve

---

### Opção 2: Pipeline Completo (Detectar + Editar + Gerar FCPXML)

Para analisar um vídeo, remover silêncios e gerar FCPXML automaticamente:

```bash
python integrador_fcpxml.py seu_video.mov --output ./resultado/
```

**Resultado:**

- `resultado/video_cortado.mp4` - Vídeo editado com transições
- `resultado/projeto.fcpxml` - XML pronto para DaVinci
- `resultado/relatorio.json` - Dados detalhados

---

### Opção 3: Testar Conversões e Entender o Formato

Para ver exemplos interativos de conversão de tempos:

```bash
python test_fcpxml_conversao.py
```

Mostra:

- Tabelas de conversão Segundos → FCPXML
- Exemplos com os 3 segmentos
- Estrutura XML detalhada
- Comandos de uso

---

## 📊 Tabela de Conversão Rápida

**A conversão mais importante para 30fps (padrão):**

```
1 segundo = 30 frames = "X/30" em FCPXML

Exemplos:
─────────────────────────────────
0.08s (xfade)   →  3 frames    → "3/30"
25s (seg 1)     →  750 frames  → "750/30"
45s (seg 2 ini) →  1350 frames → "1350/30"
75s (seg 2 dur) →  2250 frames → "2250/30"
120s (seg 2 fim)→  3600 frames → "3600/30"
150s (seg 3 ini)→  4500 frames → "4500/30"
300s (seg 3 fim)→  9000 frames → "9000/30"
```

---

## 📝 Estrutura de um Segmento FCPXML

```xml
<!-- Segmento de vídeo + áudio sincronizados -->

<clip ref="clip1"
      name="Seg_1_Speech"
      offset="0/30"           ← Onde na timeline
      duration="750/30"       ← Quanto dura
      start="0/30">           ← Onde começa no arquivo original
    <timeMap>
        <timept value="0/1" frameDuration="1/30"/>
    </timeMap>
</clip>

<!-- Transição suave entre segmentos -->

<transition offset="750/30"
            duration="3/30"     ← 0.08 segundos
            enabled="1">
    <effect name="Cross Dissolve">
        <param name="blend" value="Linear"/>
    </effect>
</transition>
```

---

## 🎯 Caso de Uso: Remoção de Silêncios em Entrevista

**Vídeo original:** Entrevista de 10 minutos com muitas pausas

```
Fala 1: 0-25s (jornalista pergunta)
[Silêncio: 20s]
Fala 2: 45-120s (entrevistado responde)
[Silêncio: 30s]
Fala 3: 150-300s (continuação)
```

**Usando integrador:**

```bash
python integrador_fcpxml.py entrevista_10min.mov --output ./entrevista_editada/
```

**Resultado:**

- Vídeo editado em **~250s** (de 600s)
- Transições suaves entre fala
- FCPXML para edição em DaVinci
- Pronto para adicionar títulos, chroma key, etc.

---

## 💡 Exemplos de Uso em Código

### Gerar FCPXML Programaticamente

```python
from fcpxml_generator import FCPXMLGenerator

# Seus segmentos em segundos
keep_intervals = [(0, 25), (45, 120), (150, 300)]

gen = FCPXMLGenerator(
    fps=30,
    input_file="file:///C:/videos/original.mov",
    project_name="MeuProjeto"
)

gen.save_fcpxml(keep_intervals, "output.fcpxml")
```

### Integrar com remove_silence.py

```python
from remove_silence import detect_speech_intervals
from fcpxml_generator import FCPXMLGenerator

# Detectar intervalos
keep_intervals = detect_speech_intervals(
    "video.mov",
    model_name="base",
    language="pt"
)

# Gerar FCPXML
gen = FCPXMLGenerator()
gen.save_fcpxml(keep_intervals, "projeto.fcpxml")
```

---

## 🎬 Importar em DaVinci Resolve

1. **Preparar:**

   ```
   📁 Projeto/
   ├── original.mov (ou .mp4, .mkv)
   └── projeto.fcpxml
   ```

2. **Abrir DaVinci:**
   - File → Import → FCPXML Project
   - Selecionar `projeto.fcpxml`
   - ✅ Timeline aparece com 3 clips + transições

3. **Editar (opcional):**
   - Ajustar duração de transições
   - Adicionar títulos/efeitos
   - Color grading
   - Export final

---

## 📋 Tabela de Framerates

Diferentes formatos requerem diferentes conversões:

| Formato         | FPS   | Conversão           | Exemplo: 25s |
| --------------- | ----- | ------------------- | ------------ |
| Cinema (padrão) | 24    | `frames/24`         | `600/24`     |
| HD padrão       | 30    | `frames/30`         | `750/30`     |
| HD NTSC         | 29.97 | `frames/30000*1001` | Complexo     |
| Slow-motion     | 60    | `frames/60`         | `1500/60`    |
| Broadcast PAL   | 25    | `frames/25`         | `625/25`     |

**Usar o padrão 30fps para não complicar!**

---

## 🔧 Troubleshooting

### "Arquivo de mídia não encontrado"

```xml
<!-- ❌ Errado -->
<asset-clip ref="original.mov" .../>
<asset-clip ref="./videos/original.mov" .../>

<!-- ✅ Correto -->
<asset-clip ref="file:///C:/Users/Nome/Videos/original.mov" .../>
```

### "Clips não aparecem"

- Verificar `duration` > 0
- Verificar `offset` < duração total
- Garantir `start` dentro do arquivo original

### "Audio dessincronizado"

```xml
<!-- Usar mesmos offset e start para vídeo e áudio -->
<clip ref="clip1" offset="0/30" start="0/30" .../>  <!-- vídeo -->
<clip ref="clip1" offset="0/30" start="0/30" .../>  <!-- áudio -->
```

---

## 📚 Arquivos de Referência

- `DOCUMENTACAO_FCPXML.md` - Documentação técnica completa
- `exemplo_fcpxml_segmentos.xml` - XML comentado do exemplo padrão
- `exemplo_fcpxml_alternativo.xml` - Variações de formato

---

## 🎓 Conceitos-Chave

- **Timebase:** Base de tempo para medir duração (frames)
- **Offset:** Posição na timeline do projeto
- **Start:** Posição no arquivo de mídia original
- **Duration:** Quanto tempo o clip dura
- **xfade:** Transição cross-dissolve de áudio e vídeo
- **FCPXML:** Formato aberto de projetos de edição (Final Cut Pro XML)

---

## 🆘 Precisa de Ajuda?

1. **Entender conversões:** Execute `python test_fcpxml_conversao.py`
2. **Ver estrutura XML:** Abra `exemplo_fcpxml_segmentos.xml`
3. **Ler documentação:** Ver `DOCUMENTACAO_FCPXML.md`
4. **Testar com seu vídeo:** Execute `python integrador_fcpxml.py seu_video.mov`

---

## ✅ Checklist de Uso

- [ ] Review `DOCUMENTACAO_FCPXML.md`
- [ ] Execute `python test_fcpxml_conversao.py`
- [ ] Teste com seus segmentos: `python fcpxml_generator.py --segments ...`
- [ ] Gere XML: `python integrador_fcpxml.py seu_video.mov`
- [ ] Importe em DaVinci: File → Import → FCPXML
- [ ] Verifique timeline com 3 clips + transições
- [ ] Export vídeo final

---

## 📞 Próximas Ações

1. **Testar com seu vídeo:**

   ```bash
   python integrador_fcpxml.py blog_gravacao.mov --output ./blog_editado/
   ```

2. **Importar em DaVinci:**
   - Abrir `blog_editado/projeto.fcpxml`
   - Adicionar títulos e efeitos
   - Export com codec desejado

3. **Automatizar:**
   - Integrar com seu workflow
   - Criar batch scripts para múltiplos vídeos
   - Adicionar em pipeline de produção

---

**Versão:** 1.0
**Data:** 2026-02-24
**Autor:** Auto-Edit Video Team
**Suporte:** Veja `DOCUMENTACAO_FCPXML.md` para detalhes técnicos
