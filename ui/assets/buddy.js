// வேல் நண்பன் — Realistic 3D-Shaded Sacred Golden Vel (வேல்) Companion
// Metallic burnished gold blade with live light-sweep sheen, ornate collar, Vibhuti & Kumkumam,
// iridescent peacock feather, fluttering crimson ribbon, divine rotating halo, floating golden embers,
// mood-reactive aura, autonomous living animations & mini voice waveform indicator!
const $ = id => document.getElementById(id);

const QUIPS_TA = [
  "வெற்றி வேல்! ✨",
  "முருகன் துணை!",
  "பொறுமையா இருடா!",
  "SL மறக்காதே!",
  "நல்ல chance வரும்!",
  "தண்ணி குடிச்சியா?",
  "Cool ஆ இருடா!",
  "அரோகரா! 🙏",
];
const QUIPS_EN = [
  "Vetri Vel! ✨",
  "Murugan is with you!",
  "Stay patient, macha!",
  "Never skip SL!",
  "Clean setup coming!",
  "Drink some water!",
  "Stay calm & focused!",
  "Arogara! 🙏",
];

const ACTS_TA = {
  gleam: "✨ வேல் மின்னுகிறது",
  bless: "🔱 அருள் ஒளி வீசுகிறது",
  breathe: "🪷 அமைதியா மிதக்கிறது",
  sway: "🦚 மயிலிறகு அசைகிறது",
  spin: "🌟 3D சுழல் ஒளி",
  velPulse: "⚡ சிக்னல் கவனம்!",
  nod: "👀 சார்ட் கவனிக்கிறது",
  shake: "⚠ எச்சரிக்கை!",
  rest: "🙏 அமைதியா தியானம்",
};
const ACTS_EN = {
  gleam: "✨ Blade gleaming",
  bless: "🔱 Divine blessing",
  breathe: "🪷 Serene levitation",
  sway: "🦚 Feather swaying",
  spin: "🌟 3D golden turn",
  velPulse: "⚡ Signal watch!",
  nod: "👀 Watching the chart",
  shake: "⚠ Caution!",
  rest: "🙏 Peaceful glow",
};

const AURA_COLORS = {
  love:  ["#fff6c4", "#f5be42", "#c97a08"],
  happy: ["#fff9cf", "#ffd24d", "#e69412"],
  alert: ["#e6fff3", "#38e8a2", "#0f9c65"],
  angry: ["#ffd6d6", "#ff5c6e", "#b0182b"],
  calm:  ["#fff5d1", "#ecc154", "#9e6e0e"],
  sad:   ["#e6f0ff", "#7fa8e8", "#2d5799"],
  sleep: ["#eef0ff", "#9ea6c4", "#444c6b"],
};

const getLang = () => (window.curLang || prefs.lang || "ta");

