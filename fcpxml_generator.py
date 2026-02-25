#!/usr/bin/env python
"""
fcpxml_generator.py
===================
Gera FCPXML funcional a partir dos intervalos de fala detectados.
Ideal para integrar com remove_silence.py

Uso:
    python fcpxml_generator.py \
        --segments 0 25 45 120 150 300 \
        --input original.mov \
        --output projeto_editado.fcpxml
"""

import argparse
from typing import List, Tuple
from datetime import datetime


class FCPXMLGenerator:
    """
    Gerador de FCPXML para remoção de silêncios.

    Tabela de Conversão Tempos → FCPXML:
    ====================================
    FCPXML usa uma base de tempo (timebase) em frações.

    Para 30fps (padrão):
    - 1 segundo = 30 frames
    - Formato: numerador/30 (ou "frames/30")

    Exemplos:
    - 25 segundos = 25s × 30 = 750 frames → "750/30"
    - 45 segundos = 45s × 30 = 1350 frames → "1350/30" (start)
    - 120 segundos = 120s × 30 = 3600 frames
    - Duração 45s = 45s × 30 = 1350 frames
    """

    def __init__(self, fps: int = 30, input_file: str = "", project_name: str = "Projeto_Cortado"):
        self.fps = fps
        self.input_file = input_file or "file:///C:/videos/original.mov"
        self.project_name = project_name
        self.xfade_duration_sec = 0.08  # Transição de 80ms entre segmentos
        self.xfade_frames = self._seconds_to_frames(self.xfade_duration_sec)

    def _seconds_to_frames(self, seconds: float) -> int:
        """Converte segundos para frames (timebase FCPXML)."""
        return int(seconds * self.fps)

    def _frames_to_fcpxml(self, frames: int) -> str:
        """Converte frames para formato FCPXML (frames/fps)."""
        return f"{frames}/{self.fps}"

    def _seconds_to_fcpxml(self, seconds: float) -> str:
        """Converte segundos direto para formato FCPXML."""
        frames = self._seconds_to_frames(seconds)
        return self._frames_to_fcpxml(frames)

    def _seconds_to_timecode(self, seconds: float) -> str:
        """Converte segundos para timecode HH:MM:SS:FF."""
        frames = self._seconds_to_frames(seconds) % self.fps
        seconds_int = int(seconds)
        hours = seconds_int // 3600
        minutes = (seconds_int % 3600) // 60
        secs = seconds_int % 60
        return f"{hours:02d}:{minutes:02d}:{secs:02d}:{frames:02d}"

    def generate_fcpxml(self, keep_intervals: List[Tuple[float, float]]) -> str:
        """
        Gera FCPXML completo a partir de intervalos (start, end) em segundos.

        Args:
            keep_intervals: Lista de tuplas (start_sec, end_sec)
                            Ex: [(0, 25), (45, 120), (150, 300)]

        Returns:
            String FCPXML completa
        """
        if not keep_intervals:
            raise ValueError("Nenhum intervalo fornecido!")

        # Cálculo da duração total do projeto
        total_duration_sec = sum(end - start for start, end in keep_intervals)
        # Adiciona transições entre segmentos (n-1 transições)
        total_duration_sec += (len(keep_intervals) - 1) * self.xfade_duration_sec
        total_duration_fcpxml = self._seconds_to_fcpxml(total_duration_sec)

        # Cálculo da duração do vídeo original
        original_duration_sec = 600  # 10 minutos padrão
        original_duration_fcpxml = self._seconds_to_fcpxml(original_duration_sec)

        # Header XML
        xml = '<?xml version="1.0" encoding="UTF-8"?>\n'
        xml += '<!--\n'
        xml += f'    PROJETO FCPXML AUTOMÁTICO - {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}\n'
        xml += '    Gerado por fcpxml_generator.py\n'
        xml += f'    Segmentos: {len(keep_intervals)}\n'
        xml += f'    Duração Total: {total_duration_sec:.2f}s ({self._seconds_to_timecode(total_duration_sec)})\n'
        xml += '-->\n\n'
        xml += '<fcpxml version="1.9">\n'

        # Resources
        xml += '    <resources>\n'
        xml += '        <format id="r1" framerate="30/1" width="1920" height="1080"/>\n'
        xml += '        <timecode id="tc1" rounding-method="round-half-up" rate="30/1" start-timecode="00:00:00:00"/>\n'
        xml += f'        <media id="clip1">\n'
        xml += f'            <video format="r1" duration="{original_duration_fcpxml}" render-format="r1">\n'
        xml += f'                <asset-clip ref="{self.input_file}"\n'
        xml += f'                           duration="{original_duration_fcpxml}" format="r1" start="0"/>\n'
        xml += f'            </video>\n'
        xml += f'            <audio lane="stereo">\n'
        xml += f'                <asset-clip ref="{self.input_file}"\n'
        xml += f'                           duration="{original_duration_fcpxml}" src="stereo" offset="0"/>\n'
        xml += f'            </audio>\n'
        xml += f'        </media>\n'
        xml += '    </resources>\n\n'

        # Project e Sequence
        xml += f'    <project name="{self.project_name}" format="r1" duration="{total_duration_fcpxml}">\n'
        xml += f'        <sequence format="r1" duration="{total_duration_fcpxml}" tcStart="00:00:00:00" tcFormat="NDF">\n'

        # Spine (video track)
        xml += '            <spine>\n'

        cumulative_offset_sec = 0.0

        for idx, (start_sec, end_sec) in enumerate(keep_intervals):
            seg_duration_sec = end_sec - start_sec
            seg_duration_fcpxml = self._seconds_to_fcpxml(seg_duration_sec)
            seg_offset_fcpxml = self._seconds_to_fcpxml(cumulative_offset_sec)
            seg_start_fcpxml = self._seconds_to_fcpxml(start_sec)

            # Clip de vídeo
            xml += f'                <!-- SEGMENTO {idx + 1}: {start_sec:.1f}s-{end_sec:.1f}s ({seg_duration_sec:.1f}s) -->\n'
            xml += f'                <clip ref="clip1" name="Seg_{idx + 1}"\n'
            xml += f'                      offset="{seg_offset_fcpxml}" duration="{seg_duration_fcpxml}"\n'
            xml += f'                      start="{seg_start_fcpxml}" enabled="1">\n'
            xml += f'                    <timeMap>\n'
            xml += f'                        <timept value="0/1" frameDuration="1/30"/>\n'
            xml += f'                    </timeMap>\n'
            xml += f'                </clip>\n'

            cumulative_offset_sec += seg_duration_sec

            # Transição xfade (exceto após o último segmento)
            if idx < len(keep_intervals) - 1:
                xfade_offset_fcpxml = self._seconds_to_fcpxml(cumulative_offset_sec)
                xfade_duration_fcpxml = self._frames_to_fcpxml(self.xfade_frames)
                xml += f'                <!-- TRANSIÇÃO XFADE (80ms) -->\n'
                xml += f'                <transition offset="{xfade_offset_fcpxml}" enabled="1" duration="{xfade_duration_fcpxml}">\n'
                xml += f'                    <effect name="Cross Dissolve">\n'
                xml += f'                        <param name="blend" value="Linear"/>\n'
                xml += f'                        <param name="duration" value="{xfade_duration_fcpxml}"/>\n'
                xml += f'                    </effect>\n'
                xml += f'                </transition>\n'
                cumulative_offset_sec += self.xfade_duration_sec

        xml += '            </spine>\n\n'

        # Audio track
        xml += '            <audio lane="stereo" name="Audio Principal">\n'
        cumulative_offset_sec = 0.0

        for idx, (start_sec, end_sec) in enumerate(keep_intervals):
            seg_duration_sec = end_sec - start_sec
            seg_duration_fcpxml = self._seconds_to_fcpxml(seg_duration_sec)
            seg_offset_fcpxml = self._seconds_to_fcpxml(cumulative_offset_sec)
            seg_start_fcpxml = self._seconds_to_fcpxml(start_sec)

            xml += f'                <clip ref="clip1" name="Audio_Seg_{idx + 1}"\n'
            xml += f'                      offset="{seg_offset_fcpxml}" duration="{seg_duration_fcpxml}"\n'
            xml += f'                      start="{seg_start_fcpxml}" src="stereo" enabled="1">\n'
            xml += f'                    <timeMap>\n'
            xml += f'                        <timept value="0/1" frameDuration="1/30"/>\n'
            xml += f'                    </timeMap>\n'
            xml += f'                </clip>\n'

            cumulative_offset_sec += seg_duration_sec

            if idx < len(keep_intervals) - 1:
                xfade_offset_fcpxml = self._seconds_to_fcpxml(cumulative_offset_sec)
                xfade_duration_fcpxml = self._frames_to_fcpxml(self.xfade_frames)
                xml += f'                <transition offset="{xfade_offset_fcpxml}" enabled="1" duration="{xfade_duration_fcpxml}">\n'
                xml += f'                    <effect name="Cross Fade">\n'
                xml += f'                        <param name="duration" value="{xfade_duration_fcpxml}"/>\n'
                xml += f'                        <param name="curve" value="Linear"/>\n'
                xml += f'                    </effect>\n'
                xml += f'                </transition>\n'
                cumulative_offset_sec += self.xfade_duration_sec

        xml += '            </audio>\n'
        xml += '        </sequence>\n'
        xml += '    </project>\n'
        xml += '</fcpxml>\n'

        return xml

    def save_fcpxml(self, keep_intervals: List[Tuple[float, float]], output_file: str) -> bool:
        """Gera e salva FCPXML em arquivo."""
        try:
            fcpxml_content = self.generate_fcpxml(keep_intervals)
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(fcpxml_content)
            print(f"FCPXML salvo em: {output_file}")
            return True
        except Exception as e:
            print(f"Erro ao salvar FCPXML: {e}")
            return False


