"""Build-நேரத்தில் மட்டும் ஓடும். Vel Nanban-ன் AI persona text (rules_src.template)-ஐயும்
strategy constants (rules_src.STRATEGY)-ஐயும் XOR pad-ஆல் மறைத்து rules_enc.py-ஆக எழுதும்;
embed.py-ஆல் Gemini key-ஐ மறைப்பது போல இதே அளவு பாதுகாப்பு (obfuscation, true encryption அல்ல).
ai.py, engine.py rules_enc இருந்தால் அதையே பயன்படுத்தும்; இல்லையென்றால் rules_src (plain) - dev-க்கு.
git-ல் rules_enc.py commit ஆகாது (.gitignore); ஒவ்வொரு build-லும் புதிதாக உருவாகும்."""
import marshal, secrets
from pathlib import Path
import rules_src

blob = marshal.dumps((rules_src.template.__code__, rules_src.STRATEGY))
pad = secrets.token_bytes(len(blob))
enc = bytes(a ^ b for a, b in zip(blob, pad))
Path(__file__).with_name("rules_enc.py").write_text(
    "import marshal\n"
    f"_PAD = {pad!r}\n"
    f"_ENC = {enc!r}\n"
    "_CODE, STRATEGY = marshal.loads(bytes(a ^ b for a, b in zip(_ENC, _PAD)))\n"
    "template = type(lambda: 0)(_CODE, globals())\n",
    encoding="utf-8")
print("rules_enc.py written:", Path(__file__).with_name("rules_enc.py").stat().st_size, "bytes")