let _svgSeq = 0;
function face(mood = "love") {
  const pose = "stand";
  return `<img class="vel-real mood-${mood}" src="/assets/pet-${pose}.webp" alt="முருகன்" style="width:100%;height:100%;object-fit:contain">`;
}
function oldVel(mood) {
  const id = `vl${++_svgSeq}`;
  const [ac1, ac2, ac3] = AURA_COLORS[mood] || AURA_COLORS.love;
  const clipId = `${id}bclip`;

  return `<svg class="vel-real mood-${mood}" viewBox="0 0 160 212" width="100%" height="100%" aria-label="Sacred Golden Vel ${mood}">
  <defs>
    <!-- Divine Prabhamandala Aura -->
    <radialGradient id="${id}halo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="${ac1}" stop-opacity=".92"/>
      <stop offset="38%" stop-color="${ac2}" stop-opacity=".46"/>
      <stop offset="70%" stop-color="${ac3}" stop-opacity=".16"/>
      <stop offset="100%" stop-color="${ac3}" stop-opacity="0"/>
    </radialGradient>

    <!-- Photorealistic Burnished Gold (Left bevel) -->
    <linearGradient id="${id}gL" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#fff8d4"/>
      <stop offset="28%" stop-color="#f7c84d"/>
      <stop offset="68%" stop-color="#c98412"/>
      <stop offset="100%" stop-color="#7d4a04"/>
    </linearGradient>

    <!-- Photorealistic Burnished Gold (Right bevel for real 3D knife ridge!) -->
    <linearGradient id="${id}gR" x1="100%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#ffe794"/>
      <stop offset="34%" stop-color="#d49118"/>
      <stop offset="72%" stop-color="#8c5406"/>
      <stop offset="100%" stop-color="#f5c956"/>
    </linearGradient>

    <!-- Ornate Gold Collar & Shaft -->
    <linearGradient id="${id}shaft" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#784605"/>
      <stop offset="28%" stop-color="#ffe794"/>
      <stop offset="52%" stop-color="#fff8d4"/>
      <stop offset="78%" stop-color="#c47e0e"/>
      <stop offset="100%" stop-color="#5e3604"/>
    </linearGradient>

    <!-- Crimson Silk Ribbon -->
    <linearGradient id="${id}rib" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#ff3b4f"/>
      <stop offset="60%" stop-color="#bd1527"/>
      <stop offset="100%" stop-color="#6e0914"/>
    </linearGradient>

    <!-- Iridescent Peacock Feather -->
    <linearGradient id="${id}pf" x1="0%" y1="100%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#074d3d"/>
      <stop offset="45%" stop-color="#119c70"/>
      <stop offset="85%" stop-color="#40cf7e"/>
      <stop offset="100%" stop-color="#8df596"/>
    </linearGradient>
    <radialGradient id="${id}peye" cx="45%" cy="40%" r="60%">
      <stop offset="0%" stop-color="#ffe87a"/>
      <stop offset="28%" stop-color="#28b8e0"/>
      <stop offset="62%" stop-color="#174bb8"/>
      <stop offset="100%" stop-color="#0a1638"/>
    </radialGradient>

    <!-- Diagonal Metallic Light Sweep -->
    <linearGradient id="${id}sweep" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="45%" stop-color="#fffbe0" stop-opacity=".08"/>
      <stop offset="50%" stop-color="#ffffff" stop-opacity=".85"/>
      <stop offset="55%" stop-color="#fffbe0" stop-opacity=".08"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0"/>
    </linearGradient>

    <!-- Outer Blade Glow -->
    <filter id="${id}glow" x="-45%" y="-45%" width="190%" height="190%">
      <feGaussianBlur stdDeviation="3.2" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>

    <clipPath id="${clipId}">
      <path d="M80 18 C92 40 118 66 114 97 C111 119 96 128 80 128 C64 128 49 119 46 97 C42 66 68 40 80 18Z"/>
    </clipPath>
  </defs>

  <!-- Divine Prabhamandala Halo + Rotating Sun Rays -->
  <g class="v-halo-grp">
    <circle class="v-halo" cx="80" cy="76" r="64" fill="url(#${id}halo)"/>
    <circle class="v-ring" cx="80" cy="76" r="46" fill="none" stroke="${ac2}" stroke-width=".9" stroke-dasharray="3 5" opacity=".6"/>
    <g class="v-rays" opacity=".5">
      <path d="M80 4 L82.5 22 L77.5 22Z M80 148 L82.5 130 L77.5 130Z
               M8 76 L26 73.5 L26 78.5Z M152 76 L134 73.5 L134 78.5Z
               M29 25 L43 37 L40 40Z M131 25 L117 37 L120 40Z
               M29 127 L43 115 L40 112Z M131 127 L117 115 L120 112Z" fill="${ac1}"/>
    </g>
  </g>

  <!-- Floating Ground Shadow -->
  <ellipse class="v-shadow" cx="80" cy="202" rx="22" ry="4.5" fill="#04060c" opacity=".55"/>

  <!-- Main Levitating Sacred Golden Vel Assembly -->
  <g class="v-assembly">
    <!-- Swaying Realistic Iridescent Peacock Feather behind collar -->
    <g class="v-feather">
      <path d="M84 126 Q116 98 134 62" stroke="#188c66" stroke-width="1.3" fill="none" opacity=".9"/>
      <path d="M90 122 C110 92 128 60 138 56 C140 76 126 108 94 126Z" fill="url(#${id}pf)" opacity=".92"/>
      <!-- Delicate feather barb streaks -->
      <path d="M106 106 L128 84 M112 96 L133 74 M102 114 L122 94" stroke="#8df596" stroke-width=".6" opacity=".55"/>
      <!-- Iridescent Peacock Ocellus Eye -->
      <ellipse cx="127" cy="70" rx="8.5" ry="11.2" fill="url(#${id}peye)" transform="rotate(32 127 70)"/>
      <ellipse cx="127" cy="70" rx="4" ry="5.5" fill="#091536" transform="rotate(32 127 70)"/>
      <circle cx="125" cy="67" r="1.6" fill="#fff"/>
    </g>

    <!-- Fluttering Crimson Silk Sacred Ribbon -->
    <g class="v-ribbon">
      <path d="M72 134 Q54 146 58 164 Q64 156 76 140Z" fill="url(#${id}rib)" stroke="#5c0812" stroke-width=".5"/>
      <path d="M88 134 Q102 148 97 166 Q91 156 84 140Z" fill="url(#${id}rib)" stroke="#5c0812" stroke-width=".5"/>
    </g>

    <!-- Turned 3D Brass Shaft (Dandam) -->
    <rect x="75.2" y="132" width="9.6" height="63" rx="3" fill="url(#${id}shaft)" stroke="#5c3504" stroke-width=".6"/>
    <!-- Decorative shaft rings -->
    <rect x="73.2" y="148" width="13.6" height="3.2" rx="1.6" fill="url(#${id}shaft)" stroke="#5c3504" stroke-width=".5"/>
    <rect x="73.2" y="176" width="13.6" height="3.2" rx="1.6" fill="url(#${id}shaft)" stroke="#5c3504" stroke-width=".5"/>
    <ellipse cx="80" cy="195" rx="6.2" ry="3.2" fill="url(#${id}shaft)" stroke="#5c3504" stroke-width=".5"/>

    <!-- Ornate Multi-Tiered Collar (Kundu) with Ruby Gems -->
    <path d="M62 126 Q80 120 98 126 L94 137 Q80 142 66 137 Z" fill="url(#${id}shaft)" stroke="#6e4105" stroke-width=".7"/>
    <rect x="65" y="125" width="30" height="4.2" rx="2.1" fill="url(#${id}rib)"/>
    <circle cx="80" cy="131.5" r="2.8" fill="#e01e36" stroke="#ffe794" stroke-width=".8"/>
    <circle cx="71" cy="131" r="1.7" fill="#18b888" stroke="#ffe794" stroke-width=".5"/>
    <circle cx="89" cy="131" r="1.7" fill="#18b888" stroke="#ffe794" stroke-width=".5"/>

    <!-- SCULPTED 3D LEAF-SHAPED GOLDEN VEL BLADE -->
    <g class="v-blade" filter="url(#${id}glow)">
      <!-- Left metallic bevel -->
      <path d="M80 18 C68 40 42 66 46 97 C49 119 64 128 80 128 L80 18Z" fill="url(#${id}gL)" stroke="#7a4904" stroke-width=".7"/>
      <!-- Right metallic bevel -->
      <path d="M80 18 C92 40 118 66 114 97 C111 119 96 128 80 128 L80 18Z" fill="url(#${id}gR)" stroke="#7a4904" stroke-width=".7"/>
      <!-- Sharp gleaming center spine ridge -->
      <line x1="80" y1="20" x2="80" y2="125" stroke="#fff9d6" stroke-width="1.35" opacity=".72"/>
      <!-- Subtle inner engraved contour -->
      <path d="M80 34 C72 52 54 71 57 96 C59 111 69 119 80 119 C91 119 101 111 103 96 C106 71 88 52 80 34Z"
            fill="none" stroke="#fff0a8" stroke-width=".6" opacity=".42"/>
      <!-- Glossy curved reflection on left cheek -->
      <ellipse cx="64" cy="79" rx="7" ry="20" fill="#fff" opacity=".24" transform="rotate(24 64 79)"/>

      <!-- REALISTIC DIAGONAL METALLIC LIGHT SWEEP -->
      <g clip-path="url(#${clipId})">
        <rect class="v-sheen" x="-50" y="10" width="38" height="130" fill="url(#${id}sweep)" transform="rotate(22 80 72)"/>
      </g>

      <!-- Sacred Vibhuti (3 crisp white stripes) + Crimson Kumkumam + Chandanam -->
      <g stroke="#ffffff" stroke-width="2.1" stroke-linecap="round" opacity=".95">
        <path d="M64 68 Q80 65.5 96 68"/>
        <path d="M62 73 Q80 70.5 98 73"/>
        <path d="M65 78 Q80 75.5 95 78"/>
      </g>
      <circle cx="80" cy="73" r="4.2" fill="#d91b32" stroke="#ffe599" stroke-width=".7"/>
      <circle cx="80" cy="78.8" r="1.7" fill="#ffe17d"/>
    </g>

    <!-- Radiant Diamond Tip Flare -->
    <polygon class="v-spark" points="80,4 82.6,13.5 92,16 82.6,18.5 80,28 77.4,18.5 68,16 77.4,13.5" fill="#fffce0" filter="url(#${id}glow)"/>
    <circle class="v-spark" cx="80" cy="16" r="3.4" fill="#ffffff"/>
  </g>
</svg>`;
}

