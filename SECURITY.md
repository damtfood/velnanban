# Vel Nanban — Reverse-engineering protection (unmai நிலை)

**100% clone/reverse-engineer முடியாது என்று யாரும் உறுதி தர முடியாது.** இங்கே இருப்பது
"கடினமாக்குவது" (raise the bar), "முழுவதுமாக தடுப்பது" அல்ல — customer-ன் PC-ல் ஓடும் எந்த
desktop app-க்கும் இதுதான் உண்மை.

## இப்போது இருக்கும் பாதுகாப்பு அடுக்குகள்

1. **Nuitka native build** (`build_protected` job, `.github/workflows/build.yml`):
   Python code C-ஆக மாறி, அதிலிருந்து `VelNanban.exe` (native machine code) build ஆகிறது.
   பழைய PyInstaller build வெறும் `.pyc` bundle — அதை `uncompyle6` போன்ற tool-ஆல் சுலபமாக
   almost-original Python-ஆக திரும்ப மாற்றலாம். Nuitka build-ஐ அப்படி செய்ய முடியாது;
   testing-ல் function பெயர்களும், string literal-களும் கூட `strings` / raw byte scan-ல்
   தெரியவில்லை. C-level decompile (Ghidra/IDA) மூலம் ஒரு திறமையான நபர் logic-ஐ படிக்க
   முடியும் — ஆனால் அது நாட்கள்/வாரங்கள் effort, ஒரு .py file-ஐ notepad-ல் திறப்பது அல்ல.
2. **AI persona + trading rule constants encrypt** (`protect.py` → `rules_enc.py`):
   build செய்யும்போது மட்டும் உருவாகும் file; git-ல் commit ஆகாது (`.gitignore`).
   Gemini system prompt, strategy ATR multiple/trade limits ஆகியவை plain text-ஆக
   binary-ல் இருக்காது. இது encryption அல்ல, **obfuscation** (key + data ஒரே கட்டில்
   இருக்கும்) — Gemini key-க்கு ஏற்கனவே இருக்கும் `embed.py` scheme-ஐ பின்பற்றுகிறது.
3. **`license_store.py`**: trial/subscription logic app-க்குள்ளேயே இருக்கிறது, எனவே
   இதையும் Nuitka compile செய்யும்போது மறைக்கிறது — ஆனால் server-side check இல்லாததால்
   binary-patch செய்து force-unlock செய்ய தீர்மானமுள்ளவர் முயற்சி செய்யலாம்.

## இது தீர்க்காதவை (உண்மையாகவே இருக்கும் வரம்புகள்)

- **Cloud-ல் server வைக்காமல் 100% piracy-proof பண்ண முடியாது.** Strongest approach:
  trading logic, Gemini key ஆகியவற்றை உங்கள் சொந்த server-ல் வைத்து, app அதை API-ஆக
  அழைக்கும்படி மாற்றுவது. அப்போ app decompile ஆனாலும் logic server-ல் பாதுகாப்பா இருக்கும்
  (subscription-ஐயும் உண்மையில் force பண்ண முடியும்). இது பெரிய architecture மாற்றம்;
  வேணும்னா தனியா செய்யலாம்.
- **UI/screenshot copy, "re-implement from scratch"** ஆகியவற்றை எந்த code protection-ம்
  தடுக்காது. அதற்கு trademark/copyright (உங்க பெயர், logo, "Vel Nanban" brand) தான் பாதுகாப்பு.
- Windows Defender/AV reverse-engineer செய்யாது, ஆனால் unknown publisher Nuitka .exe-ஐ
  false-positive flag செய்யக்கூடும் — முன்பே `VB Civil Solution` app-க்கு பார்த்த Defender
  fix போல, code-signing certificate வாங்குவது நல்லது (paid).

## Build ஆர்டர்

`build_protected` job: `protect.py` (rules_enc.py உருவாக்கு) → Nuitka compile. secrets-ல்
`GEMINI_KEY` இருந்தால் அதுவும் அதே build-ல் embed ஆகும் (`embed.py`, already existing).
