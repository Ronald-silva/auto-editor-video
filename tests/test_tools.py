import os
from agent.tools import list_videos


def test_list_videos_creates_and_finds_file(tmp_path):
    # Garantir que a pasta upload exista
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    upload_dir = os.path.join(repo_root, 'upload')
    os.makedirs(upload_dir, exist_ok=True)

    test_file = os.path.join(upload_dir, 'tmp_test_video.mp4')
    with open(test_file, 'wb') as f:
        f.write(b"\x00")

    try:
        videos = list_videos()
        assert isinstance(videos, list)
        # Deve encontrar o arquivo recém-criado
        assert any('tmp_test_video.mp4' in v for v in videos)
    finally:
        try:
            os.remove(test_file)
        except OSError:
            pass
