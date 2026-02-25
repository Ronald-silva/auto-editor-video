#!/usr/bin/env python
"""
remove_silence.py
Remoção inteligente de silêncios e falas irrelevantes com Whisper.
Aplica transições xfade suaves entre os segmentos mantidos.
"""
import argparse
import subprocess
import tempfile
import re
import sys
import os
import glob as _glob
import shutil
import whisper


def _find_ffmpeg() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        pattern = os.path.join(
            local_app, "Microsoft", "WinGet", "Packages",
            "Gyan.FFmpeg_*", "ffmpeg-*", "bin", "ffmpeg.exe"
        )
        matches = _glob.glob(pattern)
        if matches:
            return matches[0]
    return "ffmpeg"


FFMPEG_BIN = _find_ffmpeg()

# Adiciona o diretório do ffmpeg ao PATH para que o Whisper também o encontre
_ffmpeg_dir = os.path.dirname(FFMPEG_BIN)
if _ffmpeg_dir and _ffmpeg_dir not in os.environ.get("PATH", ""):
    os.environ["PATH"] = _ffmpeg_dir + os.pathsep + os.environ.get("PATH", "")


# ─── Palavras de enchimento do Português ────────────────────────────────────
# Quando aparecem ISOLADAS (sem contexto) são removidas junto com a pausa.
FILLER_WORDS = {
    "ã", "ãh", "ah", "eh", "ih", "oh", "uh",
    "né", "né?", "entendeu", "entendeu?", "sabe", "sabe?",
    "então", "tipo", "assim", "certo", "certo?",
    "tá", "tá?", "ta", "ok", "okay",
    "hmm", "hm", "mm", "uhm", "uhh",
    "bom", "bem", "então...", "né...",
}

# Comprimento máximo de uma "fala" para ser considerada filler (em segundos)
FILLER_MAX_DURATION = 0.6

# Pausa mínima para gerar um corte (segundos)
MIN_SILENCE_GAP = 0.35

# Duração mínima de um segmento para ser mantido (segundos)
MIN_SEGMENT_DURATION = 0.5

# Padding ao redor de cada fala mantida (segundos)
SPEECH_PADDING = 0.15

# Duração da transição xfade entre segmentos (segundos)
XFADE_DURATION = 0.08


def _normalize_word(word: str) -> str:
    """Remove pontuação e normaliza para comparação com FILLER_WORDS."""
    return re.sub(r"[^\w]", "", word.lower().strip())


def detect_speech_intervals(
    input_file: str,
    model_name: str = "base",
    language: str = "pt",
    padding: float = SPEECH_PADDING,
    min_silence: float = MIN_SILENCE_GAP,
    word_threshold: float = 0.3,
) -> list:
    """
    Usa Whisper para detectar onde há fala real.
    Remove silêncios, pausas longas e palavras de enchimento isoladas.
    Retorna lista de tuplas (start, end) para manter.
    """
    print(f"[Corte Inteligente] Analisando fala com Whisper ({model_name})...")

    try:
        model = whisper.load_model(model_name)
    except Exception as e:
        print(f"Erro ao carregar Whisper: {e}")
        return []

    result = model.transcribe(
        input_file, language=language, word_timestamps=True, verbose=False
    )

    # ── Filtragem de palavras ────────────────────────────────────────────────
    all_words = []
    skipped = 0

    for seg in result["segments"]:
        # Ignora segmentos de não-fala (alucinações do Whisper)
        if seg.get("no_speech_prob", 0) > 0.75:
            continue

        for w in seg.get("words", []):
            prob = w.get("probability", 1.0)
            word_text = w.get("word", "").strip()
            normalized = _normalize_word(word_text)
            duration = w.get("end", 0) - w.get("start", 0)

            # Remove palavras de baixa confiança
            if prob < word_threshold:
                skipped += 1
                continue

            # Remove filler words isoladas curtas
            if normalized in FILLER_WORDS and duration <= FILLER_MAX_DURATION:
                skipped += 1
                continue

            all_words.append(w)

    if not all_words:
        print("Nenhuma fala detectada.")
        return []

    print(
        f"Detectadas {len(all_words)} palavras válidas "
        f"({skipped} fillers/ruídos removidos). Calculando intervalos..."
    )

    # ── Agrupamento em intervalos ────────────────────────────────────────────
    current_start = max(0.0, all_words[0]["start"] - padding)
    current_end = all_words[0]["end"] + padding
    keep_intervals = []

    for i in range(1, len(all_words)):
        w = all_words[i]
        w_start = w["start"] - padding
        w_end = w["end"] + padding

        if w_start <= current_end + min_silence:
            current_end = max(current_end, w_end)
        else:
            dur = current_end - current_start
            if dur >= MIN_SEGMENT_DURATION:
                keep_intervals.append((current_start, current_end))
            current_start = max(0.0, w_start)
            current_end = w_end

    # Adiciona o último segmento
    dur = current_end - current_start
    if dur >= MIN_SEGMENT_DURATION:
        keep_intervals.append((current_start, current_end))

    return keep_intervals