let lastMsg = -1, player = null, lastTalkState = null, isSpeaking = false;
let prefs = { volume: 90, mute: false, lang: "ta" };
const loud = () => prefs.mute ? 0 : (prefs.volume ?? 90) / 100;

function updateWave() {
  const w = $("vwave");
  if (!w) return;
  const listening = Boolean(window._lastEar === "listen");
  const active = isSpeaking || listening;
  w.classList.toggle("on", active);
  w.classList.toggle("listen", listening && !isSpeaking);
  const lbl = w.querySelector(".vw-lbl");
  if (lbl) {
    lbl.textContent = listening && !isSpeaking
      ? (getLang() === "en" ? "Listening" : "கேக்குறேன்")
      : isSpeaking
      ? (getLang() === "en" ? "Speaking" : "பேசுகிறேன்")
      : "";
  }
}

function talking(on) {
  isSpeaking = Boolean(on);
  $("buddy")?.classList.toggle("talk", isSpeaking);
  updateWave();
  if (lastTalkState === isSpeaking) return;
  lastTalkState = isSpeaking;
  post("/api/prefs", { talking: isSpeaking }).catch(() => {});
}

function fallbackVoice(text) {
  if (!window.speechSynthesis) return;
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  const lang = /[\u0b80-\u0bff]/.test(text) ? "ta" : "en", list = speechSynthesis.getVoices();
  if (list.length && !list.some(v => v.lang.startsWith(lang)) && $("heard"))
    $("heard").textContent = "🔇 Online குரல் வரல; Windows-ல் " + (lang === "ta" ? "Tamil" : "English") + " voice இல்லை. Internet பாரு.";
  u.lang = /[\u0b80-\u0bff]/.test(text) ? "ta-IN" : "en-IN";
  u.rate = 0.98;
  u.pitch = 1.04;
  u.volume = loud();
  u.onstart = () => talking(true);
  u.onend = () => talking(false);
  u.onerror = () => talking(false);
  speechSynthesis.speak(u);
}

