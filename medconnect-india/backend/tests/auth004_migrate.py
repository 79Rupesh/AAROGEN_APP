"""Rehearse the recorded 0019 lineage without altering repository migrations."""

import ast
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

from alembic import command
from alembic.config import Config
from sqlalchemy.engine import make_url


def main():
    url = make_url(os.environ["MIGRATION_DATABASE_URL"])
    if url.host != "127.0.0.1" or url.database != "aarogen_auth004_test":
        raise RuntimeError("Disposable database required")
    revisions = {}
    for path in Path("alembic/versions").glob("*.py"):
        fields = {}
        for node in ast.parse(path.read_text(encoding="utf-8-sig")).body:
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = (
                    node.targets if isinstance(node, ast.Assign) else [node.target]
                )
                for target in targets:
                    if isinstance(target, ast.Name) and target.id in {
                        "revision",
                        "down_revision",
                    }:
                        fields[target.id] = ast.literal_eval(node.value)
        if fields:
            assert fields["revision"] not in revisions
            revisions[fields["revision"]] = (path, fields["down_revision"])
    head = "0019_numeric_health_ids"
    with TemporaryDirectory(prefix="branch004-versions-") as folder:
        revision = head
        selected = set()
        while revision:
            assert revision not in selected
            selected.add(revision)
            path, revision = revisions[revision]
            shutil.copyfile(path, Path(folder) / path.name)
        print(
            f"Verified ancestry: {len(selected)} revisions. Outside lineage: {sorted(set(revisions) - selected)}",
            flush=True,
        )
        config = Config("alembic.ini")
        config.set_main_option("version_locations", folder)
        config.set_main_option("path_separator", "os")
        command.upgrade(config, head)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    main()
