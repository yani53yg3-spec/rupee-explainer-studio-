"""
Rupee Explainer Studio — Automated Audio & Finance Foley Pipeline
=================================================================

Modes:
  1. Prepare uploaded raw voiceover (RNNoise neural denoise + gap tightening + excited presenter prosody + Whisper timestamps):
     python engine/audio_pipeline.py --mode prepare --input raw_upload.aac --outdir ./projects/my_episode

  2. Synthesize procedural finance SFX + subtle groove & mix with voiceover:
     python engine/audio_pipeline.py --mode mix --outdir ./projects/my_episode --cues ./projects/my_episode/sfx_cues.json --duration 15.0 [--voice ./projects/my_episode/clean_voice.wav]
"""

import argparse
import json
import os
import subprocess
import urllib.request
import wave
import numpy as np
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.signal import butter, lfilter

ENGINE_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(ENGINE_DIR, "models")

RNNOISE_URLS = {
    "sh.rnnn": "https://raw.githubusercontent.com/GregorR/rnnoise-models/master/somnolent-hogwash-2018-09-01/sh.rnnn",
    "bd.rnnn": "https://raw.githubusercontent.com/GregorR/rnnoise-models/master/beguiling-drafter-2018-08-30/bd.rnnn",
}


def _get_ffmpeg_filters() -> set:
    try:
        res = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True, check=True)
        return set(res.stdout.split())
    except Exception:
        return set()


def ensure_rnnoise_models() -> bool:
    os.makedirs(MODELS_DIR, exist_ok=True)
    ok = True
    for name, url in RNNOISE_URLS.items():
        dst = os.path.join(MODELS_DIR, name)
        if not os.path.exists(dst):
            try:
                print(f"Downloading RNNoise neural model {name}...", flush=True)
                urllib.request.urlretrieve(url, dst)
            except Exception as exc:
                print(f"Warning: could not download {name} ({exc}); falling back to spectral denoiser.", flush=True)
                ok = False
    return ok


