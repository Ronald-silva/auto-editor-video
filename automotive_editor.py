#!/usr/bin/env python
"""
automotive_editor.py
Pipeline de edição automática para Medeiros Veículos.
Suporta 3 templates: showcase, entrega_chaves, chegada_veiculos.
Sem dependências externas além do FFmpeg.
"""

import os
import subprocess
import shutil
import tempfile
import glob as _glob
from typing import Callable, Optional


def _find_ffmpeg() -> str:
    """
    Localiza o executável ffmpeg.
    Tenta: PATH → WinGet install → variável de ambiente FFMPEG_PATH.
    """
    # 1) PATH normal
    found = shutil.which("ffmpeg")
    if found:
        return found
    # 2) Instalação típica do WinGet (Gyan.FFmpeg) em %LOCALAPPDATA%
    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        pattern = os.path.join(
            local_app, "Microsoft", "WinGet", "Packages",
            "Gyan.FFmpeg_*", "ffmpeg-*", "bin", "ffmpeg.exe"
        )
        matches = _glob.glob(pattern)
        if matches:
            return matches[0]
    # 3) Variável de ambiente manual (fallback)
    env = os.environ.get("FFMPEG_PATH", "")
    if env:
        return env
    # 4) Falha amigável
    raise FileNotFoundError(
        "ffmpeg não encontrado. Instale via 'winget install Gyan.FFmpeg' "
        "ou adicione o binário ao PATH e reinicie o terminal."
    )


FFMPEG_BIN = _find_ffmpeg()

# ==================== BRANDING CONSTANTS ====================
BRAND_NAME    = "MEDEIROS VEICULOS"
BRAND_TAGLINE = "VEICULOS DE CONFIANCA"
BRAND_WA      = "(85) 98885-2900"    # WhatsApp principal da loja
BRAND_IG      = "@medeirosveiculos"
BRAND_IA_NAME = "IA Camila"          # Agente de IA da loja
BRAND_IA_WA   = "+55 85 92002-1150"  # WhatsApp da agente Camila

# Caminho da logo (pasta images/ na raiz do projeto)
_PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH     = os.path.join(_PROJECT_ROOT, "images", "logo.png")

TARGET_W = 1080
TARGET_H = 1920


# ==================== TEMPLATES ====================
# Cada template define o comportamento completo do pipeline.

TEMPLATES = {
    "showcase": {
        "label":         "Showcase / Oferta",
        "grade":         "teal_orange",
        "bg_color":      "black",
        "intro_title":   "MEDEIROS VEICULOS",
        "intro_tagline": "VEICULOS DE CONFIANCA",
        "outro_cta":     "Vem fazer um test drive!",
        "outro_cta_color": "0xFFD700",       # dourado
        "wa_cta":        "CHAMA NO ZAP!",
        "suffix":        "_showcase",
    },
    "entrega": {
        "label":         "Entrega de Chaves",
        "grade":         "golden",
        "bg_color":      "0x1a1005",          # quase-preto quente
        "intro_title":   "MAIS UMA ENTREGA!",
        "intro_tagline": "MEDEIROS VEICULOS",
        "outro_cta":     "Voce e o proximo!",
        "outro_cta_color": "0xFFD700",
        "wa_cta":        "QUERO O MEU AGORA!",
        "suffix":        "_entrega",
    },
    "chegada": {
        "label":         "Chegada de Veiculos",
        "grade":         "high_contrast",
        "bg_color":      "0x000000",          # preto absoluto
        "intro_title":   "CHEGOU!",
        "intro_tagline": "NOVOS VEICULOS",
        "outro_cta":     "Estoque limitado!",
        "outro_cta_color": "0xFF3B30",        # vermelho urgência
        "wa_cta":        "GARANTA O SEU!",
        "suffix":        "_chegada",
    },
}


# ==================== COLOR GRADES ====================