// குரல் மாட்டிக்கொண்டால் 8 விநாடியில் விடுவி
let lastPos = -1, stuck = 0, synth = 0;
setInterval(() => {
  if (player && !player.paused && !player.ended) {
    stuck = player.currentTime === lastPos ? stuck + 1 : 0;
    lastPos = player.currentTime;
    if (stuck >= 8) { player.pause(); player = null; talking(false); stuck = 0; }
  } else stuck = 0;
  synth = window.speechSynthesis?.speaking ? synth + 1 : 0;
  if (synth >= 45) { speechSynthesis.cancel(); talking(false); synth = 0; }
}, 1000);

function play(msg) {
  if (player) { player.pause(); player = null; }
  window.speechSynthesis?.cancel();
  if (loud() <= 0) return;
  if (msg.muted) return;
  if (!msg.audio) return fallbackVoice(msg.text);
  player = new Audio(msg.audio);
  player.volume = loud();
  player.onpause = () => talking(false);
  player.onplay = () => talking(true);
  player.onended = () => talking(false);
  const mine = player;   // பழைய செய்தி, புதியதன் மேல் பேசக்கூடாது
  const retry = () => { if (player === mine) { player = null; fallbackVoice(msg.text); } };
  player.onerror = retry;
  player.play().catch(retry);
}