def detect_silence_ffmpeg(input_file, threshold_db=-40, min_duration=0.5):
    """Método baseado em volume (fallback rápido sem IA)."""
    cmd = [
        FFMPEG_BIN, "-i", input_file,
        "-af", f"silencedetect=noise={threshold_db}dB:d={min_duration}",
        "-f", "null", "-"
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=True)
    except subprocess.CalledProcessError as e:
        print(f"Erro ao detectar silêncio: {e}")
        return []

    output = result.stderr
    silence_starts, silence_ends = [], []

    for line in output.splitlines():
        if "silence_start" in line:
            m = re.search(r"silence_start: ([\d\.]+)", line)
            if m:
                silence_starts.append(float(m.group(1)))
        elif "silence_end" in line:
            m = re.search(r"silence_end: ([\d\.]+)", line)
            if m:
                silence_ends.append(float(m.group(1)))

    duration_cmd = [FFMPEG_BIN, "-i", input_file]
    dur_res = subprocess.run(duration_cmd, capture_output=True, text=True, encoding="utf-8")
    dur_match = re.search(r"Duration: (\d{2}):(\d{2}):(\d{2}\.\d{2})", dur_res.stderr)
    if not dur_match:
        return []

    h, m, s = dur_match.groups()
    total_duration = float(h) * 3600 + float(m) * 60 + float(s)
    keep_intervals = []
    current_time = 0.0

    if silence_ends and (not silence_starts or silence_starts[0] > silence_ends[0]):
        silence_starts.insert(0, 0.0)

    for start, end in zip(silence_starts, silence_ends):
        if start > current_time:
            keep_intervals.append((current_time, start))
        current_time = end

    if current_time < total_duration:
        keep_intervals.append((current_time, total_duration))

    return keep_intervals


def _get_duration(path: str) -> float:
    """Retorna duração em segundos via ffprobe."""
    bin_dir = os.path.dirname(FFMPEG_BIN)
    ffprobe = os.path.join(bin_dir, "ffprobe")
    r = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", path],
        capture_output=True, text=True, encoding="utf-8"
    )
    try:
        return float(r.stdout.strip())
    except Exception:
        return 0.0


