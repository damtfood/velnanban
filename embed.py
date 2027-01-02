"""Build நேரத்தில்: GEMINI_KEY (GitHub secret) -> _embedded.py. இது மறைப்பு மட்டும், பாதுகாப்பான encryption அல்ல."""
import os, secrets
from pathlib import Path

key = os.environ.get("GEMINI_KEY", "").strip().encode()
pad = secrets.token_bytes(len(key))
Path(__file__).with_name("_embedded.py").write_text(
    f"PAD = {pad!r}\nDATA = {bytes(a ^ b for a, b in zip(key, pad))!r}\n", encoding="utf-8")
print("embedded" if key else "no GEMINI_KEY: manual key only")