def _get_grade_filter(style: str) -> str:
    """
    Retorna a string de filtro FFmpeg para o color grade solicitado.

    Estilos disponíveis:
      teal_orange   — Cinemático padrão: sombras teal, realces laranja.
                      Ideal para showcase / walkaround.
      golden        — Quente e emocional: lift âmbar em todo range.
                      Ideal para entregas de chaves.
      high_contrast — Dramático e energético: negros profundos, alta saturação.
                      Ideal para chegada de veículos novos.
    """
    grades = {
        "teal_orange": (
            "curves="
            "r='0/0 0.1/0.13 0.5/0.52 0.85/0.88 1/1':"
            "g='0/0 0.1/0.09 0.5/0.50 0.9/0.90 1/1':"
            "b='0/0 0.1/0.14 0.5/0.48 0.85/0.80 1/0.95',"
            "eq=saturation=1.25:contrast=1.18:brightness=0.01,"
            "vignette=PI/4"
        ),
        "golden": (
            # Red e Green elevados (quente), Blue fortemente reduzido
            "curves="
            "r='0/0.059 0.1/0.18 0.5/0.56 0.85/0.90 1/1':"
            "g='0/0.020 0.1/0.11 0.5/0.52 0.9/0.90 1/1':"
            "b='0/0     0.1/0.06 0.5/0.42 0.85/0.74 1/0.88',"
            "eq=saturation=1.15:contrast=1.08:brightness=0.04,"
            "vignette=PI/5"
        ),
        "high_contrast": (
            # Negros profundos, realces brilhantes, teal nas sombras
            "curves="
            "r='0/0 0.1/0.04 0.5/0.56 0.85/0.93 1/1':"
            "g='0/0 0.1/0.03 0.5/0.50 0.9/0.87 1/1':"
            "b='0/0 0.1/0.12 0.5/0.44 0.85/0.76 1/0.90',"
            "eq=saturation=1.40:contrast=1.32:brightness=-0.03,"
            "vignette=PI/4"
        ),
    }
    return grades.get(style, grades["teal_orange"])


# ==================== UTILITIES ====================

def _run_ffmpeg(cmd: list, step_name: str) -> subprocess.CompletedProcess:
    """Executa um comando FFmpeg. Lança RuntimeError com stderr em caso de falha."""
    # Garante que o primeiro elemento aponta para o binário correto
    if cmd and cmd[0] in ("ffmpeg", "ffprobe"):
        bin_dir = os.path.dirname(FFMPEG_BIN)
        cmd = [os.path.join(bin_dir, cmd[0])] + cmd[1:]
    try:
        result = subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            encoding="utf-8",
            errors="replace"
        )
        return result
    except subprocess.CalledProcessError as e:
        stderr_tail = "\n".join(e.stderr.splitlines()[-15:])
        raise RuntimeError(f"[{step_name}] FFmpeg falhou:\n{stderr_tail}")


def get_video_duration(video_path: str) -> float:
    """Retorna a duração do vídeo em segundos via ffprobe."""
    bin_dir = os.path.dirname(FFMPEG_BIN)
    cmd = [
        os.path.join(bin_dir, "ffprobe"), "-v", "error",
        "-show_entries", "format=duration",
        "-of", "csv=p=0",
        video_path
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace")
        return float(result.stdout.strip())
    except Exception:
        return 0.0


def _add_silent_audio(input_path: str, output_path: str, duration: float) -> bool:
    """
    Adiciona trilha de áudio silenciosa a um vídeo sem áudio.
    Necessário para que todos os segmentos tenham stream de áudio antes do concat.
    """
    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-f", "lavfi",
        "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest",
        output_path
    ]
    try:
        _run_ffmpeg(cmd, "_add_silent_audio")
        return True
    except RuntimeError as e:
        print(f"[_add_silent_audio] {e}")
        return False


# ==================== COLOR GRADE (standalone) ====================

def apply_color_grade(
    input_path: str,
    output_path: str,
    grade_style: str = "teal_orange",
    log_fn: Optional[Callable] = None
) -> bool:
    """
    Aplica color grade ao vídeo sem alterar proporção.
    Útil para uso isolado fora do pipeline completo.
    """
    def _log(msg, level="info"):
        if log_fn:
            log_fn(msg, level)

    vf = _get_grade_filter(grade_style)
    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-vf", vf,
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-c:a", "copy",
        output_path
    ]
    try:
        _run_ffmpeg(cmd, "apply_color_grade")
        _log(f"Color grade '{grade_style}' aplicado.", "success")
        return True
    except RuntimeError as e:
        _log(str(e), "error")
        return False


# ==================== 9:16 VERTICAL CONVERSION ====================

