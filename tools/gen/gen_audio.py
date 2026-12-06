"""Synthetic site audio: the 4 Dec site walk and the storekeeper's voice notes (ElevenLabs).

    python tools/gen/gen_audio.py            # generate missing takes (CHARGED), then assemble (free)
    python tools/gen/gen_audio.py --assemble # assemble only, never calls ElevenLabs

Every ElevenLabs take is paid for, so each one is saved once under assets/voice_takes/ (committed)
and never requested again if it exists. Voices are ElevenLabs library voices, not real people's;
speakers are identified by role only. Output: evidence/kestrel-dc1/audio/*.m4a, plus
tools/gen/audio_manifest.json with the exact start/end of every line (truth side; the agent never reads it).
"""
import json, os, subprocess, sys, urllib.request, wave
import numpy as np

import spec as S

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TAKES = os.path.join(ROOT, "assets", "voice_takes")
OUT = os.path.join(ROOT, "evidence", "kestrel-dc1", "audio")
FF = r"C:\Users\arya2\Arya Code\videoCreation\node_modules\@remotion\compositor-win32-x64-msvc\ffmpeg.exe"
SR = 22050
MODEL = "eleven_v4"
VOICE = {"PM": "BpHR2xqius01V38lkvV9",    # Ritika (library voice), role PM-01
         "SUP": "Qc0h5B5Mqs8oaH4sFZ9X",   # Sagar (library voice), role SUP-02
         "STK": "pt0Iailp6NXMdRw1n3c5"}   # Adik M (library voice), role STK-03
# Hindi notes are sent to TTS in Devanagari so they are pronounced properly.
DEVANAGARI = {
    "VN_2026-12-05_1140": "पोलर काइनेटिक्स की गाड़ी आई थी। टिकट पे चार पंप लिखा है, लेकिन सिर्फ़ तीन पंप आए हैं। तीनों स्टोर बे सी में रख दिए हैं।",
    "VN_2026-12-04_1335": "एरोफ़्लक्स के दो क्रा यूनिट आए हैं, डेटा हॉल दो में उतार दिए। बाकी दो बाद में आएँगे, ऐसा ड्राइवर बोल रहा था।",
    "VN_2026-12-02_1615": "वोल्टारिस का मेन स्विचबोर्ड रिगर्स ने स्टोर बे ए से निकाल के लेवल दो के इलेक्ट्रिकल रूम में रख दिया।",
    "VN_2026-12-06_1010": "फ़ायर पंप रूम में अभी तक कोई पंप नहीं आया। स्टोर में भी फ़ायर पंप का कोई क्रेट नहीं है।",
}


def key():
    for line in open(os.path.join(ROOT, ".env"), encoding="utf-8"):
        k, _, v = line.strip().partition("=")
        if k == "ELEVENLABS_API_KEY":
            return v.strip().strip('"')
    sys.exit("ELEVENLABS_API_KEY missing from .env")


def take(name, voice, text, allow_charge):
    path = os.path.join(TAKES, name + ".mp3")
    if os.path.exists(path):
        return path
    if not allow_charge:
        sys.exit(f"missing take {name}; run without --assemble to generate it (charged)")
    os.makedirs(TAKES, exist_ok=True)
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_128",
        data=json.dumps({"text": text, "model_id": MODEL}).encode(),
        headers={"xi-api-key": key(), "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        audio = r.read()
    open(path, "wb").write(audio)   # saved before anything else can fail
    print(f"  generated {name} ({len(text)} chars)")
    return path


def load(path):
    raw = subprocess.run([FF, "-loglevel", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "wav", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw[44:], dtype=np.int16).astype(np.float32) / 32768


def ambience(n, seed, level=0.012):
    rng = np.random.default_rng(seed)
    brown = np.cumsum(rng.normal(0, 1, n)); brown -= np.convolve(brown, np.ones(2000) / 2000, "same")
    brown /= (np.abs(brown).max() + 1e-9)
    hum = 0.25 * np.sin(2 * np.pi * 50 * np.arange(n) / SR)
    return level * (brown + hum)


def write_m4a(sig, name):
    """Writes a recording once. An existing file is kept byte for byte (its noise bed is random), so
    adding a new note never changes the ones already in the pack."""
    os.makedirs(OUT, exist_ok=True)
    if os.path.exists(os.path.join(OUT, name + ".m4a")) and "--rewrite" not in sys.argv:
        return os.path.join(OUT, name + ".m4a")
    tmp = os.path.join(ROOT, ".cache", name + ".wav")
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    pcm = (np.clip(sig, -1, 1) * 32767).astype(np.int16)
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    dst = os.path.join(OUT, name + ".m4a")
    subprocess.run([FF, "-loglevel", "error", "-y", "-i", tmp, "-c:a", "aac", "-b:a", "64k", "-f", "mp4",
                    "-metadata", f"comment={S.FICTIONAL}; synthetic voices", dst], check=True)
    return dst


def main():
    charge = "--assemble" not in sys.argv
    manifest = {"walk": {"file": "audio/WALK_2026-12-04_1400.m4a", "lines": []}, "voice_notes": []}
    rng = np.random.default_rng(4)
    parts, t = [np.zeros(int(1.2 * SR), np.float32)], 1.2
    for i, (who, line) in enumerate(S.WALK, 1):
        clip = load(take(f"walk_{i:02d}_{who}", VOICE[who], line, charge))
        gain = 0.85 if who == "PM" else 0.6   # the phone is in the PM's pocket; the super is further away
        manifest["walk"]["lines"].append({"n": i, "speaker": {"PM": S.PROJECT["pm"], "SUP": S.PROJECT["super"]}[who],
                                          "start": round(t, 2), "end": round(t + len(clip) / SR, 2), "text": line})
        gap = float(rng.uniform(0.5, 1.3)) + (3.0 if line.startswith(("Up to", "Okay. Data hall", "Fine. Electrical")) else 0)
        parts += [clip * gain, np.zeros(int(gap * SR), np.float32)]
        t += len(clip) / SR + gap
    walk = np.concatenate(parts)
    walk = walk + ambience(len(walk), 1)
    write_m4a(walk, "WALK_2026-12-04_1400")
    for stem, when, lang, line in S.VOICE_NOTES:
        who = getattr(S, "VOICE_SPEAKER", {}).get(stem, "STK")
        clip = load(take(stem, VOICE[who], DEVANAGARI.get(stem, line), charge))
        sig = np.concatenate([np.zeros(int(0.4 * SR), np.float32), clip * 0.8, np.zeros(int(0.5 * SR), np.float32)])
        sig = sig + ambience(len(sig), hash(stem) % 1000, 0.02)
        write_m4a(sig, stem)
        manifest["voice_notes"].append({"file": f"audio/{stem}.m4a", "when": when, "lang": lang,
                                        "speaker": S.PROJECT["super" if who == "SUP" else "storekeeper"], "text": line,
                                        "duration": round(len(sig) / SR, 2)})
    json.dump(manifest, open(os.path.join(os.path.dirname(__file__), "audio_manifest.json"), "w", encoding="utf-8"),
              indent=1, ensure_ascii=False)
    print(f"walk {t/60:.1f} min; voice notes {len(S.VOICE_NOTES)}")
    p4 = next(l for l in manifest["walk"]["lines"] if "Approved" in l["text"])
    print("P4 decision line at", f"{int(p4['start']//60):02d}:{p4['start']%60:05.2f}")


if __name__ == "__main__":
    main()
