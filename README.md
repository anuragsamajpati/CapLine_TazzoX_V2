# CapLine TazzoX V2

CapLine TazzoX V2 is a **multilingual speech‑to‑speech translation + evaluation** project.

- You can speak in one language and hear the translated speech in another.
- The system also computes **evaluation metrics** (STOI, SNR, Mel L1, F0 Corr, etc.)
  and shows a **waveform + error plot** for each utterance.
- There are also offline scripts for generating a multilingual TTS dataset and
  running batch / cross‑language evaluations.

## Main parts

- **Live dashboard app** (CapLine):
  - Folder: `researchfors2s/backend`
  - Tech: Flask + Whisper ASR + M2M100 translation + gTTS TTS
  - UI: dark dashboard at `http://localhost:5000/dashboard` with translated text,
    audio player, metrics card, and waveform/error plot.

- **Research scripts** (root folder):
  - `generate_speech_dataset.py` – create a multilingual speech dataset from text prompts.
  - `evaluate_audio_batch.py` – evaluate one reference vs a folder of generated audio.
  - `evaluate_cross_language.py` – evaluate all language pairs.
  - `summarize_eval_results.py` – summarize metrics and create plots.

## How to run the dashboard on localhost

1. Open a terminal in the backend folder:

   ```bash
   cd researchfors2s/backend
   ```

2. Create and activate a virtual environment (first time only):

   ```bash
   python3 -m venv venv
   source venv/bin/activate   # macOS / Linux
   ```

3. Install Python packages (first time only):

   ```bash
   pip install -r requirements.txt
   pip install librosa pystoi matplotlib scikit-learn
   ```

4. Start the backend server:

   ```bash
   python app.py
   ```

5. Open the dashboard in your browser:

   ```text
   http://localhost:5000/dashboard
   ```

6. In the UI:

   - Enter **Session ID** and **Your Name / ID**.
   - Choose **Your Language (You Speak)** and **Target Language**.
   - Click **Connect & Start Mic**, speak, then click **Stop**.

   You will see the translated text and hear the translated audio, together with
   evaluation metrics and a waveform/error plot for that utterance.