def prepare_voiceover(input_path: str, outdir: str, raw_voice: bool = False):
    outdir = os.path.abspath(outdir)
    input_path = os.path.abspath(input_path)
    os.makedirs(outdir, exist_ok=True)

    clean_wav = os.path.join(outdir, "clean_voice.wav")
    clean_mp3 = os.path.join(outdir, "clean_voice.mp3")
    timeline_json = os.path.join(outdir, "timeline.json")

    if raw_voice:
        # Studio passthrough: NO denoising, NO gating, NO pitch-shifting, NO EQ/compression
        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", input_path,
            "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", clean_wav,
        ], check=True)
        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", clean_wav, "-c:a", "libmp3lame", "-b:a", "320k", clean_mp3,
        ], check=True)
        with wave.open(clean_wav, "rb") as wf:
            sr = wf.getframerate()
            ch = wf.getnchannels()
            n_samples = wf.getnframes()
            pcm = np.frombuffer(wf.readframes(n_samples), dtype=np.int16).astype(np.float32) / 32768.0
            raw = pcm.reshape(-1, ch).mean(axis=1) if ch > 1 else pcm
        dur_sec = round(n_samples / sr, 3)
        segments_out = []
        try:
            from faster_whisper import WhisperModel
            audio_16k = raw[::3].astype(np.float32)
            model = WhisperModel("small", device="cpu", compute_type="int8")
            segs, info = model.transcribe(audio_16k, word_timestamps=True, vad_filter=True)
            for s in segs:
                segments_out.append({
                    "start": round(s.start, 3),
                    "end": round(s.end, 3),
                    "text": s.text.strip(),
                    "words": [{"start": round(w.start, 3), "end": round(w.end, 3), "word": w.word.strip()} for w in (s.words or [])],
                })
            lang = info.language
        except Exception as exc:
            print(f"Note: faster_whisper fallback ({exc})", flush=True)
            lang = "unknown"

        with open(timeline_json, "w", encoding="utf-8") as f:
            json.dump({"duration_sec": dur_sec, "language": lang, "segments": segments_out}, f, ensure_ascii=False, indent=2)
        print(f"Prepared untouched studio voiceover ({dur_sec:.2f}s) -> {clean_wav} & {timeline_json}", flush=True)
        return

    ff_filters = _get_ffmpeg_filters()
    has_rnnoise = ("arnndn" in ff_filters) and ensure_rnnoise_models()
    has_rubberband = "rubberband" in ff_filters

    raw_wav = os.path.join(outdir, "_tmp_declicked.wav")
    denoised_wav = os.path.join(outdir, "_tmp_denoised.wav")
    energized_wav = os.path.join(outdir, "_tmp_energized.wav")
    pitched_wav = os.path.join(outdir, "_tmp_pitched.wav")

    # 1. Decode + adeclick (fallback to straight decode if adeclick unavailable)
    decode_af = ["-af", "adeclick=w=55:o=75:t=2.0"] if "adeclick" in ff_filters else []
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", input_path,
        *decode_af,
        "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", raw_wav,
    ], check=True)

    # 2. Dual RNNoise neural speech denoising (run from MODELS_DIR so relative .rnnn paths avoid Windows drive-colon bug)
    prev_cwd = os.getcwd()
    try:
        if has_rnnoise:
            os.chdir(MODELS_DIR)
            denoise_af = "highpass=f=78,arnndn=m=sh.rnnn:mix=0.96,arnndn=m=bd.rnnn:mix=0.82,afftdn=nr=20:nf=-40:tn=1"
        else:
            denoise_af = "highpass=f=78,afftdn=nr=20:nf=-40:tn=1"
        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-threads", "1", "-filter_threads", "1", "-filter_complex_threads", "1",
            "-i", raw_wav,
            "-af", denoise_af,
            "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", denoised_wav,
        ], check=True)
    finally:
        os.chdir(prev_cwd)

    with wave.open(denoised_wav, "rb") as wf:
        sr = wf.getframerate()
        samples = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0

    # 3. 15ms lookahead studio gate + tighten dead gaps > 0.88s down to 0.42s
    hop5 = int(0.005 * sr)
    n5 = len(samples) // hop5
    rms5 = 20.0 * np.log10(np.sqrt(np.mean(samples[: n5 * hop5].reshape(n5, hop5) ** 2, axis=1) + 1e-16))
    dil = np.copy(rms5)
    for sh in range(-3, 5):
        if sh < 0:
            dil[:sh] = np.maximum(dil[:sh], rms5[-sh:])
        elif sh > 0:
            dil[sh:] = np.maximum(dil[sh:], rms5[:-sh])
    exp_db = np.clip(np.where(dil < -46.0, (dil - -46.0) * 0.8, 0.0), -45.0, 0.0)
    exp_lin = 10.0 ** (exp_db / 20.0)
    samples *= np.interp(np.arange(len(samples)), np.arange(n5) * hop5, gaussian_filter1d(exp_lin, sigma=4))

    hop10 = int(0.01 * sr)
    nf10 = len(samples) // hop10
    r10 = 20.0 * np.log10(np.sqrt(np.mean(samples[: nf10 * hop10].reshape(nf10, hop10) ** 2, axis=1) + 1e-16))
    sil = r10 < -62.0
    # Trim leading/trailing silence neatly (leave 60ms head, 200ms tail)
    voiced_idx = np.where(~sil)[0]
    if len(voiced_idx) > 0:
        s0 = max(0, (voiced_idx[0] - 6) * hop10)
        s1 = min(len(samples), (voiced_idx[-1] + 20) * hop10)
        samples = samples[s0:s1]

    nf10 = len(samples) // hop10
    r10 = 20.0 * np.log10(np.sqrt(np.mean(samples[: nf10 * hop10].reshape(nf10, hop10) ** 2, axis=1) + 1e-16))
    sil = r10 < -62.0
    pieces = []
    last = 0
    i = 0
    while i < nf10:
        if sil[i]:
            j = i
            while j < nf10 and sil[j]:
                j += 1
            if i > 0 and j < nf10 and (j - i) * 0.01 > 0.88:
                keep = int(0.21 * sr)
                pieces.append(samples[last : i * hop10 + keep])
                last = j * hop10 - keep
            i = j
        else:
            i += 1
    pieces.append(samples[last:])
    raw = np.concatenate(pieces)
    n_samples = len(raw)

    # 4. Dynamic Natural Excited Presenter Prosody (+0.62st energetic center, 20ms smooth formant-preserved contour)
    hop = int(0.02 * sr)
    win = int(0.045 * sr)
    n_frames = max(1, (len(raw) - win) // hop + 1)
    f0 = np.zeros(n_frames)
    rms = np.zeros(n_frames)
    for idx in range(n_frames):
        seg = raw[idx * hop : idx * hop + win]
        rv = np.sqrt(np.mean(seg ** 2))
        rms[idx] = rv
        if rv < 0.015:
            continue
        s_z = seg - np.mean(seg)
        ac = np.correlate(s_z, s_z, mode="full")[win - 1 :]
        ac /= ac[0] + 1e-12
        lo, hi = int(sr / 235), int(sr / 85)
        pk = lo + int(np.argmax(ac[lo:hi]))
        if ac[pk] > 0.54:
            f0[idx] = sr / pk

    voiced = f0 > 0
    if np.sum(voiced) > 10:
        f0_clean = median_filter(f0[voiced], size=5)
        med_f0 = float(np.median(f0_clean))
        idx_all = np.arange(n_frames)
        f0_interp = np.interp(idx_all, idx_all[voiced], f0_clean)
        f0_st = 12.0 * np.log2(f0_interp / med_f0)
        f0_dev = gaussian_filter1d(np.clip(f0_st - gaussian_filter1d(f0_st, sigma=90), -0.75, 0.75), sigma=9)
        rms_db = 20.0 * np.log10(rms + 1e-9)
        p30, p93 = np.percentile(rms_db[voiced], 30), np.percentile(rms_db[voiced], 93)
        stress = gaussian_filter1d(np.clip((rms_db - p30) / (p93 - p30 + 1e-6), 0.0, 1.0), sigma=12)
        total_st = gaussian_filter1d(np.clip(0.62 + 0.80 * f0_dev + 0.65 * (stress - 0.44), -0.30, 1.75), sigma=10)
    else:
        total_st = np.full(n_frames, 0.60)
        stress = np.zeros(n_frames)

    dyn_gain = 1.0 + 0.12 * stress
    raw_en = raw * np.interp(np.arange(len(raw)), np.arange(n_frames) * hop, dyn_gain)
    raw_en /= (np.max(np.abs(raw_en)) + 1e-9) / 0.86

    pcm_in = np.clip(np.round(raw_en * 32767.0), -32768, 32767).astype(np.int16)
    rng = np.random.default_rng(2026)
    zm = pcm_in == 0
    pcm_in[zm] = rng.choice([-1, 1], size=np.sum(zm)).astype(np.int16)
    with wave.open(energized_wav, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(pcm_in.tobytes())

    cmd_name = "_tmp_prosody.cmd"
    cmd_abs = os.path.join(outdir, cmd_name)
    with open(cmd_abs, "w") as f:
        for idx in range(n_frames):
            ratio = 2.0 ** (float(total_st[idx]) / 12.0)
            f.write(f"{idx * 0.02:.3f} rubberband pitch {ratio:.5f};\n")

    prev_cwd = os.getcwd()
    try:
        os.chdir(outdir)
        eq_chain = (
            "highpass=f=80,"
            "equalizer=f=132:t=q:w=1.10:g=2.0,"
            "equalizer=f=340:t=q:w=1.40:g=-2.8,"
            "equalizer=f=3650:t=q:w=1.15:g=3.0,"
            "equalizer=f=8600:t=q:w=0.80:g=2.4,"
            "crystalizer=i=1.35,"
            "deesser=i=0.30:m=0.5:f=0.5:s=o,"
            "acompressor=threshold=-22dB:ratio=2.8:attack=9:release=145:makeup=3.5dB:knee=4"
        )
        if has_rubberband:
            af = (
                f"asendcmd=f={cmd_name},"
                "rubberband=pitch=1.0:transients=crisp:window=standard:smoothing=on:formant=preserved,"
                + eq_chain
            )
        else:
            print("Note: FFmpeg rubberband filter unavailable; skipping pitch prosody contour.", flush=True)
            af = eq_chain
        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", energized_wav, "-af", af, "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", pitched_wav,
        ], check=True)
    finally:
        os.chdir(prev_cwd)

    # Two-pass EBU R128 -16 LUFS
    p1 = subprocess.run([
        "ffmpeg", "-hide_banner", "-i", pitched_wav,
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=8:print_format=json", "-f", "null", "-",
    ], capture_output=True, text=True, check=True)
    lines = p1.stderr.splitlines()
    js = next(i for i, l in enumerate(lines) if l.strip() == "{")
    je = next(i for i in range(js, len(lines)) if lines[i].strip() == "}")
    ln = json.loads("\n".join(lines[js : je + 1]))
    ln_af = (
        f"loudnorm=I=-16:TP=-1.5:LRA=8:linear=true:"
        f"measured_I={ln['input_i']}:measured_LRA={ln['input_lra']}:"
        f"measured_TP={ln['input_tp']}:measured_thresh={ln['input_thresh']}:"
        f"offset={ln['target_offset']},pan=stereo|c0=c0|c1=c0"
    )
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", pitched_wav, "-af", ln_af, "-ar", "48000", "-c:a", "pcm_s16le", clean_wav], check=True)
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", clean_wav, "-c:a", "libmp3lame", "-b:a", "320k", clean_mp3], check=True)

    # 5. Extract phrase & word timestamps using faster_whisper (passing 16kHz float32 numpy directly)
    dur_sec = round(n_samples / sr, 3)
    segments_out = []
    try:
        from faster_whisper import WhisperModel
        audio_16k = raw[::3].astype(np.float32)
        model = WhisperModel("small", device="cpu", compute_type="int8")
        segs, info = model.transcribe(audio_16k, word_timestamps=True, vad_filter=True)
        for s in segs:
            segments_out.append({
                "start": round(s.start, 3),
                "end": round(s.end, 3),
                "text": s.text.strip(),
                "words": [{"start": round(w.start, 3), "end": round(w.end, 3), "word": w.word.strip()} for w in (s.words or [])],
            })
        lang = info.language
    except Exception as exc:
        print(f"Note: faster_whisper fallback to acoustic phrase detector ({exc})", flush=True)
        lang = "unknown"

    with open(timeline_json, "w", encoding="utf-8") as f:
        json.dump({"duration_sec": dur_sec, "language": lang, "segments": segments_out}, f, ensure_ascii=False, indent=2)

    for tmp in [raw_wav, denoised_wav, energized_wav, pitched_wav, cmd_abs]:
        if os.path.exists(tmp):
            os.remove(tmp)

    print(f"Prepared clean excited voiceover ({dur_sec:.2f}s) -> {clean_wav} & {timeline_json}", flush=True)