def apply_vertical_conversion(
    input_path: str,
    output_path: str,
    overlay_scale: float = 0.95,
    grade_style: str = "teal_orange",
    log_fn: Optional[Callable] = None
) -> bool:
    """
    Converte qualquer proporção para 9:16 (1080x1920) usando blur background.
    Combina color grade no MESMO passo FFmpeg (eficiência máxima).

    overlay_scale: proporção da largura do vídeo principal sobre 1080px.
    grade_style:   'teal_orange' | 'golden' | 'high_contrast'
    """
    def _log(msg, level="info"):
        if log_fn:
            log_fn(msg, level)

    # Garante overlay_w par (exigência do libx264)
    overlay_w = int(TARGET_W * overlay_scale)
    if overlay_w % 2 != 0:
        overlay_w -= 1

    # Grade escolhido por template, com vírgula final para encadear o scale
    grade = _get_grade_filter(grade_style) + ","

    filter_complex = (
        "[0:v]split=2[bg_raw][fg_raw];"

        # Background: escala para preencher 1080x1920, crop, blur, escurece
        f"[bg_raw]scale={TARGET_W}:{TARGET_H}:force_original_aspect_ratio=increase,"
        f"crop={TARGET_W}:{TARGET_H},"
        "boxblur=20:5,"
        "eq=brightness=-0.08[bg];"

        # Foreground: aplica grade + escala
        f"[fg_raw]{grade}"
        f"scale={overlay_w}:-2[fg];"

        # Sobrepõe centralizado
        "[bg][fg]overlay=(W-w)/2:(H-h)/2[out]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-filter_complex", filter_complex,
        "-map", "[out]",
        "-map", "0:a?",
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-c:a", "aac", "-b:a", "192k",
        output_path
    ]
    try:
        _run_ffmpeg(cmd, "apply_vertical_conversion")
        _log(f"Conversão 9:16 ({grade_style}) concluída.", "success")
        return True
    except RuntimeError as e:
        _log(str(e), "error")
        return False


# ==================== SPEED RAMP ====================

def apply_speed_ramp(
    input_path: str,
    output_path: str,
    slow_duration: float = 3.0,
    slow_factor: float = 0.5,
    log_fn: Optional[Callable] = None
) -> bool:
    """
    Aplica speed ramp: primeiros slow_duration segundos em câmera lenta,
    depois velocidade normal. Áudio corrigido com atempo.
    """
    def _log(msg, level="info"):
        if log_fn:
            log_fn(msg, level)

    slow_factor = max(0.5, min(2.0, slow_factor))

    filter_complex = (
        f"[0:v]trim=start=0:end={slow_duration},setpts=PTS/{slow_factor}[v_slow];"
        f"[0:v]trim=start={slow_duration},setpts=PTS-STARTPTS[v_fast];"
        "[v_slow][v_fast]concat=n=2:v=1:a=0[outv];"
        f"[0:a]atrim=start=0:end={slow_duration},asetpts=PTS-STARTPTS,atempo={slow_factor}[a_slow];"
        f"[0:a]atrim=start={slow_duration},asetpts=PTS-STARTPTS[a_fast];"
        "[a_slow][a_fast]concat=n=2:v=0:a=1[outa]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-filter_complex", filter_complex,
        "-map", "[outv]", "-map", "[outa]",
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-c:a", "aac", "-b:a", "192k",
        output_path
    ]
    try:
        _run_ffmpeg(cmd, "apply_speed_ramp")
        _log("Speed ramp aplicado.", "success")
        return True
    except RuntimeError as e:
        _log(str(e), "error")
        return False


# ==================== INTRO GENERATION ====================

