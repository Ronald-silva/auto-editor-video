#!/usr/bin/env python
"""
integrador_fcpxml.py
====================
Integração completa: remove silêncios + gera FCPXML automaticamente.

Uso:
    python integrador_fcpxml.py input.mov --output resultado/

Este script:
    1. Detecta segmentos de fala usando Whisper
    2. Cria vídeo editado com transições xfade
    3. Gera FCPXML para importar em DaVinci Resolve
    4. Salva relatório com todos os dados
"""

import argparse
import os
import json
from pathlib import Path
from typing import List, Tuple
from datetime import datetime

# Importa os módulos existentes
from remove_silence import detect_speech_intervals, remover_silencio
from fcpxml_generator import FCPXMLGenerator


class IntegradorFCPXML:
    """Orquestra remoção de silêncios + geração de FCPXML."""

    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.log_data = {
            "timestamp": datetime.now().isoformat(),
            "segmentos": [],
            "duracao_original_sec": 0,
            "duracao_final_sec": 0,
            "economia_sec": 0,
            "arquivo_video": "",
            "arquivo_fcpxml": "",
        }

    def processar(
        self,
        input_file: str,
        fps: int = 30,
        method: str = "speech",
        min_silence: float = 0.35,
        padding: float = 0.15,
    ) -> bool:
        """Processa vídeo completo: detecta + edita + gera FCPXML."""

        print("\n" + "=" * 70)
        print("🎬 INTEGRADOR FCPXML - REMOÇÃO DE SILÊNCIOS")
        print("=" * 70)

        # ──────────────────────────────────────────────────────────────────
        # PASSO 1: Detectar segmentos de fala
        # ──────────────────────────────────────────────────────────────────

        print("\n[1/4] 🔍 Detectando segmentos de fala...")

        if method == "speech":
            keep_intervals = detect_speech_intervals(
                input_file,
                model_name="base",
                language="pt",
                padding=padding,
                min_silence=min_silence,
            )
        else:
            from remove_silence import detect_silence_ffmpeg
            keep_intervals = detect_silence_ffmpeg(
                input_file, threshold_db=-40, min_duration=min_silence
            )

        if not keep_intervals:
            print("❌ Nenhum segmento detectado. Abortando.")
            return False

        print(f"✅ Detectados {len(keep_intervals)} segmentos:")
        for idx, (start, end) in enumerate(keep_intervals, 1):
            duration = end - start
            print(f"   Seg {idx}: {start:.2f}s - {end:.2f}s ({duration:.2f}s)")

        # Armazenar para log
        self.log_data["segmentos"] = [
            {"start": start, "end": end, "duration": end - start}
            for start, end in keep_intervals
        ]

        # ──────────────────────────────────────────────────────────────────
        # PASSO 2: Remover silêncios e gerar vídeo editado
        # ──────────────────────────────────────────────────────────────────

        print("\n[2/4] ✂️  Removendo silêncios e aplicando transições...")

        output_video = str(self.output_dir / "video_cortado.mp4")
        success = remover_silencio(
            input_file,
            output_video,
            method=method,
            threshold_db=-40,
            min_duration=min_silence,
            padding=padding,
        )

        if not success:
            print("❌ Falha ao remover silêncios. Abortando.")
            return False

        print(f"✅ Vídeo cortado salvo: {output_video}")
        self.log_data["arquivo_video"] = output_video

        # ──────────────────────────────────────────────────────────────────
        # PASSO 3: Calcular estatísticas
        # ──────────────────────────────────────────────────────────────────

        print("\n[3/4] 📊 Calculando estatísticas...")

        from remove_silence import _get_duration

        duracao_original = _get_duration(input_file)
        duracao_final = sum(end - start for start, end in keep_intervals)
        # Adiciona transições (n-1) * 0.08s
        duracao_final_com_transicoes = duracao_final + (len(keep_intervals) - 1) * 0.08
        economia = duracao_original - duracao_final_com_transicoes

        self.log_data["duracao_original_sec"] = duracao_original
        self.log_data["duracao_final_sec"] = duracao_final_com_transicoes
        self.log_data["economia_sec"] = economia

        print(f"   Duração original: {duracao_original:.1f}s")
        print(f"   Duração final: {duracao_final_com_transicoes:.1f}s")
        print(f"   Silêncio removido: {economia:.1f}s ({economia/duracao_original*100:.1f}%)")

        # ──────────────────────────────────────────────────────────────────
        # PASSO 4: Gerar FCPXML
        # ──────────────────────────────────────────────────────────────────

        print("\n[4/4] 📝 Gerando FCPXML para DaVinci Resolve...")

        # Converter caminho para URI FCPXML
        input_uri = Path(input_file).resolve()
        if os.name == "nt":  # Windows
            input_uri = f"file:///{input_uri}".replace("\\", "/")
        else:  # Linux/Mac
            input_uri = f"file://{input_uri}"

        fcpxml_gen = FCPXMLGenerator(
            fps=fps,
            input_file=input_uri,
            project_name=Path(input_file).stem + "_cortado",
        )

        fcpxml_path = str(self.output_dir / "projeto.fcpxml")
        success_xml = fcpxml_gen.save_fcpxml(keep_intervals, fcpxml_path)

        if success_xml:
            print(f"✅ FCPXML gerado: {fcpxml_path}")
            self.log_data["arquivo_fcpxml"] = fcpxml_path
        else:
            print("⚠️  Aviso: FCPXML não pode ser salvo")

        # ──────────────────────────────────────────────────────────────────
        # PASSO 5: Gerar Relatório
        # ──────────────────────────────────────────────────────────────────

        self._gerar_relatorio()

        print("\n" + "=" * 70)
        print("✅ PROCESSO CONCLUÍDO COM SUCESSO!")
        print("=" * 70)
        print(f"\nArquivos gerados em: {self.output_dir.resolve()}")
        print(f"  📹 Vídeo editado: video_cortado.mp4")
        print(f"  📄 Projeto FCPXML: projeto.fcpxml")
        print(f"  📊 Relatório: relatorio.json")
        print(f"\n💡 Próximos passos:")
        print(f"  1. Abrir DaVinci Resolve")
        print(f"  2. File → Import → FCPXML Project")
        print(f"  3. Selecionar: {fcpxml_path}")
        print()

        return True

    def _gerar_relatorio(self):
        """Gera relatório JSON com todos os dados."""
        relatorio_path = self.output_dir / "relatorio.json"

        with open(relatorio_path, "w", encoding="utf-8") as f:
            json.dump(self.log_data, f, indent=2, ensure_ascii=False)

        print(f"✅ Relatório salvo: {relatorio_path}")

    def _imprimir_tabela_conversao(self, keep_intervals: List[Tuple[float, float]]):
        """Imprime tabela de conversão segundos → FCPXML."""
        print("\n📋 Tabela de Conversão Segundos → FCPXML:")
        print("-" * 80)
        print(f"{'Seg':<5} {'Início (s)':<12} {'Frames':<10} {'FCPXML':<15} {'Offset':<15}")
        print("-" * 80)

        offset_frames = 0
        xfade_frames = 3  # 0.08s em 30fps

        for idx, (start, end) in enumerate(keep_intervals, 1):
            dur_frames = int((end - start) * 30)
            start_frames = int(start * 30)

            fcpxml_dur = f"{dur_frames}/30"
            fcpxml_offset = f"{offset_frames}/30"
            fcpxml_start = f"{start_frames}/30"

            print(
                f"{idx:<5} {start:<12.2f} {dur_frames:<10} {fcpxml_dur:<15} {fcpxml_offset:<15}"
            )

            offset_frames += dur_frames + xfade_frames

        print("-" * 80)


