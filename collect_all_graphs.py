from pathlib import Path
import shutil

EVAL_ROOT = Path.cwd() / "eval_results"
ALL_GRAPHS_DIR = EVAL_ROOT / "all_graphs"


def main() -> None:
    if not EVAL_ROOT.is_dir():
        raise NotADirectoryError(f"eval_results folder not found at {EVAL_ROOT}")

    ALL_GRAPHS_DIR.mkdir(parents=True, exist_ok=True)

    # Clear old PNGs in all_graphs (but keep folder)
    for old_png in ALL_GRAPHS_DIR.glob("*.png"):
        old_png.unlink()

    count = 0
    # Collect every PNG from all subfolders and root eval_results
    for path in EVAL_ROOT.rglob("*.png"):
        if path.parent == ALL_GRAPHS_DIR:
            continue  # skip ones we are creating

        # Build a name that encodes the pair folder and original file name
        rel = path.relative_to(EVAL_ROOT)
        parts = rel.parts
        if len(parts) >= 2:
            pair_name = parts[0]
            orig_name = "_".join(parts[1:])
        else:
            pair_name = "root"
            orig_name = parts[0]

        new_name = f"{pair_name}__{orig_name}"
        dest = ALL_GRAPHS_DIR / new_name
        shutil.copy2(path, dest)
        count += 1

    print(f"Collected {count} PNG graphs into: {ALL_GRAPHS_DIR}")


if __name__ == "__main__":
    main()