// Photoreal GPU-accelerated Vel animations + diagonal light-sweep sheen + mini voice wave
document.head.insertAdjacentHTML("beforeend", `<style>
#buddy{position:relative;overflow:visible!important}
.vel-real{transform-origin:50% 90%;cursor:pointer;will-change:transform;filter:drop-shadow(0 10px 22px rgba(245,190,66,.26))}
.v-rays{transform-box:fill-box;transform-origin:center;animation:vSpin 24s linear infinite}
.v-ring{transform-box:fill-box;transform-origin:center;animation:vSpinRev 34s linear infinite}
.v-halo{transform-box:fill-box;transform-origin:center;animation:vHalo 3.4s ease-in-out infinite}
.v-spark{transform-box:fill-box;transform-origin:center;animation:vTwinkle 1.6s ease-in-out infinite}
.v-feather{transform-box:fill-box;transform-origin:84px 126px;animation:vFeather 3.8s ease-in-out infinite}
.v-ribbon{transform-box:fill-box;transform-origin:80px 134px;animation:vRibbon 2.4s ease-in-out infinite}
.v-assembly{transform-box:fill-box;transform-origin:80px 190px;animation:vFloat 3.6s ease-in-out infinite}
.v-shadow{transform-box:fill-box;transform-origin:center;animation:vShadow 3.6s ease-in-out infinite}
.v-sheen{animation:vSheen 4.4s ease-in-out infinite}

#buddy.talk .v-blade{animation:vTalkPulse .42s ease-in-out infinite alternate}
#buddy.talk .v-halo{animation:vAuraTalk .65s ease-in-out infinite alternate}
#buddy.talk .v-spark{animation:vSparkTalk .32s ease-in-out infinite alternate}
#buddy.talk .vel-real{filter:drop-shadow(0 0 28px rgba(255,216,102,.65))}

#buddy.gleam .v-sheen{animation:vSheenFast 1.2s ease-in-out 2}
#buddy.bless .v-assembly{animation:vBlessLift 1.3s ease-out 1}
#buddy.bless .v-halo{animation:vAuraBurst 1.3s ease-out 1}
#buddy.velPulse .v-blade{animation:vAlertFlash .5s ease-in-out 3}
#buddy.velPulse .v-halo{animation:vAuraBurst .5s ease-in-out 3}
#buddy.sway .v-assembly{animation:vSway 2.4s ease-in-out 1}
#buddy.spin .v-assembly{animation:vTurn3D 1.15s ease-in-out 1}
#buddy.nod .v-assembly{animation:vNod 1s ease-in-out 1}
#buddy.shake .v-assembly{animation:vShake .12s linear 7}
#buddy.rest .v-assembly{animation:vRest 3.2s ease-in-out 1}

.m-fx{position:absolute;inset:0;pointer-events:none;overflow:visible;z-index:3}
.m-pt{position:absolute;font-size:12px;animation:mFloatUp 1.6s ease-out forwards;filter:drop-shadow(0 0 6px #ffd966)}
.m-quip{position:absolute;top:-20px;left:50%;transform:translateX(-50%);background:#131b32f2;border:1px solid #e8c15f;color:#ffe9a8;
  font-size:11px;font-weight:700;padding:3px 10px;border-radius:12px;white-space:nowrap;z-index:6;pointer-events:none;
  animation:mQuipPop 2s ease-out forwards;box-shadow:0 4px 14px #000a}
#petAct{font-size:11px;color:#d6be86;text-align:center;min-height:16px;opacity:.9;margin-top:2px}

/* Sleek mini voice waveform indicator */
#vwave{display:flex;align-items:center;justify-content:center;gap:6px;height:20px;margin:4px auto 0;opacity:0;transition:opacity .25s ease;pointer-events:none}
#vwave.on{opacity:1}
#vwave .vw-bars{display:flex;align-items:center;gap:2.5px;height:14px}
#vwave .vw-bars i{display:block;width:3px;height:4px;border-radius:3px;background:linear-gradient(180deg,#fff0a8,#e8a92b);box-shadow:0 0 6px rgba(245,193,66,.55)}
#vwave.listen .vw-bars i{background:linear-gradient(180deg,#8bffc7,#22d38a);box-shadow:0 0 6px rgba(34,211,138,.55)}
#vwave.on .vw-bars i:nth-child(1){animation:vwBar .55s ease-in-out infinite}
#vwave.on .vw-bars i:nth-child(2){animation:vwBar .48s .1s ease-in-out infinite}
#vwave.on .vw-bars i:nth-child(3){animation:vwBar .42s .2s ease-in-out infinite}
#vwave.on .vw-bars i:nth-child(4){animation:vwBar .52s .06s ease-in-out infinite}
#vwave.on .vw-bars i:nth-child(5){animation:vwBar .6s .15s ease-in-out infinite}
#vwave .vw-lbl{font-size:10px;font-weight:700;letter-spacing:.4px;color:#f5d887;text-transform:uppercase}
#vwave.listen .vw-lbl{color:#5ef2b6}

@keyframes vwBar{0%,100%{height:3px;opacity:.65}50%{height:14px;opacity:1}}
@keyframes vSpin{to{transform:rotate(360deg)}}
@keyframes vSpinRev{to{transform:rotate(-360deg)}}
@keyframes vHalo{50%{transform:scale(1.09);opacity:.92}}
@keyframes vAuraTalk{to{transform:scale(1.18);opacity:1}}
@keyframes vAuraBurst{45%{transform:scale(1.34);opacity:1}100%{transform:scale(1);opacity:.82}}
@keyframes vTwinkle{50%{transform:scale(1.42) rotate(22deg);opacity:.6}}
@keyframes vSparkTalk{to{transform:scale(1.55) rotate(18deg);opacity:1}}
@keyframes vFeather{50%{transform:rotate(5.5deg)}}
@keyframes vRibbon{50%{transform:skewX(5deg) rotate(-2deg)}}
@keyframes vFloat{50%{transform:translateY(-8px)}}
@keyframes vShadow{50%{transform:scaleX(.78);opacity:.38}}
@keyframes vSheen{0%,58%{transform:translateX(-65px) rotate(22deg)}100%{transform:translateX(210px) rotate(22deg)}}
@keyframes vSheenFast{0%{transform:translateX(-65px) rotate(22deg)}100%{transform:translateX(210px) rotate(22deg)}}
@keyframes vTalkPulse{to{filter:brightness(1.22) drop-shadow(0 0 12px #fff2a6)}}
@keyframes vBlessLift{45%{transform:translateY(-16px) scale(1.05)}}
@keyframes vAlertFlash{50%{filter:brightness(1.45) drop-shadow(0 0 16px #fff8c8)}}
@keyframes vSway{25%{transform:rotate(-6deg) translateY(-4px)}75%{transform:rotate(6deg) translateY(-4px)}}
@keyframes vTurn3D{45%{transform:scaleX(.12) translateY(-6px)}55%{transform:scaleX(.12) translateY(-6px)}100%{transform:scaleX(1) translateY(0)}}
@keyframes vNod{40%{transform:translateY(-12px)}75%{transform:translateY(2px)}}
@keyframes vShake{25%{transform:translateX(-5px) rotate(-3deg)}75%{transform:translateX(5px) rotate(3deg)}}
@keyframes vRest{50%{transform:translateY(-3px);filter:brightness(.9)}}
@keyframes mFloatUp{0%{transform:translate(0,0) scale(.6);opacity:0}20%{opacity:1}100%{transform:translate(var(--dx,0px),-46px) scale(1.15);opacity:0}}
@keyframes mQuipPop{0%{opacity:0;transform:translate(-50%,8px) scale(.88)}15%,75%{opacity:1;transform:translate(-50%,0) scale(1)}100%{opacity:0;transform:translate(-50%,-10px) scale(.95)}}
@keyframes earPulse{to{transform:scale(1.03);box-shadow:0 0 16px rgba(34,211,127,.45)}}
</style>`);

