"""Narra el guion del reel con la voz clonada de Roddy (Qwen3-TTS), escena por escena.

Usa la misma nota de voz de referencia del reel de minería. Cada escena se revisa con
Whisper y se repite (hasta 3 veces) si se entiende mal más del 25 % de las palabras.

Uso, desde la carpeta del repo nino-peru y con el entorno del reel de minería activado:
    python reel/narrar.py --ref ../mineria-formal-informal-peru/reel/voz_referencia.wav

Salida: reel/voz/escena_1.wav ... escena_6.wav (24 kHz, mono)
"""
import argparse, json, re, time, unicodedata
from pathlib import Path

import numpy as np
import soundfile as sf

SR, MAX_ERROR = 24000, 0.25


def normal(t):
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.findall(r"[a-zñ0-9]+", t)


def tasa_error(esperado, oido):
    a, b = normal(esperado), normal(oido)
    d = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        prev, d[0] = d[0], i
        for j in range(1, len(b) + 1):
            prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (a[i - 1] != b[j - 1]))
    return d[len(b)] / max(1, len(a))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ref", required=True, help="wav de referencia con tu voz (unos 20 s)")
    p.add_argument("--tts", default="Qwen/Qwen3-TTS-12Hz-0.6B-Base")
    p.add_argument("--device", default="cpu")
    p.add_argument("--solo", type=int, nargs="+", help="narrar solo estas escenas")
    a = p.parse_args()

    import librosa, torch
    from faster_whisper import WhisperModel
    from qwen_tts import Qwen3TTSModel

    carpeta = Path(__file__).parent
    salida = carpeta / "voz"
    salida.mkdir(exist_ok=True)
    escenas = json.loads((carpeta / "guion.json").read_text(encoding="utf-8"))["escenas"]

    whisper = WhisperModel("small", device="cpu", compute_type="int8")
    def oir(wav):
        audio, _ = librosa.load(str(wav), sr=16000, mono=True)
        seg, _ = whisper.transcribe(audio, language="es")
        return " ".join(s.text.strip() for s in seg)

    ref_texto = oir(a.ref)
    print("La referencia dice:", ref_texto)
    tts = Qwen3TTSModel.from_pretrained(a.tts, device_map=a.device,
                                        dtype=torch.bfloat16 if a.device.startswith("cuda") else torch.float32)
    prompt = tts.create_voice_clone_prompt(ref_audio=str(a.ref), ref_text=ref_texto)

    for i, e in enumerate(escenas, 1):
        if a.solo and i not in a.solo:
            continue
        mejor = None
        for intento in range(1, 4):
            t0 = time.time()
            wavs, sr = tts.generate_voice_clone(text=e["frase"], language="Spanish", voice_clone_prompt=prompt)
            audio = wavs[0].astype(np.float32)
            if sr != SR:
                audio = librosa.resample(audio, orig_sr=sr, target_sr=SR)
            ruta = salida / f"escena_{i}.wav"
            sf.write(ruta, audio, SR)
            err = tasa_error(e["frase"], oir(ruta))
            print(f"escena {i}, intento {intento}: {len(audio)/SR:.1f} s, error {err:.0%} ({time.time()-t0:.0f} s)")
            if mejor is None or err < mejor[0]:
                mejor = (err, audio)
            if err <= MAX_ERROR:
                break
        sf.write(salida / f"escena_{i}.wav", mejor[1], SR)
    print("Listo:", salida)


if __name__ == "__main__":
    main()