def generate_intro(
    output_path: str,
    duration: float = 3.5,
    title: str = BRAND_NAME,
    tagline: str = BRAND_TAGLINE,
    bg_color: str = "black",
    width: int = TARGET_W,
    height: int = TARGET_H,
    log_fn: Optional[Callable] = None
) -> bool:
    """
    Gera intro brandizado usando apenas FFmpeg lavfi.

    - Fundo: bg_color (preto para showcase, quente para entrega, etc.)
    - Linha laranja animada deslizando da esquerda
    - Título grande em branco com fade in
    - Tagline em dourado com fade in
    - Fade out nos últimos 0.5s

    Saída: MP4 sem áudio (adicionado pelo orquestrador).
    """
    def _log(msg, level="info"):
        if log_fn:
            log_fn(msg, level)

    fade_out_start = duration - 0.5

    def alpha(fi_s, fi_e):
        ri = fi_e - fi_s
        return (
            f"if(lt(t,{fi_s}),0,"
            f"if(lt(t,{fi_e}),(t-{fi_s})/{ri},"
            f"if(lt(t,{fade_out_start}),1,"
            f"max(0,1-(t-{fade_out_start})/0.5))))"
        )

    line_x_final = width // 2 - 110

    vf = (
        f"drawbox="
        f"x='if(lt(t,0.3),-220,if(lt(t,0.8),-220+((t-0.3)/0.5)*{line_x_final+220},{line_x_final}))':"
        f"y='ih*0.42-3':w=220:h=6:color=0xFF8C00@1.0:t=fill,"

        f"drawtext=text='{title}':"
        f"fontsize=72:fontcolor=white@1.0:"
        f"x=(w-text_w)/2:y=h*0.46:"
        f"alpha='{alpha(0.5, 1.2)}',"

        f"drawtext=text='{tagline}':"
        f"fontsize=36:fontcolor=0xFFD700@1.0:"
        f"x=(w-text_w)/2:y=h*0.54:"
        f"alpha='{alpha(0.9, 1.5)}'"
    )

    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", f"color=c={bg_color}:s={width}x{height}:r=30:d={duration}",
        "-vf", vf,
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-an",
        output_path
    ]
    try:
        _run_ffmpeg(cmd, "generate_intro")
        _log("Intro gerado.", "success")
        return True
    except RuntimeError as e:
        _log(str(e), "error")
        return False


# ==================== OUTRO GENERATION ====================

