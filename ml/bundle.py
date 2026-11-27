"""Ship built artifacts through Postgres.

Free container hosts (e.g. Render's free tier) wipe local files on every restart, so the
API can't keep `data/artifacts` on disk. Instead:

  CI / your machine:  skillmatch build && skillmatch publish-artifacts
  API on startup:     skillmatch pull-artifacts   (PULL_ARTIFACTS_ON_START=true)

Artifacts are pickled with the library versions of the image that built them, so build
and serve from the same image (requirements.lock keeps them identical).
"""

from __future__ import annotations

import io
import json
import shutil
import tarfile
import tempfile
from pathlib import Path
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from core.config import get_settings
from core.logging import get_logger
from core.models import ArtifactBundle

log = get_logger(__name__)
KEEP_BUNDLES = 2
BUNDLE_ID_FILE = "bundle_id.txt"
# Never shipped: evaluation results come from docs/evaluation.json in the repo.
EXCLUDE = {"evaluation.json"}


def publish(session: Session, artifacts_dir: Path | None = None) -> dict[str, Any]:
    src = artifacts_dir or get_settings().artifacts_dir
    manifest_path = src / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"No artifacts at {src}. Run `skillmatch build` first.")
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for f in sorted(src.iterdir()):
            if f.is_file() and f.name not in EXCLUDE:
                tar.add(f, arcname=f.name)
    data = buf.getvalue()
    manifest = json.loads(manifest_path.read_text())
    session.add(ArtifactBundle(manifest=manifest, size_bytes=len(data), data=data))
    session.flush()
    keep = [
        b
        for (b,) in session.execute(
            select(ArtifactBundle.id).order_by(ArtifactBundle.id.desc()).limit(KEEP_BUNDLES)
        )
    ]
    session.execute(delete(ArtifactBundle).where(ArtifactBundle.id.not_in(keep)))
    log.info("Published artifact bundle (%.1f MB)", len(data) / 1e6)
    return {"size_bytes": len(data), **manifest}


def pull(session: Session, artifacts_dir: Path | None = None) -> dict[str, Any] | None:
    dest = artifacts_dir or get_settings().artifacts_dir
    row = session.scalar(select(ArtifactBundle).order_by(ArtifactBundle.id.desc()).limit(1))
    if row is None:
        log.warning("No artifact bundle in the database yet")
        return None
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(dir=dest.parent, prefix=".artifacts-"))
    with tarfile.open(fileobj=io.BytesIO(row.data), mode="r:gz") as tar:
        for member in tar.getmembers():
            # Flat files only: refuse anything that could escape the target directory.
            if not member.isfile() or "/" in member.name or member.name.startswith("."):
                raise ValueError(f"Unexpected entry in artifact bundle: {member.name}")
        tar.extractall(tmp, filter="data")  # members validated above, plus safe filter
    (tmp / BUNDLE_ID_FILE).write_text(str(row.id))
    if dest.exists():
        shutil.rmtree(dest)
    tmp.rename(dest)
    log.info("Pulled artifact bundle #%s (%.1f MB)", row.id, row.size_bytes / 1e6)
    return row.manifest


def latest_bundle_id(session: Session) -> int | None:
    return session.scalar(select(ArtifactBundle.id).order_by(ArtifactBundle.id.desc()).limit(1))


def local_bundle_id(artifacts_dir: Path | None = None) -> int | None:
    p = (artifacts_dir or get_settings().artifacts_dir) / BUNDLE_ID_FILE
    try:
        return int(p.read_text().strip())
    except (FileNotFoundError, ValueError):
        return None
