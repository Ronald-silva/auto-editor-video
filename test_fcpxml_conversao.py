#!/usr/bin/env python
"""
test_fcpxml_conversao.py
========================
Script interativo para demonstrar conversão de tempos e geração de FCPXML.

Uso:
    python test_fcpxml_conversao.py

Este script:
    1. Demonstra conversão Segundos → Frames → FCPXML
    2. Gera arquivo XML de exemplo
    3. Imprime tabelas de referência
"""

from fcpxml_generator import FCPXMLGenerator


def exemplo_conversao_basica():
    """Demonstra conversão básica de segundos para FCPXML."""
    print("\n" + "=" * 70)
    print("1️⃣ CONVERSÃO BÁSICA: SEGUNDOS → FCPXML")
    print("=" * 70)

    gen = FCPXMLGenerator()

    exemplos = [
        (0.08, "Transição xfade padrão"),
        (1, "1 segundo"),
        (25, "Segmento 1: 0-25s"),
        (45, "Início Segmento 2"),
        (75, "Duração Segmento 2"),
        (120, "Fim Segmento 2"),
        (150, "Início Segmento 3"),
        (300, "Fim Segmento 3"),
    ]

    print(f"\n{'Tempo (s)':<12} {'Frames':<12} {'FCPXML':<15} {'Timecode':<15} {'Descrição':<30}")
    print("-" * 84)

    for sec, desc in exemplos:
        frames = gen._seconds_to_frames(sec)
        fcpxml = gen._seconds_to_fcpxml(sec)
        timecode = gen._seconds_to_timecode(sec)
        print(f"{sec:<12.2f} {frames:<12} {fcpxml:<15} {timecode:<15} {desc:<30}")


def exemplo_segmentos_3():
    """Demonstra os 3 segmentos do exemplo."""
    print("\n" + "=" * 70)
    print("2️⃣ EXEMPLO PRÁTICO: 3 SEGMENTOS")
    print("=" * 70)

    keep_intervals = [(0, 25), (45, 120), (150, 300)]
    gen = FCPXMLGenerator()

    print("\n📍 Segmentos (entrada em segundos):")
    for idx, (start, end) in enumerate(keep_intervals, 1):
        duration = end - start
        print(f"   Seg {idx}: {start:>6.1f}s {'-':>2} {end:>6.1f}s  (duração: {duration:>6.1f}s)")

    print("\n🔄 Conversão para FCPXML:")
    print(f"\n{'Tipo':<12} {'Tempo':<12} {'Frames':<12} {'FCPXML':<15}")
    print("-" * 53)

    cumulative_offset_sec = 0.0
    xfade_duration_sec = 0.08

    for idx, (start, end) in enumerate(keep_intervals, 1):
        duration = end - start
        offset_sec = cumulative_offset_sec

        offset_frames = gen._seconds_to_frames(offset_sec)
        duration_frames = gen._seconds_to_frames(duration)
        start_frames = gen._seconds_to_frames(start)

        offset_fcpxml = gen._frames_to_fcpxml(offset_frames)
        duration_fcpxml = gen._frames_to_fcpxml(duration_frames)
        start_fcpxml = gen._frames_to_fcpxml(start_frames)

        print(f"Seg {idx} offset  {offset_sec:<12.2f} {offset_frames:<12} {offset_fcpxml:<15}")
        print(f"Seg {idx} duration{duration:<12.2f} {duration_frames:<12} {duration_fcpxml:<15}")
        print(f"Seg {idx} start   {start:<12.2f} {start_frames:<12} {start_fcpxml:<15}")

        cumulative_offset_sec += duration + xfade_duration_sec

        if idx < len(keep_intervals):
            xfade_frames = gen._seconds_to_frames(xfade_duration_sec)
            xfade_fcpxml = gen._frames_to_fcpxml(xfade_frames)
            print(f"Xfade...       {xfade_duration_sec:<12.2f} {xfade_frames:<12} {xfade_fcpxml:<15}")

    total_duration = sum(end - start for start, end in keep_intervals)
    total_duration += (len(keep_intervals) - 1) * xfade_duration_sec
    print("-" * 53)
    print(f"TOTAL          {total_duration:<12.2f} {gen._seconds_to_frames(total_duration):<12} {gen._seconds_to_fcpxml(total_duration):<15}")