def main():
    parser = argparse.ArgumentParser(
        description="Gera FCPXML a partir de intervalos de fala"
    )
    parser.add_argument(
        "--segments",
        nargs='+',
        type=float,
        required=True,
        help="Pares start/end em segundos: --segments 0 25 45 120 150 300"
    )
    parser.add_argument(
        "--input",
        default="file:///C:/videos/original.mov",
        help="Arquivo de entrada (URI FCPXML)"
    )
    parser.add_argument(
        "--output",
        default="projeto_editado.fcpxml",
        help="Arquivo FCPXML de saída"
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=30,
        help="Taxa de frames (padrão: 30)"
    )
    parser.add_argument(
        "--name",
        default="Projeto_Cortado",
        help="Nome do projeto"
    )

    args = parser.parse_args()

    # Converte lista de números em pares (start, end)
    if len(args.segments) % 2 != 0:
        print("Erro: forneça pares start/end")
        return False

    keep_intervals = []
    for i in range(0, len(args.segments), 2):
        keep_intervals.append((args.segments[i], args.segments[i + 1]))

    # Gera FCPXML
    gen = FCPXMLGenerator(
        fps=args.fps,
        input_file=args.input,
        project_name=args.name
    )

    print("\n📊 Conversão Tempos → FCPXML:")
    print("=" * 60)
    for start, end in keep_intervals:
        duration = end - start
        print(f"  Segmento: {start:.1f}s→{end:.1f}s (duração: {duration:.1f}s)")
        print(f"    Start FCPXML: {gen._seconds_to_fcpxml(start)}")
        print(f"    Duration FCPXML: {gen._seconds_to_fcpxml(duration)}")
        print(f"    Timecode: {gen._seconds_to_timecode(start)} → {gen._seconds_to_timecode(end)}")
        print()

    return gen.save_fcpxml(keep_intervals, args.output)


if __name__ == "__main__":
    main()