def generate_outro(
    output_path: str,
    duration: float = 5.5,
    brand_name: str = BRAND_NAME,
    cta: str = "Venha nos Visitar!",
    cta_color: str = "0xFFD700",
    wa_cta: str = "CHAMA NO ZAP!",
    whatsapp: str = BRAND_WA,
    ia_name: str = BRAND_IA_NAME,
    ia_whatsapp: str = BRAND_IA_WA,
    instagram: str = BRAND_IG,
    logo_path: str = LOGO_PATH,
    bg_color: str = "0x111111",
    width: int = TARGET_W,
    height: int = TARGET_H,
    log_fn: Optional[Callable] = None
) -> bool:
    """
    Gera outro profissional com logo real da Medeiros Veículos.

    Layout (de cima para baixo):
      [LOGO — 380px, fundo removido via colorkey, y=8%]
      ─────────── linha laranja ───────────  y=36%
         MEDEIROS VEICULOS (branco)          y=40%
         [CTA do template]  (cta_color)      y=50%
      ─────────── linha laranja ───────────  y=60%
         CHAMA NO ZAP!  (verde WhatsApp)     y=64%
         (85) 98885-2900  (branco, grande)   y=70%
         IA Camila: +55 85...  (cinza claro) y=77%
         @medeirosveiculos (laranja)          y=83%

    Logo com fundo branco removido via FFmpeg colorkey.
    Se logo_path não existir, gera sem logo (fallback gracioso).
    """
    def _log(msg, level="info"):
        if log_fn:
            log_fn(msg, level)

    fade_out_start = duration - 0.8

    def alpha(fi_s, fi_e):
        ri = fi_e - fi_s
        return (
            f"if(lt(t,{fi_s}),0,"
            f"if(lt(t,{fi_e}),(t-{fi_s})/{ri},"
            f"if(lt(t,{fade_out_start}),1,"
            f"max(0,1-(t-{fade_out_start})/0.8))))"
        )

    line_w = 240
    line_x = (width - line_w) // 2

    has_logo = logo_path and os.path.exists(logo_path)

    # Cadeia de texto/boxes (igual para ambos os modos — com/sem logo)
    text_chain = (
        # Linha divisória superior
        f"drawbox=x={line_x}:y='ih*0.36':w={line_w}:h=5:color=0xFF8C00@0.9:t=fill,"

        # Brand name
        f"drawtext=text='{brand_name}':"
        f"fontsize=60:fontcolor=white@1.0:"
        f"x=(w-text_w)/2:y=h*0.40:"
        f"alpha='{alpha(0.3, 1.0)}',"

        # CTA principal (varia por template)
        f"drawtext=text='{cta}':"
        f"fontsize=44:fontcolor={cta_color}@1.0:"
        f"x=(w-text_w)/2:y=h*0.50:"
        f"alpha='{alpha(0.6, 1.3)}',"

        # Linha divisória inferior
        f"drawbox=x={line_x}:y='ih*0.60':w={line_w}:h=5:color=0xFF8C00@0.9:t=fill,"

        # "CHAMA NO ZAP!" — verde WhatsApp
        f"drawtext=text='{wa_cta}':"
        f"fontsize=36:fontcolor=0x25D366@1.0:"
        f"x=(w-text_w)/2:y=h*0.64:"
        f"alpha='{alpha(0.9, 1.5)}',"

        # Número principal da loja (grande, destaque)
        f"drawtext=text='{whatsapp}':"
        f"fontsize=44:fontcolor=white@1.0:"
        f"x=(w-text_w)/2:y=h*0.70:"
        f"alpha='{alpha(1.1, 1.7)}',"

        # Agente IA Camila (destaque especial — diferenciador de mercado)
        f"drawtext=text='{ia_name}\\: {ia_whatsapp}':"
        f"fontsize=30:fontcolor=0xADD8E6@1.0:"      # azul claro
        f"x=(w-text_w)/2:y=h*0.77:"
        f"alpha='{alpha(1.3, 1.9)}',"

        # Instagram
        f"drawtext=text='{instagram}':"
        f"fontsize=30:fontcolor=0xFF8C00@1.0:"
        f"x=(w-text_w)/2:y=h*0.83:"
        f"alpha='{alpha(1.5, 2.1)}'"
    )

    if has_logo:
        # Com logo: usa filter_complex para overlay
        # Logo: remove fundo branco via colorkey, escala para 380px
        logo_safe = logo_path.replace("\\", "/")
        filter_complex = (
            # Processa logo: escala + remove fundo branco
            "[1:v]scale=380:-1,"
            "colorkey=color=white:similarity=0.35:blend=0.12[logo];"

            # Aplica textos e boxes no background
            f"[0:v]{text_chain}[base];"

            # Sobrepõe logo centralizada no topo (y=8%)
            "[base][logo]overlay=(W-w)/2:H*0.08[out]"
        )
        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi",
            "-i", f"color=c={bg_color}:s={width}x{height}:r=30:d={duration}",
            "-i", logo_safe,
            "-filter_complex", filter_complex,
            "-map", "[out]",
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-an",
            output_path
        ]
    else:
        # Sem logo: fallback com drawtext simples (como antes)
        _log("Aviso: logo não encontrada em images/logo.png — gerando sem logo.", "warning")
        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi",
            "-i", f"color=c={bg_color}:s={width}x{height}:r=30:d={duration}",
            "-vf", text_chain,
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-an",
            output_path
        ]

    try:
        _run_ffmpeg(cmd, "generate_outro")
        _log(f"Outro gerado {'com logo' if has_logo else 'sem logo (fallback)'}.", "success")
        return True
    except RuntimeError as e:
        _log(str(e), "error")
        return False


# ==================== CONCATENATION ====================

