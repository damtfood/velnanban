"""Folder-ல் உள்ள file-கள் கடைசி version-ஆ என்று பார்க்கும்."""
import hashlib, pathlib
FILES = {'app.py': '3c24f9407a6e9cfa3512e6290dd953b5b8b12bf2faf12b04a78e1c90e2652fe2', 'boot.py': 'c3d2933704b65aaf48d5e55992da96b08acc5a5b7d339e3c4514ce389d128005', 'keys.py': '335f8cdd10c0080e57bc13096aacc99e0a10b954a5c77ef669c2f0118b51f4b7', 'brand.py': '5d79802cf0404f5cbbb6964134b2e96047c8347a734ebf0a4cedf419c328075b', 'preopen.py': 'dd661d421aefb60b9d20bbfa5de4c52553a7a93ff83ba7ee202c557f4c5ab99a', 'forecast.py': '7869bbd57ecae523d608b7a132663f082f582435c33f50427a13bfadd52e8741', 'fast.py': 'a9b6a426b5f691583a09496ace06c3ed34b768a737187054c73c30d210612335', 'ai.py': 'ec46961ecfc1558ea7cb9417ae2508d6c69b4ed4a7b6ee4643ce2ff8ad05dde5', 'engine.py': 'ba165b3065c624f71ee57723370c7c09d707f4020a5e73eaf3c4c7b94669ee38', 'brain.py': '38ce9627414f44d7359e2f4709a210d11737c305838bd8dd9c1d7ba3ebd0bbe4', 'analysis.py': '2574c8e86c09536da133b4d62c32241654a6556b4d7ce6293bb4c7d73eb76ded', 'petwin.py': 'ae080e369460ce22ba1a20f344fa13e1cff45aa8336d132830f3d0fd7c9af42b', 'angel.py': '796fd6a3e9870c56261c89a4aafc61012ea540ef1e97092edcc757e80ac67a95', 'kite.py': 'ee75a552360bd294a694051a279cac3a27469e7428d2e767a0d2861bb8a27851', 'startup.py': '7ce924cc13cfc699e3b3bcbab5251def218ac0d0307a9b69807e74b1b04bc35a', 'lock.py': '6eae24fb39ba417170fb9cb5405deffaf9709b23f873c49887741befe3b70ecd', 'ui/index.html': '376601d0d20b8a3a0e9db4954633265e99e801dd8a4fb555a64ebefa4ff67379', 'ui/pet.html': '19ebb34401947b5a857a154c12a2195817ac0eea047a8bb0cac17bcd40d598d8', 'ui/assets/buddy.js': '6e5083d750dd16266f7d717121b4415524c70c9941fde33b287977d7dcc56067', 'requirements.txt': 'f2c3c25d1d9e9535519f8d6fb292c260f9275079b3a5075bd399f68dd4ab7b2e', 'run.bat': '532c5617bd9fccbd28388b80f96f46d199019199692e28ea7f2ea322c542b23a'}
ROOT = pathlib.Path(__file__).parent
bad = 0
for name, want in FILES.items():
    p = ROOT / name
    got = hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() if p.exists() else None
    status = "OK" if got == want else ("MISSING" if got is None else "OLD / CHANGED")
    bad += status != "OK"
    print(f"{status:14} {name}")
print("\nALL UPDATED" if not bad else f"\n{bad} FILE UPDATE AAGALA")
