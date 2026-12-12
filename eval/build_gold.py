"""Build and commit gold files: eval/data/gold_<split>.jsonl (+ splits.json for dev)."""

from __future__ import annotations

import argparse
import json
import sys

from eval.data import dev25_ids, load_split
from eval.gold import DATA_DIR, derive_gold, gold_to_json
from eval.repos import ensure_commit, file_blob


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(prog="python -m eval.build_gold", description=__doc__)
    parser.add_argument("--split", required=True, choices=("test", "dev"))
    args = parser.parse_args(argv)
    instances = sorted(load_split(args.split), key=lambda i: i.instance_id)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    n_files = n_groups = n_modify = n_insert = removed = empty = 0
    out_path = DATA_DIR / f"gold_{args.split}.jsonl"
    with open(out_path, "w", encoding="utf-8", newline="\n") as out:
        for inst in instances:
            bare = ensure_commit(inst.repo, inst.base_commit)
            sha = inst.base_commit

            def get_source(path: str, bare=bare, sha=sha) -> bytes | None:
                return file_blob(bare, sha, path)

            gold = derive_gold(inst.instance_id, inst.repo, sha, inst.patch, get_source)
            out.write(gold_to_json(gold) + "\n")
            n_files += len(gold.files)
            n_groups += len(gold.groups)
            n_modify += sum(1 for g in gold.groups if g.kind == "modify")
            n_insert += sum(1 for g in gold.groups if g.kind == "insert")
            removed += sum(len(g.lines) for g in gold.groups if g.kind == "modify")
            empty += 0 if gold.lines else 1
    if args.split == "dev":
        ids = dev25_ids(i.instance_id for i in instances)
        (DATA_DIR / "splits.json").write_text(
            json.dumps({"dev25": ids}, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
    print(
        f"{args.split}: instances={len(instances)} gold_files={n_files} groups={n_groups} "
        f"modify={n_modify} insert={n_insert} removed_lines={removed} empty_line_gold={empty}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