def concatenate_clips(
    clip_paths: list,
    output_path: str,
    log_fn: Optional[Callable] = None
) -> bool:
    """
    Concatena clipes com transição crossfade suave entre eles.
    Todos os clipes devem ter resolução 1080x1920 e framerate 30fps.
    """
    def _log(msg, level="info"):
        if log_fn:
            log_fn(msg, level)

    n = len(clip_paths)
    if n == 0:
        return False
    if n == 1:
        shutil.copy(clip_paths[0], output_path)
        return True

    FADE = 0.5  # duração do crossfade em segundos

    try:
        durations = [get_video_duration(c) for c in clip_paths]

        # Monta inputs
        inputs_args = []
        for c in clip_paths:
            inputs_args += ["-i", c]

        # Normaliza fps e timebase (xfade exige timebases idênticas)
        fc_norm = []
        for i in range(n):
            fc_norm.append(f"[{i}:v]fps=fps=30,settb=1/30[nv{i}]")
            fc_norm.append(f"[{i}:a]aresample=44100,asetpts=PTS-STARTPTS[na{i}]")

        # Constrói filter_complex com xfade encadeado sobre streams normalizados
        fc_v, fc_a = [], []
        prev_v, prev_a = "nv0", "na0"
        cumulative = 0.0

        for i in range(1, n):
            offset = max(cumulative + durations[i - 1] - FADE, 0.05)
            tag_v = f"v{i}" if i < n - 1 else "vout"
            tag_a = f"a{i}" if i < n - 1 else "aout"
            fc_v.append(
                f"[{prev_v}][nv{i}]xfade=transition=fade:duration={FADE}:offset={offset:.3f}[{tag_v}]"
            )
            fc_a.append(
                f"[{prev_a}][na{i}]acrossfade=d={FADE}:c1=tri:c2=tri[{tag_a}]"
            )
            prev_v, prev_a = tag_v, tag_a
            cumulative = offset

        fc = ";".join(fc_norm + fc_v + fc_a)

        cmd = [
            "ffmpeg", "-y",
        ] + inputs_args + [
            "-filter_complex", fc,
            "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "aac", "-b:a", "192k",
            output_path,
        ]
        _run_ffmpeg(cmd, "concatenate_clips")
        _log("Concatenação concluída.", "success")
        return True
    except RuntimeError as e:
        _log(str(e), "error")
        return False


# ==================== MÚSICA DE FUNDO ====================

MUSIC_DIR = os.path.join(_PROJECT_ROOT, "music")


def _find_music(template_name: str) -> Optional[str]:
    """
    Procura faixa de música na pasta music/.
    Busca por: <template>.mp3 → default.mp3 → qualquer .mp3 na pasta.
    """
    if not os.path.isdir(MUSIC_DIR):
        return None
    candidates = [
        f"{template_name}.mp3", f"{template_name}.m4a", f"{template_name}.aac",
        "default.mp3", "default.m4a", "default.aac",
    ]
    for name in candidates:
        p = os.path.join(MUSIC_DIR, name)
        if os.path.exists(p):
            return p
    # Qualquer arquivo de áudio na pasta
    for f in sorted(os.listdir(MUSIC_DIR)):
        if f.lower().endswith((".mp3", ".m4a", ".aac", ".wav", ".ogg")):
            return os.path.join(MUSIC_DIR, f)
    return None


def _mix_music(
    video_path: str,
    music_path: str,
    output_path: str,
    volume: float = 0.12,
    log_fn: Optional[Callable] = None,
) -> bool:
    """
    Mistura música de fundo ao vídeo em baixo volume (volume=0.12 = 12%).
    A música faz loop se necessário e é cortada na duração do vídeo.
    """
    def _log(msg, level="info"):
        if log_fn:
            log_fn(msg, level)

    try:
        dur = get_video_duration(video_path)
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-stream_loop", "-1", "-i", music_path,
            "-filter_complex",
            (
                f"[1:a]volume={volume},atrim=duration={dur:.3f},asetpts=PTS-STARTPTS[music];"
                "[0:a][music]amix=inputs=2:duration=first:dropout_transition=3[aout]"
            ),
            "-map", "0:v",
            "-map", "[aout]",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k",
            output_path,
        ]
        _run_ffmpeg(cmd, "_mix_music")
        _log("Música de fundo mixada.", "success")
        return True
    except RuntimeError as e:
        _log(f"Aviso: mixagem de música falhou ({e}) — sem música.", "warning")
        return False


# ==================== KEN BURNS PAN ====================

def _apply_ken_burns(
    input_path: str,
    output_path: str,
    log_fn: Optional[Callable] = None,
) -> bool:
    """
    Aplica efeito Ken Burns lite: leve pan horizontal lento (esquerda→direita).
    Escala o vídeo para 106% e anima a posição de crop ao longo da duração.
    Rende rápido (sem zoompan), dá sensação de câmera em movimento.
    """
    def _log(msg, level="info"):
        if log_fn:
            log_fn(msg, level)

    try:
        dur = get_video_duration(input_path)
        # 6% extra em cada dimensão (1080*1.06≈1145, 1920*1.06≈2035)
        extra_w, extra_h = 65, 115
        vf = (
            f"scale={TARGET_W + extra_w}:{TARGET_H + extra_h},"
            f"crop={TARGET_W}:{TARGET_H}"
            f":x='{extra_w}*min(t/{dur:.3f},1)'"
            f":y='{extra_h // 2}'"
        )
        cmd = [
            "ffmpeg", "-y", "-i", input_path,
            "-vf", vf,
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "copy",
            output_path,
        ]
        _run_ffmpeg(cmd, "_apply_ken_burns")
        _log("Ken Burns pan aplicado.", "success")
        return True
    except RuntimeError as e:
        _log(f"Aviso: Ken Burns falhou ({e}) — usando vídeo sem pan.", "warning")
        shutil.copy(input_path, output_path)
        return True


