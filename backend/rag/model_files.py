"""Downloads the embedding model at a fixed revision, so every build uses the same files.

Run it with: python -m backend.rag.model_files <directory>
It does nothing when the directory already holds this revision.
"""

import sys
from pathlib import Path

MODEL_NAME = "intfloat/multilingual-e5-small"
MODEL_REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
MODEL_FILE = "onnx/model.onnx"
EMBEDDING_DIMENSIONS = 384
FILES = [
    MODEL_FILE,
    "config.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
]


def download(directory: Path) -> None:
    marker = directory / "REVISION"
    complete = all((directory / name).is_file() for name in FILES)
    if complete and marker.is_file() and marker.read_text() == MODEL_REVISION:
        return

    from huggingface_hub import snapshot_download

    snapshot_download(
        MODEL_NAME, revision=MODEL_REVISION, local_dir=directory, allow_patterns=FILES
    )
    missing = [name for name in FILES if not (directory / name).is_file()]
    if missing:
        raise RuntimeError(f"embedding model files missing after download: {missing}")
    marker.write_text(MODEL_REVISION)


if __name__ == "__main__":
    download(Path(sys.argv[1]))