const MOVES = {
  love:   ["bless", "gleam", "sway", "spin", "breathe"],
  happy:  ["bless", "spin", "gleam", "nod"],
  alert:  ["velPulse", "gleam", "bless"],
  angry:  ["shake", "velPulse"],
  calm:   ["gleam", "sway", "breathe", "spin", "bless"],
  sad:    ["rest", "bless"],
  sleep:  ["rest"],
};
const PARTICLES = {
  love: ["✨", "💛", "🔱"],
  happy: ["✨", "🌟", "🔱"],
  alert: ["⚡", "✨", "🔱"],
  angry: ["⚠", "🔥"],
  calm: ["✨", "🪷"],
  sad: ["💛", "✨"],
  sleep: ["💤", "✨"],
};

let mood = "love", quipIdx = 0, lastAct = "gleam";

function ensureWave() {
  if ($("vwave")) return;
  const host = $("buddy");
  if (!host) return;
  host.insertAdjacentHTML("afterend",
    `<div id="vwave" aria-hidden="true"><div class="vw-bars"><i></i><i></i><i></i><i></i><i></i></div><span class="vw-lbl"></span></div>`);
}

function spawnParticles(list, count = 3) {
  const el = $("buddy");
  if (!el) return;
  let fx = el.querySelector(".m-fx");
  if (!fx) {
    fx = document.createElement("div");
    fx.className = "m-fx";
    el.appendChild(fx);
  }
  for (let i = 0; i < count; i++) {
    const p = document.createElement("span");
    p.className = "m-pt";
    p.textContent = list[Math.floor(Math.random() * list.length)];
    p.style.left = `${22 + Math.random() * 56}%`;
    p.style.top = `${16 + Math.random() * 44}%`;
    p.style.setProperty("--dx", `${(Math.random() - 0.5) * 44}px`);
    fx.appendChild(p);
    setTimeout(() => p.remove(), 1600);
  }
}