def exemplo_xml_estrutura():
    """Exibe estrutura XML de um segmento."""
    print("\n" + "=" * 70)
    print("3️⃣ ESTRUTURA XML - SEGMENTO INDIVIDUAL")
    print("=" * 70)

    print("""
<!-- SEGMENTO 1: 0-25 segundos -->
<!-- Cálculos:
       Start: 0s × 30fps = 0 frames → "0/30"
       Duration: 25s × 30fps = 750 frames → "750/30"
       Offset: 0 frames (primeiro na timeline) → "0/30"
-->

<clip ref="clip1"
      name="Seg_1"
      offset="0/30"
      duration="750/30"
      start="0/30"
      enabled="1">
    <timeMap>
        <timept value="0/1" frameDuration="1/30"/>
    </timeMap>
</clip>

<!-- TRANSIÇÃO XFADE (0.08s = 2.4 frames, arredonda para 3) -->
<transition
    offset="750/30"
    enabled="1"
    duration="3/30">
    <effect name="Cross Dissolve">
        <param name="blend" value="Linear"/>
        <param name="duration" value="3/30"/>
    </effect>
</transition>

<!-- SEGMENTO 2: 45-120 segundos (75s de duração) -->
<!-- Cálculos:
       Start: 45s × 30fps = 1350 frames → "1350/30"
       Duration: 75s × 30fps = 2250 frames → "2250/30"
       Offset: (750 frames seg1 + 3 frames xfade) = 753 frames → "753/30"
-->

<clip ref="clip1"
      name="Seg_2"
      offset="753/30"
      duration="2250/30"
      start="1350/30"
      enabled="1">
    <timeMap>
        <timept value="0/1" frameDuration="1/30"/>
    </timeMap>
</clip>
""")


def exemplo_comando_cli():
    """Exibe exemplos de uso via CLI."""
    print("\n" + "=" * 70)
    print("4️⃣ EXEMPLOS DE USO VIA LINHA DE COMANDO")
    print("=" * 70)

    print("""
╔════════════════════════════════════════════════════════════════════╗
║ OPÇÃO 1: Gerar FCPXML direto (segmentos conhecidos)              ║
╚════════════════════════════════════════════════════════════════════╝

python fcpxml_generator.py \\
    --segments 0 25 45 120 150 300 \\
    --input "file:///C:/videos/original.mov" \\
    --output "projeto.fcpxml" \\
    --fps 30 \\
    --name "Vídeo_Cortado"

Resultado:
  ✅ projeto.fcpxml (pronto para importar em DaVinci)


╔════════════════════════════════════════════════════════════════════╗
║ OPÇÃO 2: Integração completa (detecta + edita + gera FCPXML)     ║
╚════════════════════════════════════════════════════════════════════╝

python integrador_fcpxml.py input.mov --output ./resultado/

Resultado:
  ✅ video_cortado.mp4 (vídeo com silêncios removidos)
  ✅ projeto.fcpxml (para edição futura em DaVinci)
  ✅ relatorio.json (logs detalhados)


╔════════════════════════════════════════════════════════════════════╗
║ OPÇÃO 3: Método tradicional (só remove silêncios)                 ║
╚════════════════════════════════════════════════════════════════════╝

python remove_silence.py input.mov output.mov --method speech

Resultado:
  ✅ output.mov (vídeo editado final, pronto para usar)
""")