def main():
    parser = argparse.ArgumentParser(
        description="Remove silêncios + gera FCPXML automaticamente"
    )
    parser.add_argument("input", help="Vídeo de entrada")
    parser.add_argument(
        "--output",
        default="./resultado_fcpxml",
        help="Diretório de saída (padrão: ./resultado_fcpxml)",
    )
    parser.add_argument(
        "--method",
        choices=["speech", "volume"],
        default="speech",
        help="Método de detecção (padrão: speech)",
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=30,
        help="Taxa de frames (padrão: 30)",
    )
    parser.add_argument(
        "--min-silence",
        type=float,
        default=0.35,
        help="Pausa mínima em segundos (padrão: 0.35)",
    )
    parser.add_argument(
        "--padding",
        type=float,
        default=0.15,
        help="Padding ao redor de fala em segundos (padrão: 0.15)",
    )

    args = parser.parse_args()

    # Validar entrada
    if not os.path.exists(args.input):
        print(f"❌ Arquivo não encontrado: {args.input}")
        return False

    # Processar
    integrador = IntegradorFCPXML(args.output)
    success = integrador.processar(
        args.input,
        fps=args.fps,
        method=args.method,
        min_silence=args.min_silence,
        padding=args.padding,
    )

    return success


if __name__ == "__main__":
    import sys

    success = main()
    sys.exit(0 if success else 1)