def remover_silencio(
    input_file: str,
    output_file: str,
    method: str = "speech",
    threshold_db: float = -40,
    min_duration: float = MIN_SILENCE_GAP,
    padding: float = SPEECH_PADDING,
) -> bool:
    """
    Orquestrador de remoção de silêncio.

    Fluxo:
      1. Detecta intervalos de fala (Whisper ou volume)
      2. Extrai cada segmento como clip temporário
      3. Concatena com transições xfade suaves (0.08s)
         → resultado: vídeo dinâmico sem pausas mortas
    """
    print(f"[Corte] Iniciando em '{os.path.basename(input_file)}' — método: {method.upper()}")

    # ── 1. Detectar intervalos ───────────────────────────────────────────────
    if method == "speech":
        keep_intervals = detect_speech_intervals(
            input_file, model_name="base",
            min_silence=min_duration, padding=padding
        )
    else:
        keep_intervals = detect_silence_ffmpeg(input_file, threshold_db, min_duration)

    if not keep_intervals:
        print("Nenhum intervalo encontrado. Abortando.")
        return False

    print(f"Mantendo {len(keep_intervals)} segmentos de fala.")

    # ── 2. Extrair cada segmento como clip temporário ────────────────────────
    tmp_dir = tempfile.mkdtemp(prefix="smart_cut_")
    clip_paths = []

    try:
        for i, (start, end) in enumerate(keep_intervals):
            dur = end - start
            clip_out = os.path.join(tmp_dir, f"seg_{i:04d}.mp4")
            cmd = [
                FFMPEG_BIN, "-y",
                "-ss", f"{start:.4f}",
                "-to", f"{end:.4f}",
                "-i", input_file,
                "-c:v", "libx264", "-preset", "fast", "-crf", "22",
                "-c:a", "aac", "-b:a", "192k",
                "-r", "30",
                clip_out,
            ]
            result = subprocess.run(
                cmd, capture_output=True, text=True,
                encoding="utf-8", errors="replace"
            )
            if result.returncode == 0 and os.path.exists(clip_out):
                clip_paths.append(clip_out)
            else:
                print(f"  Aviso: segmento {i} falhou, pulando.")

        if not clip_paths:
            print("Nenhum segmento extraído com sucesso.")
            return False

        # ── 3. Concatenar com xfade ──────────────────────────────────────────
        print(f"Aplicando transições xfade entre {len(clip_paths)} segmentos...")

        n = len(clip_paths)
        if n == 1:
            shutil.copy(clip_paths[0], output_file)
            print(f"Vídeo salvo (segmento único): {output_file}")
            return True

        FADE = XFADE_DURATION
        durations = [_get_duration(c) for c in clip_paths]

        inputs_args = []
        for c in clip_paths:
            inputs_args += ["-i", c]

        fc_norm = []
        for i in range(n):
            fc_norm.append(f"[{i}:v]fps=fps=30,settb=1/30[nv{i}]")
            fc_norm.append(f"[{i}:a]aresample=44100,asetpts=PTS-STARTPTS[na{i}]")

        fc_v, fc_a = [], []
        prev_v, prev_a = "nv0", "na0"
        cumulative = 0.0

        for i in range(1, n):
            offset = max(cumulative + durations[i - 1] - FADE, 0.01)
            tag_v = f"xv{i}" if i < n - 1 else "vout"
            tag_a = f"xa{i}" if i < n - 1 else "aout"
            fc_v.append(
                f"[{prev_v}][nv{i}]xfade=transition=fade:duration={FADE}:offset={offset:.4f}[{tag_v}]"
            )
            fc_a.append(
                f"[{prev_a}][na{i}]acrossfade=d={FADE}:c1=tri:c2=tri[{tag_a}]"
            )
            prev_v, prev_a = tag_v, tag_a
            cumulative = offset

        fc = ";".join(fc_norm + fc_v + fc_a)

        cmd = [FFMPEG_BIN, "-y"] + inputs_args + [
            "-filter_complex", fc,
            "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "fast", "-crf", "22",
            "-c:a", "aac", "-b:a", "192k",
            output_file,
        ]
        result = subprocess.run(
            cmd, capture_output=True, text=True,
            encoding="utf-8", errors="replace"
        )

        if result.returncode == 0:
            print(f"Vídeo cortado salvo em: {output_file}")
            return True
        else:
            print("Erro na concatenação:", result.stderr[-600:])
            return False

    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Remove silêncio de vídeos")
    parser.add_argument("input", help="Vídeo de entrada")
    parser.add_argument("output", help="Vídeo de saída")
    parser.add_argument(
        "--method", default="speech", choices=["speech", "volume"],
        help="Método de corte: 'speech' (fala/whisper) ou 'volume' (dB/ffmpeg)"
    )
    parser.add_argument("--threshold", type=float, default=-40)
    parser.add_argument("--min-silence", type=float, default=MIN_SILENCE_GAP)
    parser.add_argument("--padding", type=float, default=SPEECH_PADDING)
    args = parser.parse_args()

    if not os.path.exists(args.input):
        print(f"Arquivo não encontrado: {args.input}")
        sys.exit(1)

    success = remover_silencio(
        args.input, args.output,
        method=args.method,
        threshold_db=args.threshold,
        min_duration=args.min_silence,
        padding=args.padding,
    )
    sys.exit(0 if success else 1)