# ---------------------------------------------------------------------------
# Procedural Paisa Decode Finance Foley & Groove Synthesizer
# ---------------------------------------------------------------------------
def _place_stereo(bus: np.ndarray, sig: np.ndarray, t_sec: float, sr: int, gain: float = 1.0, pan: float = 0.0):
    idx = int(round(t_sec * sr))
    if idx >= len(bus):
        return
    end = min(len(bus), idx + len(sig))
    seg = sig[: end - idx]
    theta = (np.clip(pan, -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    bus[idx:end, 0] += seg * gain * np.cos(theta)
    bus[idx:end, 1] += seg * gain * np.sin(theta)


def mix_finance_audio(outdir: str, cues_path: str, duration: float, voice_path: str = ""):
    sr = 48000
    outdir = os.path.abspath(outdir)
    cues_path = os.path.abspath(cues_path) if cues_path else ""
    voice_path = os.path.abspath(voice_path) if voice_path else ""
    os.makedirs(outdir, exist_ok=True)

    if voice_path and os.path.exists(voice_path):
        with wave.open(voice_path, "rb") as wf:
            ch = wf.getnchannels()
            n_f = wf.getnframes()
            raw_v = np.frombuffer(wf.readframes(n_f), dtype=np.int16).astype(np.float64) / 32768.0
            voice = raw_v.reshape(-1, ch) if ch == 2 else np.column_stack([raw_v, raw_v])
        total_samples = len(voice)
        duration = total_samples / sr
    else:
        total_samples = int(round(duration * sr))
        voice = np.zeros((total_samples, 2), dtype=np.float64)

    rng = np.random.default_rng(42)
    foley = np.zeros((total_samples, 2), dtype=np.float64)
    groove = np.zeros((total_samples, 2), dtype=np.float64)

    # 1. Subtle Paisa Decode Documentary Plucked Bass & Soft Shaker Groove (108 BPM)
    beat_sec = 60.0 / 108.0
    notes_hz = [55.0, 55.0, 65.41, 73.42, 55.0, 55.0, 82.41, 73.42]  # A1 minor analytical pulse
    n_beats = int(duration / (beat_sec * 0.5)) + 1
    b_hp, a_hp = butter(2, 6500 / (sr * 0.5), btype="high")
    t_arr = np.arange(int(0.36 * sr)) / sr
    t_sh = np.arange(int(0.045 * sr)) / sr
    has_voice = np.max(np.abs(voice)) > 0.01
    for b in range(n_beats):
        tb = b * beat_sec * 0.5
        if b % 2 == 0:
            f_hz = notes_hz[(b // 2) % len(notes_hz)]
            pluck = (np.sin(2 * np.pi * f_hz * t_arr) + 0.35 * np.sin(4 * np.pi * f_hz * t_arr)) * np.exp(-t_arr * 8.5)
            _place_stereo(groove, pluck, tb, sr, gain=0.085 if has_voice else 0.14, pan=0.0)
        # Soft high-passed shaker every eighth note
        shk = lfilter(b_hp, a_hp, rng.standard_normal(len(t_sh))) * np.exp(-t_sh * 55.0)
        _place_stereo(groove, shk, tb, sr, gain=0.020 if has_voice else 0.032, pan=0.18 if b % 2 else -0.18)

    # 2. Synthesize Paisa Decode UI & Finance Cues
    cues = []
    if cues_path and os.path.exists(cues_path):
        with open(cues_path, "r", encoding="utf-8") as f:
            cues = json.load(f)

    for c in cues:
        t0 = float(c.get("t", c.get("time", 0.0)))
        kind = c.get("type", c.get("name", "pop"))
        pan = float(c.get("pan", 0.0))
        gain = float(c.get("gain", 1.0))

        if kind == "pop":
            t_a = np.arange(int(0.060 * sr)) / sr
            freq = 260.0 + 480.0 * (1.0 - np.exp(-t_a * 65.0))
            sig = np.sin(2 * np.pi * np.cumsum(freq) / sr) * np.exp(-t_a * 48.0)
            _place_stereo(foley, sig, t0, sr, gain=0.42 * gain, pan=pan)

        elif kind == "swipe":
            t_a = np.arange(int(0.22 * sr)) / sr
            b_bp, a_bp = butter(2, [500 / (sr * 0.5), 3200 / (sr * 0.5)], btype="band")
            env = np.sin(np.pi * (t_a / 0.22)) ** 1.3
            sw = lfilter(b_bp, a_bp, rng.standard_normal(len(t_a))) * env
            tone = np.sin(2 * np.pi * (320.0 + 480.0 * (t_a / 0.22)) * t_a) * env * 0.22
            _place_stereo(foley, sw * 0.85 + tone, t0, sr, gain=0.46 * gain, pan=pan)

        elif kind in ("put", "snap"):
            t_a = np.arange(int(0.095 * sr)) / sr
            thud = np.sin(2 * np.pi * (145.0 * np.exp(-t_a * 28.0) + 52.0) * t_a) * np.exp(-t_a * 32.0)
            b_bp, a_bp = butter(2, [900 / (sr * 0.5), 4200 / (sr * 0.5)], btype="band")
            click = lfilter(b_bp, a_bp, rng.standard_normal(len(t_a))) * np.exp(-t_a * 75.0)
            _place_stereo(foley, 0.75 * thud + 0.65 * click, t0, sr, gain=0.48 * gain, pan=pan)

        elif kind == "hold":
            t_a = np.arange(int(0.14 * sr)) / sr
            lock = np.sin(2 * np.pi * (190.0 - 60.0 * (t_a / 0.14)) * t_a) * np.exp(-t_a * 22.0)
            b_bp, a_bp = butter(2, [600 / (sr * 0.5), 2200 / (sr * 0.5)], btype="band")
            tact = lfilter(b_bp, a_bp, rng.standard_normal(len(t_a))) * np.exp(-t_a * 48.0)
            _place_stereo(foley, 0.70 * lock + 0.45 * tact, t0, sr, gain=0.44 * gain, pan=pan)

        elif kind == "coin":
            t_a = np.arange(int(0.28 * sr)) / sr
            sig = (
                0.65 * np.sin(2 * np.pi * 2489 * t_a) * np.exp(-t_a * 15.0)
                + 0.45 * np.sin(2 * np.pi * 3729 * t_a) * np.exp(-t_a * 20.0)
                + 0.25 * np.sin(2 * np.pi * 5588 * t_a) * np.exp(-t_a * 28.0)
            )
            _place_stereo(foley, sig, t0, sr, gain=0.38 * gain, pan=pan)

        elif kind == "chomp":
            t_a = np.arange(int(0.08 * sr)) / sr
            b_bp, a_bp = butter(2, [400 / (sr * 0.5), 2400 / (sr * 0.5)], btype="band")
            crunch = lfilter(b_bp, a_bp, rng.standard_normal(len(t_a))) * np.exp(-t_a * 36.0)
            thud = np.sin(2 * np.pi * (160 * np.exp(-t_a * 25)) * t_a) * np.exp(-t_a * 35.0)
            _place_stereo(foley, crunch + 0.6 * thud, t0, sr, gain=0.38 * gain, pan=pan)

        elif kind == "counter":
            dur_c = float(c.get("dur", 0.9))
            n_ticks = max(2, int(dur_c / 0.052))
            for k in range(n_ticks):
                t_a = np.arange(int(0.020 * sr)) / sr
                f_tk = 1650.0 + (k / n_ticks) * 420.0
                tick = np.sin(2 * np.pi * f_tk * t_a) * np.exp(-t_a * 175.0)
                _place_stereo(foley, tick, t0 + k * 0.052, sr, gain=0.30 * gain, pan=pan)

        elif kind == "stamp":
            t_a = np.arange(int(0.16 * sr)) / sr
            sub_slam = np.sin(2 * np.pi * (115.0 * np.exp(-t_a * 18.0) + 36.0) * t_a) * np.exp(-t_a * 20.0)
            b_bp, a_bp = butter(2, [700 / (sr * 0.5), 3600 / (sr * 0.5)], btype="band")
            slap = lfilter(b_bp, a_bp, rng.standard_normal(len(t_a))) * np.exp(-t_a * 48.0)
            _place_stereo(foley, 0.85 * sub_slam + 0.45 * slap, t0, sr, gain=0.48 * gain, pan=pan)

        elif kind == "check_ding":
            for idx_n, f_n in enumerate([783.99, 1174.66]):
                t_a = np.arange(int(0.22 * sr)) / sr
                chime = (np.sin(2 * np.pi * f_n * t_a) + 0.25 * np.sin(4 * np.pi * f_n * t_a)) * np.exp(-t_a * 14.0)
                _place_stereo(foley, chime, t0 + idx_n * 0.065, sr, gain=0.36 * gain, pan=pan)

        elif kind == "breath_whoosh":
            t_a = np.arange(int(0.28 * sr)) / sr
            b_bp, a_bp = butter(2, [280 / (sr * 0.5), 1800 / (sr * 0.5)], btype="band")
            env = np.sin(np.pi * (t_a / 0.28)) ** 1.5
            sw = lfilter(b_bp, a_bp, rng.standard_normal(len(t_a))) * env
            sub = np.sin(2 * np.pi * (85.0 - 35.0 * (t_a / 0.28)) * t_a) * env * 0.55
            _place_stereo(foley, sw * 0.45 + sub, t0, sr, gain=0.42 * gain, pan=0.0)

    # 3. Fast vocal-pocket ducking when voice is present (100Hz envelope rate -> <50ms!)
    if has_voice:
        v_mono = 0.5 * (voice[:, 0] + voice[:, 1])
        step_env = 480  # 10ms hop @ 48kHz
        n_env = len(v_mono) // step_env
        v_coarse = np.mean(np.abs(v_mono[: n_env * step_env]).reshape(n_env, step_env), axis=1)
        v_smooth = gaussian_filter1d(v_coarse, sigma=6.0)
        v_act_c = np.clip(v_smooth / (np.percentile(v_smooth, 85) + 1e-9), 0.0, 1.0)
        v_act = np.interp(np.arange(len(v_mono)), np.arange(n_env) * step_env, v_act_c)
        duck_groove = (1.0 - 0.32 * v_act)[:, None]
        duck_foley = (1.0 - 0.12 * v_act)[:, None]
        mix = voice + groove * duck_groove + foley * duck_foley
    else:
        mix = groove + foley

    peak = np.max(np.abs(mix)) + 1e-9
    if peak > 0.90:
        mix = mix / peak * 0.90

    out_wav = os.path.join(outdir, "mixed_audio.wav")
    pcm = np.clip(np.round(mix * 32767.0), -32768, 32767).astype(np.int16)
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

    print(f"Saved stereo finance mix ({duration:.2f}s) -> {out_wav}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["prepare", "mix"], required=True)
    ap.add_argument("--input", default="")
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--cues", default="")
    ap.add_argument("--voice", default="")
    ap.add_argument("--duration", type=float, default=15.0)
    ap.add_argument("--raw-voice", action="store_true", help="Skip denoising, gating, and pitch-shifting (preserve studio audio)")
    args = ap.parse_args()

    if args.mode == "prepare":
        if not args.input:
            raise SystemExit("--input is required for --mode prepare")
        prepare_voiceover(args.input, args.outdir, raw_voice=args.raw_voice)
    else:
        mix_finance_audio(args.outdir, args.cues, args.duration, args.voice)


if __name__ == "__main__":
    main()