function showQuip(text) {
  const el = $("buddy");
  if (!el) return;
  el.querySelector(".m-quip")?.remove();
  const q = document.createElement("div");
  q.className = "m-quip";
  q.textContent = text;
  el.appendChild(q);
  setTimeout(() => q.remove(), 2050);
}

const ALL_ACTS = ["gleam", "bless", "breathe", "sway", "spin", "velPulse", "nod", "shake", "rest"];

function act(name) {
  const el = $("buddy");
  if (!el) return;
  const pool = MOVES[mood] || MOVES.calm;
  lastAct = name || pool[Math.floor(Math.random() * pool.length)];
  el.classList.remove(...ALL_ACTS);
  void el.offsetWidth;
  el.classList.add(lastAct);
  const label = $("petAct");
  if (label) label.textContent = (getLang() === "en" ? ACTS_EN : ACTS_TA)[lastAct] || "";
  if (lastAct === "bless" || lastAct === "velPulse" || lastAct === "gleam" || lastAct === "spin") {
    spawnParticles(PARTICLES[mood] || ["✨"], lastAct === "bless" ? 4 : 2);
  }
}

function renderBuddy(mMood) {
  const el = $("buddy");
  if (!el) return;
  el.innerHTML = face(mMood) + `<div class="m-fx"></div>`;
  ensureWave();
}