def exemplo_davinci():
    """Exibe passos para importar em DaVinci."""
    print("\n" + "=" * 70)
    print("5️⃣ IMPORTAR EM DAVINCI RESOLVE")
    print("=" * 70)

    print("""
PASSO 1: Preparar arquivos
  📁 Projeto/
  ├── video_original.mov
  └── projeto.fcpxml

PASSO 2: Abrir DaVinci Resolve
  • File → Import → FCPXML Project
  • Selecionar "projeto.fcpxml"
  • Confirmador

PASSO 3: Verificar Na Timeline
  ✅ 3 clips com transições xfade entre eles
  ✅ Áudio sincronizado com vídeo
  ✅ Duração total ~250 segundos
  ✅ Pronto para edição adicional

PASSO 4: Exportar Vídeo Final
  • File → Export → Media
  • Escolher codec (ProRes, H.264, etc)
  • Render
""")


def exemplo_tabela_referencia():
    """Tabela de referência completa."""
    print("\n" + "=" * 70)
    print("6️⃣ TABELA DE REFERÊNCIA - CONVERSÃO TEMPOS")
    print("=" * 70)

    gen = FCPXMLGenerator()

    dados = [
        ("0.08", 0.08, "Xfade padrão"),
        ("0.5", 0.5, "Duração mínima segmento"),
        ("1", 1, "1 segundo"),
        ("5", 5, "5 segundos"),
        ("25", 25, "Seg 1: 0-25s"),
        ("45", 45, "Seg 2: início"),
        ("75", 75, "Seg 2: duração"),
        ("120", 120, "Seg 2: fim"),
        ("150", 150, "Seg 3: início"),
        ("300", 300, "Seg 3: fim"),
        ("600", 600, "10 minutos"),
    ]

    print(f"\n{'Tempo':<8} {'Frames':<10} {'FCPXML':<15} {'Timecode':<15} {'Descrição':<30}")
    print("-" * 80)

    for tempo_str, sec, desc in dados:
        frames = gen._seconds_to_frames(sec)
        fcpxml = gen._seconds_to_fcpxml(sec)
        timecode = gen._seconds_to_timecode(sec)
        print(
            f"{tempo_str:<8} {frames:<10} {fcpxml:<15} {timecode:<15} {desc:<30}"
        )


def main():
    print("\n")
    print("╔" + "=" * 68 + "╗")
    print("║" + " " * 15 + "TESTE FCPXML - REMOÇÃO DE SILÊNCIOS" + " " * 19 + "║")
    print("╚" + "=" * 68 + "╝")

    exemplo_conversao_basica()
    exemplo_segmentos_3()
    exemplo_xml_estrutura()
    exemplo_comando_cli()
    exemplo_davinci()
    exemplo_tabela_referencia()

    # Gerar arquivo de exemplo
    print("\n" + "=" * 70)
    print("7️⃣ GERANDO ARQUIVO DE EXEMPLO...")
    print("=" * 70)

    gen = FCPXMLGenerator(
        input_file="file:///C:/videos/exemplo.mov", project_name="Teste_3_Segmentos"
    )
    keep_intervals = [(0, 25), (45, 120), (150, 300)]

    try:
        gen.save_fcpxml(keep_intervals, "exemplo_teste.fcpxml")
        print("✅ Arquivo gerado: exemplo_teste.fcpxml")
        print("   Você pode agora importar este arquivo em DaVinci Resolve!")
    except Exception as e:
        print(f"❌ Erro ao gerar arquivo: {e}")

    print("\n" + "=" * 70)
    print("✅ TESTE CONCLUÍDO!")
    print("=" * 70)
    print("\n💡 Próximas ações:")
    print("   1. Revisar a documentação em DOCUMENTACAO_FCPXML.md")
    print("   2. Usar integrador_fcpxml.py com seu próprio vídeo")
    print("   3. Importar projeto.fcpxml em DaVinci Resolve")
    print()


if __name__ == "__main__":
    main()
