import os
import auto_caption


def test_processar_legenda_only_generate(tmp_path, monkeypatch):
    # Preparar arquivo dummy em upload/
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    upload_dir = os.path.join(repo_root, 'upload')
    os.makedirs(upload_dir, exist_ok=True)

    video_path = os.path.join(upload_dir, 'dummy_video.mp4')
    with open(video_path, 'wb') as f:
        f.write(b"\x00")

    # Monkeypatch da transcrição para não carregar modelos pesados
    def fake_transcribe(vpath, model_name='small', language='pt'):
        return [
            {"start": 0.0, "end": 1.0, "text": "olá", "words": [{"word": "olá", "start": 0.0, "end": 1.0}]}
        ]

    monkeypatch.setattr(auto_caption, 'transcrever', fake_transcribe)

    # Monkeypatch do gerador ASS para simular a criação do arquivo
    def fake_gerar_ass(segments, ass_path, *args, **kwargs):
        with open(ass_path, 'w', encoding='utf-8') as f:
            f.write('[Script Info]\n')

    monkeypatch.setattr(auto_caption, 'gerar_ass_capcut', fake_gerar_ass)

    out_path = os.path.join(upload_dir, 'dummy_out.mp4')
    ass_path = None
    try:
        ass_path = auto_caption.processar_legenda_completo(video_path, out_path, only_generate=True)
        assert os.path.exists(ass_path)
    finally:
        try:
            os.remove(video_path)
        except OSError:
            pass
        if ass_path and os.path.exists(ass_path):
            try:
                os.remove(ass_path)
            except OSError:
                pass
