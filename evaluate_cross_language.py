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

SR = 16000

# Root folder where your generated dataset lives
DATA_ROOT = Path.home() / "Downloads" / "speech_dataset"

# Languages and folder names (must match your existing structure)
LANGUAGES = [
    "English",
    "Hindi",
    "Bengali",
    "Spanish",
    "French",
    "German",
    "Japanese",
    "Turkish",
    "Arabic",
]


def load_audio(path: Path) -> np.ndarray:
    y, _ = librosa.load(str(path), sr=SR)
    return y


def align_signals(ref: np.ndarray, gen: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    min_len = min(len(ref), len(gen))
    if min_len == 0:
        return ref, gen
    return ref[:min_len], gen[:min_len]


def compute_mel_metrics(ref: np.ndarray, gen: np.ndarray) -> tuple[float, float, float]:
    ref_mel = librosa.feature.melspectrogram(y=ref, sr=SR, n_mels=80)
    gen_mel = librosa.feature.melspectrogram(y=gen, sr=SR, n_mels=80)

    T = min(ref_mel.shape[1], gen_mel.shape[1])
    ref_mel = ref_mel[:, :T]
    gen_mel = gen_mel[:, :T]

    l1 = float(np.mean(np.abs(ref_mel - gen_mel)))
    l2 = float(np.mean((ref_mel - gen_mel) ** 2))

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
        plt.close()
    else:
        plt.show()


def evaluate_pair(ref_path: Path, gen_path: Path, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    ref = load_audio(ref_path)
    gen = load_audio(gen_path)

    mel_l1, mel_l2, sc = compute_mel_metrics(ref, gen)
    s_rmse, snr_db = compute_waveform_metrics(ref, gen)
    s_stoi = compute_stoi_metric(ref, gen)
    f0_rmse, f0_corr = compute_f0_metrics(ref, gen)
    spk_sim = compute_speaker_similarity(ref, gen)

    # Save metrics to a small text file per generated file
    metrics_txt = out_dir / f"metrics_{gen_path.stem}.txt"
    with metrics_txt.open("w", encoding="utf-8") as f:
        f.write(f"Reference: {ref_path}\n")
        f.write(f"Generated: {gen_path}\n\n")
        f.write(f"Mel L1 Loss: {mel_l1}\n")
        f.write(f"Mel L2 Loss (MSE): {mel_l2}\n")
        f.write(f"Spectral Convergence: {sc}\n")
        if s_stoi is not None:
            f.write(f"STOI: {s_stoi}\n")
        else:
            f.write("STOI: N/A (pystoi not installed)\n")
        f.write(f"Waveform RMSE: {s_rmse}\n")
        f.write(f"SNR (dB): {snr_db}\n\n")
        f.write("--- Prosody Metrics ---\n")
        f.write(f"F0 RMSE: {f0_rmse if f0_rmse is not None else 'N/A'}\n")
        f.write(f"F0 Correlation: {f0_corr if f0_corr is not None else 'N/A'}\n\n")
        f.write("--- Speaker Metrics ---\n")
        f.write(f"Speaker Cosine Similarity: {spk_sim if spk_sim is not None else 'N/A'}\n")
        f.write("Speaker Verification EER: N/A (not implemented)\n")

    # Save waveform plot
    plot_path = out_dir / f"plot_{gen_path.stem}.png"
    plot_waveforms(ref, gen, out_path=plot_path)


def main() -> None:
    if not DATA_ROOT.is_dir():
        raise NotADirectoryError(f"DATA_ROOT not found: {DATA_ROOT}")

    eval_root = Path.cwd() / "eval_results"
    eval_root.mkdir(exist_ok=True)

    for ref_lang in LANGUAGES:
        ref_dir = DATA_ROOT / ref_lang
        ref_file = ref_dir / f"{ref_lang}_0001.wav"
        if not ref_file.exists():
            print(f"[WARN] Reference file missing for {ref_lang}: {ref_file}")
            continue

        for gen_lang in LANGUAGES:
            if gen_lang == ref_lang:
                continue

            gen_dir = DATA_ROOT / gen_lang
            if not gen_dir.is_dir():
                print(f"[WARN] Generated directory missing for {gen_lang}: {gen_dir}")
                continue

            out_dir = eval_root / f"{ref_lang}_to_{gen_lang}"
            audio_files = [
                p for p in sorted(gen_dir.iterdir())
                if p.suffix.lower() in {".wav", ".mp3", ".flac", ".m4a"}
            ]

            if not audio_files:
                print(f"[WARN] No audio files found in {gen_dir}")
                continue

            print(f"=== {ref_lang} (ref) -> {gen_lang} (generated) | {len(audio_files)} files ===")

            for gen_path in audio_files:
                try:
                    evaluate_pair(ref_file, gen_path, out_dir)
                except Exception as e:
                    print(f"[ERROR] Failed for {gen_path}: {e}")

    print("\nAll cross-language evaluations finished. Results in:", eval_root.resolve())


if __name__ == "__main__":
    main()
