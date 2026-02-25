import os
from pathlib import Path
from random import choice, randint
from time import sleep

from gtts import gTTS
from pydub import AudioSegment

# -------- CONFIGURATION --------

# Root folder where generated audio will be saved, under Downloads
OUTPUT_ROOT = Path.home() / "Downloads" / "speech_dataset"
NUM_SAMPLES_PER_LANGUAGE = 100
TARGET_MIN_SECONDS = 10
TARGET_MAX_SECONDS = 12

# Languages (UI name -> gTTS language code)
LANGUAGES = {
    "English": "en",
    "Hindi": "hi",
    "Bengali": "bn",
    "Spanish": "es",
    "French": "fr",
    "German": "de",
    "Japanese": "ja",
    "Turkish": "tr",
    "Arabic": "ar",
}


def load_prompts_for_language(lang_name: str) -> list[str]:
    """Load prompts from prompts/<Language>.txt (one sentence per line)."""
    prompts_dir = Path("prompts")
    file_path = prompts_dir / f"{lang_name}.txt"

    if not file_path.exists():
        print(f"[WARN] Prompt file not found for {lang_name}: {file_path}")
        return []

    lines: list[str] = []
    with file_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                lines.append(line)

    if not lines:
        print(f"[WARN] No non-empty prompts in file for {lang_name}: {file_path}")

    return lines


EXTRA_PHRASES = {
    "English": [
        "The current sample number is {n}.",
        "This recording was generated automatically.",
        "The time now is about {h} hours and {m} minutes.",
        "Random values like {n1}, {n2}, and {n3} are spoken for variety.",
    ],
    "Hindi": [
        "यह नमूना संख्या {n} के लिए रिकॉर्ड किया गया वाक्य है।",
        "यह रिकॉर्डिंग स्वचालित रूप से तैयार की गई है।",
        "अभी लगभग {h} बजकर {m} मिनट हो रहे हैं।",
        "विविधता के लिए {n1}, {n2} और {n3} जैसे यादृच्छिक मान बोले जा रहे हैं।",
    ],
    "Bengali": [
        "এটি নম্বর {n} নমুনার জন্য রেকর্ড করা বাক্য।",
        "এই রেকর্ডিংটি স্বয়ংক্রিয়ভাবে তৈরি করা হয়েছে।",
        "এখন সময় প্রায় {h} টা {m} মিনিট।",
        "বৈচিত্র্যের জন্য {n1}, {n2} এবং {n3} এর মতো এলোমেলো মান উচ্চারণ করা হচ্ছে।",
    ],
    "Spanish": [
        "Esta frase ha sido grabada para la muestra número {n}.",
        "Esta grabación se ha generado de manera automática.",
        "La hora aproximada es las {h} y {m} minutos.",
        "Se pronuncian valores aleatorios como {n1}, {n2} y {n3} para dar variedad.",
    ],
    "French": [
        "Cette phrase est enregistrée pour l'exemple numéro {n}.",
        "Cet enregistrement a été généré automatiquement.",
        "Il est environ {h} heures et {m} minutes.",
        "Des valeurs aléatoires comme {n1}, {n2} et {n3} sont prononcées pour plus de variété.",
    ],
    "German": [
        "Dieser Satz wurde für Beispiel Nummer {n} aufgenommen.",
        "Diese Aufnahme wurde automatisch erzeugt.",
        "Es ist ungefähr {h} Uhr und {m} Minuten.",
        "Zufällige Werte wie {n1}, {n2} und {n3} werden zur Abwechslung gesprochen.",
    ],
    "Japanese": [
        "これはサンプル番号{n}のために録音された文です。",
        "この音声は自動的に生成されています。",
        "現在のおおよその時刻は{h}時{m}分です。",
        "多様性のために{n1}、{n2}、{n3}といったランダムな数字を読み上げます。",
    ],
    "Turkish": [
        "Bu cümle, {n} numaralı örnek için kaydedilmiştir.",
        "Bu kayıt otomatik olarak oluşturulmuştur.",
        "Şu an yaklaşık saat {h} ve {m} dakikadır.",
        "Çeşitlilik için {n1}, {n2} ve {n3} gibi rastgele değerler okunmaktadır.",
    ],
    "Arabic": [
        "هذه الجملة مسجلة للعينة رقم {n}.",
        "تم إنشاء هذا التسجيل بشكل تلقائي.",
        "الوقت التقريبي الآن هو الساعة {h} و {m} دقيقة.",
        "يتم نطق قيم عشوائية مثل {n1} و {n2} و {n3} لزيادة التنوع.",
    ],
   
}


