import argparse
import os
from pathlib import Path

import librosa
import librosa.display
import matplotlib.pyplot as plt
import numpy as np
from scipy.spatial.distance import cosine
from sklearn.metrics import mean_squared_error

try:
    from pystoi import stoi
except ImportError:  # pragma: no cover
    stoi = None

SR = 16000  # fixed sampling rate


def load_audio(path: Path) -> np.ndarray:
    y, _ = librosa.load(str(path), sr=SR)
    return y


def align_signals(ref: np.ndarray, gen: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Trim or pad to the same length for fair comparison."""
    min_len = min(len(ref), len(gen))
    if min_len == 0:
        return ref, gen
    return ref[:min_len], gen[:min_len]


def compute_mel_metrics(ref: np.ndarray, gen: np.ndarray) -> tuple[float, float, float]:
    ref_mel = librosa.feature.melspectrogram(y=ref, sr=SR, n_mels=80)
    gen_mel = librosa.feature.melspectrogram(y=gen, sr=SR, n_mels=80)

    # Align time dimension
    T = min(ref_mel.shape[1], gen_mel.shape[1])
    ref_mel = ref_mel[:, :T]
    gen_mel = gen_mel[:, :T]

    l1 = float(np.mean(np.abs(ref_mel - gen_mel)))
    l2 = float(np.mean((ref_mel - gen_mel) ** 2))

    # Spectral convergence: ||R-G|| / ||R||
    num = np.linalg.norm(ref_mel - gen_mel)
    den = np.linalg.norm(ref_mel) + 1e-8
    sc = float(num / den)
    return l1, l2, sc


def compute_waveform_metrics(ref: np.ndarray, gen: np.ndarray) -> tuple[float, float]:
    ref_aligned, gen_aligned = align_signals(ref, gen)
    if len(ref_aligned) == 0:
        return float("nan"), float("nan")

    rmse = float(np.sqrt(mean_squared_error(ref_aligned, gen_aligned)))

    noise = ref_aligned - gen_aligned
    signal_power = float(np.mean(ref_aligned ** 2)) + 1e-8
    noise_power = float(np.mean(noise ** 2)) + 1e-8
    snr_db = 10.0 * np.log10(signal_power / noise_power)
    return rmse, float(snr_db)


def compute_stoi_metric(ref: np.ndarray, gen: np.ndarray) -> float | None:
    if stoi is None:
        return None
    ref_aligned, gen_aligned = align_signals(ref, gen)
    if len(ref_aligned) == 0:
        return None
    return float(stoi(ref_aligned, gen_aligned, SR, extended=False))


def compute_f0_metrics(ref: np.ndarray, gen: np.ndarray) -> tuple[float | None, float | None]:
    try:
        f0_ref = librosa.yin(ref, fmin=50, fmax=400, sr=SR)
        f0_gen = librosa.yin(gen, fmin=50, fmax=400, sr=SR)
    except Exception:
        return None, None

    T = min(len(f0_ref), len(f0_gen))
    if T == 0:
        return None, None

    f0_ref = f0_ref[:T]
    f0_gen = f0_gen[:T]

    rmse = float(np.sqrt(mean_squared_error(f0_ref, f0_gen)))
    if np.std(f0_ref) == 0 or np.std(f0_gen) == 0:
        corr = None
    else:
        corr = float(np.corrcoef(f0_ref, f0_gen)[0, 1])
    return rmse, corr


def compute_speaker_similarity(ref: np.ndarray, gen: np.ndarray) -> float | None:
    # Simple proxy: mean MFCC embeddings
    try:
        ref_mfcc = librosa.feature.mfcc(y=ref, sr=SR, n_mfcc=40)
        gen_mfcc = librosa.feature.mfcc(y=gen, sr=SR, n_mfcc=40)
    except Exception:
        return None

    ref_vec = np.mean(ref_mfcc, axis=1)
    gen_vec = np.mean(gen_mfcc, axis=1)

    if np.linalg.norm(ref_vec) == 0 or np.linalg.norm(gen_vec) == 0:
        return None

    sim = 1.0 - cosine(ref_vec, gen_vec)
    return float(sim)


def plot_waveforms(ref: np.ndarray, gen: np.ndarray, out_path: Path | None = None) -> None:
    ref_aligned, gen_aligned = align_signals(ref, gen)

    plt.figure(figsize=(10, 6))

    plt.subplot(2, 1, 1)
    librosa.display.waveshow(ref_aligned, sr=SR, alpha=0.7, label="Reference")
    librosa.display.waveshow(gen_aligned, sr=SR, alpha=0.7, label="Generated")
    plt.legend()
    plt.title("Waveforms")

    plt.subplot(2, 1, 2)
    error = ref_aligned - gen_aligned
    librosa.display.waveshow(error, sr=SR, alpha=0.8)
    plt.title("Error Signal (Reference - Generated)")

    plt.tight_layout()

    if out_path is not None:
        plt.savefig(out_path)
    else:
        plt.show()


def evaluate_pair(ref_path: Path, gen_path: Path, save_plot: bool = False) -> None:
    print(f"Reference: {ref_path}")
    print(f"Generated: {gen_path}")

    ref = load_audio(ref_path)
    gen = load_audio(gen_path)

    print("Reference Loaded | Duration:", round(len(ref) / SR, 2), "sec")
    print("Generated Loaded | Duration:", round(len(gen) / SR, 2), "sec")

    # Metrics
    print("\nAudio aligned successfully\n")

    mel_l1, mel_l2, sc = compute_mel_metrics(ref, gen)
    s_rmse, snr_db = compute_waveform_metrics(ref, gen)
    s_stoi = compute_stoi_metric(ref, gen)
    f0_rmse, f0_corr = compute_f0_metrics(ref, gen)
    spk_sim = compute_speaker_similarity(ref, gen)

    print(f"Mel L1 Loss: {mel_l1}")
    print(f"Mel L2 Loss (MSE): {mel_l2}")
    print(f"Spectral Convergence: {sc}")
    if s_stoi is not None:
        print(f"STOI: {s_stoi}")
    else:
        print("STOI: N/A (pystoi not installed)")

    print(f"Waveform RMSE: {s_rmse}")
    print(f"SNR (dB): {snr_db}")

    print("\n--- Prosody Metrics ---")
    print(f"F0 RMSE: {f0_rmse if f0_rmse is not None else 'N/A'}")
    print(f"F0 Correlation: {f0_corr if f0_corr is not None else 'N/A'}")

    print("\n--- Speaker Metrics ---")
    print(f"Speaker Cosine Similarity: {spk_sim if spk_sim is not None else 'N/A'}")
    print("Speaker Verification EER: N/A (not implemented in local version)")

    if save_plot:
        out_png = ref_path.parent / f"compare_{ref_path.stem}_{gen_path.stem}.png"
        plot_waveforms(ref, gen, out_path=out_png)
        print("\nWaveform comparison plot saved to:", out_png)
    else:
        plot_waveforms(ref, gen, out_path=None)


def main():
    parser = argparse.ArgumentParser(description="Batch evaluate generated audio against a reference file.")
    parser.add_argument("--ref", required=True, help="Path to reference audio file")
    parser.add_argument("--gen_dir", required=True, help="Directory with generated audio files")
    parser.add_argument("--extensions", nargs="*", default=[".wav", ".mp3", ".flac", ".m4a"],
                        help="Audio file extensions to include")
    parser.add_argument("--save_plots", action="store_true", help="Save waveform plots to PNG instead of showing")

    args = parser.parse_args()

    ref_path = Path(args.ref).expanduser().resolve()
    gen_dir = Path(args.gen_dir).expanduser().resolve()

    if not ref_path.exists():
        raise FileNotFoundError(f"Reference file not found: {ref_path}")
    if not gen_dir.is_dir():
        raise NotADirectoryError(f"Generated directory not found: {gen_dir}")

    audio_files = [
        p for p in sorted(gen_dir.iterdir())
        if p.suffix.lower() in {ext.lower() for ext in args.extensions}
    ]

    if not audio_files:
        print("No generated audio files found in", gen_dir)
        return

    print(f"Found {len(audio_files)} generated files in {gen_dir}\n")

    for idx, gen_path in enumerate(audio_files, start=1):
        print("=" * 60)
        print(f"File {idx}/{len(audio_files)}")
        evaluate_pair(ref_path, gen_path, save_plot=args.save_plots)
        print("\n")


if __name__ == "__main__":
    main()
