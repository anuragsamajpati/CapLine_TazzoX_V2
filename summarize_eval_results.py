from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

EVAL_ROOT = Path.cwd() / "eval_results"


METRIC_KEYS = [
    "Mel L1 Loss",
    "Mel L2 Loss (MSE)",
    "Spectral Convergence",
    "STOI",
    "Waveform RMSE",
    "SNR (dB)",
    "F0 RMSE",
    "F0 Correlation",
    "Speaker Cosine Similarity",
]


def parse_metrics_file(path: Path) -> dict[str, float]:
    metrics: dict[str, float] = {}
    text = path.read_text(encoding="utf-8", errors="ignore")
    for line in text.splitlines():
        for key in METRIC_KEYS:
            if line.startswith(key + ":"):
                # e.g. "Mel L1 Loss: 3.5853603"
                try:
                    value_str = line.split(":", 1)[1].strip()
                    value = float(value_str)
                    metrics[key] = value
                except ValueError:
                    # Could be "N/A" or missing
                    pass
    return metrics


def summarize_pair_dir(pair_dir: Path) -> dict[str, float]:
    metric_lists: dict[str, list[float]] = {k: [] for k in METRIC_KEYS}

    for mfile in sorted(pair_dir.glob("metrics_*.txt")):
        m = parse_metrics_file(mfile)
        for key, val in m.items():
            metric_lists[key].append(val)

    summary: dict[str, float] = {}
    for key, values in metric_lists.items():
        if not values:
            continue
        arr = np.array(values, dtype=float)
        summary[f"mean_{key}"] = float(np.mean(arr))
        summary[f"std_{key}"] = float(np.std(arr))
    return summary


def plot_pair_summary(pair_name: str, summary: dict[str, float], out_path: Path) -> None:
    """Create a simple bar chart of mean metrics for a language pair."""

    # Only plot metrics that have a mean_* value
    mean_items = [(k, v) for k, v in summary.items() if k.startswith("mean_")]
    if not mean_items:
        return

    labels = [k.replace("mean_", "") for k, _ in mean_items]
    values = [v for _, v in mean_items]

    plt.figure(figsize=(10, 5))
    x = np.arange(len(labels))
    plt.bar(x, values)
    plt.xticks(x, labels, rotation=45, ha="right")
    plt.ylabel("Mean value")
    plt.title(f"Batch Summary Metrics for {pair_name}")
    plt.tight_layout()
    plt.savefig(out_path)
    plt.close()


def main() -> None:
    if not EVAL_ROOT.is_dir():
        raise NotADirectoryError(f"eval_results folder not found at {EVAL_ROOT}")

    all_pairs: list[tuple[str, dict[str, float]]] = []

    for pair_dir in sorted(EVAL_ROOT.iterdir()):
        if not pair_dir.is_dir():
            continue
        summary = summarize_pair_dir(pair_dir)
        if not summary:
            continue
        all_pairs.append((pair_dir.name, summary))

        # Write per-pair summary file
        out_txt = pair_dir / "summary_stats.txt"
        with out_txt.open("w", encoding="utf-8") as f:
            f.write(f"Pair: {pair_dir.name}\n")
            for key in sorted(summary.keys()):
                f.write(f"{key}: {summary[key]}\n")

        # Per-pair bar chart of mean metrics
        out_png = pair_dir / "summary_barplot.png"
        plot_pair_summary(pair_dir.name, summary, out_png)

    # Also write a global CSV across all pairs
    if not all_pairs:
        print("No metrics_*.txt files found under eval_results.")
        return

    # Collect all metric names actually present
    metric_names: set[str] = set()
    for _, summ in all_pairs:
        metric_names.update(summ.keys())
    metric_names = sorted(metric_names)

    csv_path = EVAL_ROOT / "all_pairs_summary.csv"
    with csv_path.open("w", encoding="utf-8") as f:
        header = ["pair"] + metric_names
        f.write(",".join(header) + "\n")
        for pair_name, summ in all_pairs:
            row = [pair_name]
            for key in metric_names:
                val = summ.get(key)
                row.append("" if val is None else str(val))
            f.write(",".join(row) + "\n")

    # Global comparison plots for selected metrics across all pairs
    def global_bar(metric_key: str, out_name: str) -> None:
        means = []
        labels = []
        for pair_name, summ in all_pairs:
            val = summ.get(metric_key)
            if val is not None:
                labels.append(pair_name)
                means.append(val)
        if not means:
            return

        plt.figure(figsize=(12, 5))
        x = np.arange(len(labels))
        plt.bar(x, means)
        plt.xticks(x, labels, rotation=60, ha="right", fontsize=8)
        plt.ylabel(metric_key)
        plt.title(f"{metric_key} across language pairs")
        plt.tight_layout()
        plt.savefig(EVAL_ROOT / out_name)
        plt.close()

    # Use some of the most important metrics
    global_bar("mean_STOI", "global_mean_stoi.png")
    global_bar("mean_SNR (dB)", "global_mean_snr.png")
    global_bar("mean_Speaker Cosine Similarity", "global_mean_speaker_similarity.png")

    print("Wrote per-pair summaries, global CSV, and global plots in:", EVAL_ROOT)


if __name__ == "__main__":
    main()