def ensure_duration(segment: AudioSegment) -> AudioSegment:
    """Pad or trim audio to be between TARGET_MIN_SECONDS and TARGET_MAX_SECONDS."""
    duration_ms = len(segment)
    min_ms = TARGET_MIN_SECONDS * 1000
    max_ms = TARGET_MAX_SECONDS * 1000

    if duration_ms < min_ms:
        padding = AudioSegment.silent(duration=min_ms - duration_ms)
        segment = segment + padding
    elif duration_ms > max_ms:
        segment = segment[:max_ms]

    return segment


def generate_samples_for_language(lang_name: str, lang_code: str):
    language_dir = OUTPUT_ROOT / lang_name
    language_dir.mkdir(parents=True, exist_ok=True)

    prompts = load_prompts_for_language(lang_name)
    if not prompts:
        print(f"[WARN] No prompts configured for language: {lang_name}. Skipping.")
        return

    print(f"[INFO] Generating {NUM_SAMPLES_PER_LANGUAGE} samples for {lang_name}...")

    extra_list = EXTRA_PHRASES.get(lang_name, ["Sample number {n}."])

    for i in range(1, NUM_SAMPLES_PER_LANGUAGE + 1):
        base = choice(prompts)

        n = i
        h = randint(0, 23)
        m = randint(0, 59)
        n1 = randint(0, 100)
        n2 = randint(0, 100)
        n3 = randint(0, 100)

        extra_template = choice(extra_list)
        extra = extra_template.format(n=n, h=h, m=m, n1=n1, n2=n2, n3=n3)

        text_to_speak = f"{base} {extra}"

        final_wav_path = language_dir / f"{lang_name}_{i:04d}.wav"
        temp_mp3_path = language_dir / f"temp_{i:04d}.mp3"

        if final_wav_path.exists():
            continue

        max_retries = 3
        delay = 2.0  # start with 2 seconds

        for attempt in range(1, max_retries + 1):
            try:
                # Use gTTS to synthesize to a temporary MP3 file,
                # then adjust duration and save to the final WAV path.
                tts = gTTS(text=text_to_speak, lang=lang_code)
                tts.save(str(temp_mp3_path))

                audio = AudioSegment.from_file(temp_mp3_path)
                audio = ensure_duration(audio)
                audio.export(final_wav_path, format="wav")

                temp_mp3_path.unlink(missing_ok=True)

                print(f"[OK] {final_wav_path}")
                # Small pause to be gentler on the API
                sleep(1.0)
                break

            except Exception as e:
                print(
                    f"[WARN] Attempt {attempt}/{max_retries} failed for "
                    f"{lang_name} sample {i}: {e}"
                )
                if temp_mp3_path.exists():
                    temp_mp3_path.unlink(missing_ok=True)

                if attempt == max_retries:
                    print(f"[ERROR] Giving up on {lang_name} sample {i}")
                else:
                    sleep(delay)
                    delay *= 2


def main():
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)

    for lang_name, lang_code in LANGUAGES.items():
        generate_samples_for_language(lang_name, lang_code)

    print("Done. Dataset created in:", OUTPUT_ROOT.resolve())


if __name__ == "__main__":
    main()