document.addEventListener("DOMContentLoaded", () => {
  if ($("buddy") && !$("buddy").innerHTML.trim()) renderBuddy(mood);
  ensureWave();
});

// Autonomous living loop
(function idle() {
  if (!document.hidden) act();
  setTimeout(idle, 3100 + Math.random() * 2400);
})();

setInterval(() => {
  if (!document.hidden && $("buddy")) spawnParticles(PARTICLES[mood] || ["✨"], 1);
}, 4200);

// Click Vel: stops speech + bless lift + radiant sparkle burst + Tamil/English quip
document.addEventListener("click", e => {
  if (!e.target.closest("#buddy")) return;
  if (player) { player.pause(); player = null; }
  window.speechSynthesis?.cancel();
  talking(false);
  act("bless");
  spawnParticles(["✨", "💛", "🔱", "🌟"], 6);
  const list = getLang() === "en" ? QUIPS_EN : QUIPS_TA;
  showQuip(list[quipIdx++ % list.length]);
});

function ear(mode) {
  window._lastEar = mode || "";
  let el = $("ear");
  if (!el) {
    document.head.insertAdjacentHTML("beforeend",
      `<style>#ear{font-weight:700;text-align:center;border-radius:20px;padding:3px 12px;color:#081018;margin:4px auto;width:fit-content;animation:earPulse .75s infinite alternate;font-size:11.5px}#ear[hidden]{display:none}</style>`);
    $("buddy")?.insertAdjacentHTML("beforebegin", '<div id="ear" hidden></div>');
    el = $("ear");
  }
  updateWave();
  if (!el) return;
  el.hidden = !mode;
  if (!mode) return;
  const en = getLang() === "en";
  el.textContent = mode === "listen"
    ? (en ? "🎙 Listening... speak!" : "🎙 கேக்குறேன்... பேசு!")
    : (en ? "🤔 Thinking..." : "🤔 யோசிக்கிறேன்...");
  el.style.background = mode === "listen"
    ? "linear-gradient(90deg,#22d38a,#5ef2b6)"
    : "linear-gradient(90deg,#f5c142,#ffe18a)";
}

function buddy(state, role) {
  window.curLang = state.lang || "ta";
  ear(state.ear);
  const m = state.msg;
  if (!m || m.id === lastMsg) {
    const label = $("petAct");
    if (label) label.textContent = (getLang() === "en" ? ACTS_EN : ACTS_TA)[lastAct] || "";
    return;
  }
  lastMsg = m.id;
  mood = m.mood || "love";
  renderBuddy(mood);
  act(mood === "alert" ? "velPulse" : mood === "love" ? "bless" : "gleam");
  if ($("say")) $("say").textContent = m.text;
  if (state.front === role) play(m);
}

const post = (url, body) => fetch(url, { method: "POST", headers: { "X-Token": TOKEN }, body: JSON.stringify(body) });

function poll(draw) {
  const run = async () => {
    try {
      const res = await fetch("/api/state");
      if (res.ok) {
        const s = await res.json();
        prefs = s;
        if (player) player.volume = loud();
        draw(s);
      }
    } catch (e) { console.error(e); }
    setTimeout(run, document.hidden ? 1200 : 500);
  };
  run();
}