# ==================== PIPELINE ORCHESTRATOR ====================

def run_automotive_pipeline(
    input_path: str,
    output_path: str,
    # Template
    template: str = "showcase",
    # Feature toggles
    apply_silence_removal: bool = True,
    apply_speed_ramp_flag: bool = False,
    # Speed ramp params
    slow_duration: float = 3.0,
    slow_factor: float = 0.5,
    # 9:16 overlay scale
    overlay_scale: float = 0.95,
    # Branding overrides (usa defaults do template se vazio)
    whatsapp: str = "",
    instagram: str = "",
    # Callbacks injetados pelo web_app.py
    log_fn: Optional[Callable] = None,
    progress_fn: Optional[Callable] = None,
) -> bool:
    """
    Orquestrador completo do pipeline automotivo Medeiros Veículos.

    Templates disponíveis: 'showcase', 'entrega', 'chegada'

    Etapas:
      1. [Opcional] Remoção de silêncio
      2. [Opcional] Speed ramp
      3. Color grade + conversão 9:16 (grade varia por template)
      4. Gerar intro (título/tagline variam por template)
      5. Gerar outro (CTA e WhatsApp em destaque)
      6. Adicionar áudio silencioso ao intro/outro
      7. Concatenar: intro + vídeo + outro

    Progresso de 0.0 a 1.0 via progress_fn.
    """
    def _log(msg, level="info"):
        if log_fn:
            log_fn(msg, level)
        print(f"[automotive_editor] {msg}")

    def _progress(text, value):
        if progress_fn:
            progress_fn(text, value)

    # Carrega configurações do template
    tpl = TEMPLATES.get(template, TEMPLATES["showcase"])
    grade_style    = tpl["grade"]
    bg_color       = tpl["bg_color"]
    intro_title    = tpl["intro_title"]
    intro_tagline  = tpl["intro_tagline"]
    outro_cta      = tpl["outro_cta"]
    outro_cta_color = tpl["outro_cta_color"]
    wa_cta         = tpl["wa_cta"]

    wa_number  = whatsapp  if whatsapp  else BRAND_WA
    ig_handle  = instagram if instagram else BRAND_IG

    _log(f"Template: {tpl['label']} | Grade: {grade_style}", "info")

    tmp_dir = tempfile.mkdtemp(prefix="medeiros_auto_")

    try:
        current_video = input_path

        # ── ETAPA 1: Remoção de silêncio ────────────────────────────────────
        if apply_silence_removal:
            _log("Etapa 1/7: Removendo silêncio...", "info")
            _progress("Removendo silêncio...", 0.05)
            from remove_silence import remover_silencio
            step1_out = os.path.join(tmp_dir, "step1_cut.mp4")
            ok = remover_silencio(current_video, step1_out, method="speech")
            if ok and os.path.exists(step1_out):
                current_video = step1_out
                _log("Silêncio removido.", "success")
            else:
                _log("Aviso: remoção de silêncio falhou — usando vídeo original.", "warning")
        else:
            _log("Etapa 1/7: Silêncio (desabilitado).", "info")

        _progress("Etapa 2/7...", 0.10)

        # ── ETAPA 2: Speed ramp ──────────────────────────────────────────────
        if apply_speed_ramp_flag:
            _log("Etapa 2/7: Aplicando speed ramp...", "info")
            _progress("Aplicando speed ramp...", 0.15)
            step2_out = os.path.join(tmp_dir, "step2_ramp.mp4")
            if not apply_speed_ramp(current_video, step2_out, slow_duration, slow_factor, _log):
                raise RuntimeError("Speed ramp falhou.")
            current_video = step2_out
        else:
            _log("Etapa 2/7: Speed ramp (desabilitado).", "info")

        # ── ETAPA 3: Color grade + 9:16 ─────────────────────────────────────
        _log(f"Etapa 3/7: Convertendo para 9:16 com grade '{grade_style}'...", "info")
        _progress("Convertendo para 9:16...", 0.22)
        step3_out = os.path.join(tmp_dir, "step3_vertical.mp4")
        if not apply_vertical_conversion(current_video, step3_out, overlay_scale, grade_style, _log):
            raise RuntimeError("Conversão 9:16 falhou.")
        current_video = step3_out

        # ── ETAPA 3b: Ken Burns pan ──────────────────────────────────────────
        _log("Etapa 3b/7: Aplicando movimento de câmera (Ken Burns)...", "info")
        _progress("Aplicando movimento de câmera...", 0.38)
        step3b_out = os.path.join(tmp_dir, "step3b_kenburns.mp4")
        _apply_ken_burns(current_video, step3b_out, _log)
        current_video = step3b_out

        # ── ETAPA 4: Gerar intro ─────────────────────────────────────────────
        _log("Etapa 4/7: Gerando intro...", "info")
        _progress("Gerando intro...", 0.45)
        intro_raw  = os.path.join(tmp_dir, "intro_raw.mp4")
        intro_path = os.path.join(tmp_dir, "intro.mp4")
        if not generate_intro(intro_raw, 3.5, intro_title, intro_tagline, bg_color, TARGET_W, TARGET_H, _log):
            raise RuntimeError("Geração de intro falhou.")
        if not _add_silent_audio(intro_raw, intro_path, 3.5):
            raise RuntimeError("Áudio silencioso no intro falhou.")

        # ── ETAPA 5: Gerar outro ─────────────────────────────────────────────
        _log("Etapa 5/7: Gerando outro com WhatsApp em destaque...", "info")
        _progress("Gerando outro...", 0.58)
        outro_raw  = os.path.join(tmp_dir, "outro_raw.mp4")
        outro_path = os.path.join(tmp_dir, "outro.mp4")
        if not generate_outro(
            outro_raw, 5.5,
            brand_name=BRAND_NAME,
            cta=outro_cta,
            cta_color=outro_cta_color,
            wa_cta=wa_cta,
            whatsapp=wa_number,
            ia_name=BRAND_IA_NAME,
            ia_whatsapp=BRAND_IA_WA,
            instagram=ig_handle,
            logo_path=LOGO_PATH,
            bg_color="0x111111",
            width=TARGET_W, height=TARGET_H,
            log_fn=_log
        ):
            raise RuntimeError("Geração de outro falhou.")
        if not _add_silent_audio(outro_raw, outro_path, 5.5):
            raise RuntimeError("Áudio silencioso no outro falhou.")

        # ── ETAPA 6: Concatenar com transições crossfade ─────────────────────
        _log("Etapa 6/7: Concatenando com transições suaves...", "info")
        _progress("Concatenando clipes...", 0.72)
        concat_out = os.path.join(tmp_dir, "step6_concat.mp4")
        if not concatenate_clips([intro_path, current_video, outro_path], concat_out, _log):
            raise RuntimeError("Concatenação falhou.")

        # ── ETAPA 7: Música de fundo ─────────────────────────────────────────
        music_path = _find_music(template)
        if music_path:
            _log(f"Etapa 7/7: Mixando musica de fundo ({os.path.basename(music_path)})...", "info")
            _progress("Mixando musica de fundo...", 0.88)
            if not _mix_music(concat_out, music_path, output_path, volume=0.12, log_fn=_log):
                shutil.copy(concat_out, output_path)
        else:
            _log("Etapa 7/7: Musica de fundo nao encontrada (pasta music/ vazia) — sem musica.", "info")
            shutil.copy(concat_out, output_path)

        _log(f"Pipeline '{tpl['label']}' concluido com sucesso!", "success")
        _progress("Concluido!", 1.0)
        return True

    except Exception as e:
        _log(f"Erro no pipeline: {str(e)}", "error")
        raise

    finally:
        try:
            shutil.rmtree(tmp_dir, ignore_errors=True)
        except Exception:
            pass
