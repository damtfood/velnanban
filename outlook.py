"""கூடுதல் market பார்வை: தகவல் மட்டும். Signal, entry, SL, target எதையும் மாற்றாது."""

import engine as E

_seen = {}


def read(b, day):
    """Candle மாறாவிட்டால் மறுபடி கணக்கிடாதே."""
    key = (E._digest(b), day)
    if key not in _seen:
        if len(_seen) > 48:
            _seen.clear()
        _seen[key] = _read(b, day)
    return _seen[key]


def _read(b, day):
    """5 நிமிட முடிந்த candle-களில் இருந்து ஒரு வரி. Data போதாவிட்டால் ""."""
    today = b[b.index.date == day]
    if len(today) < 3 or len(b) < 36:
        return ""
    parts = []

    # 1) 15 நிமிட trend, 5 நிமிட trend-உடன் ஒத்துப்போகிறதா (முழு 15 நிமிட candle மட்டும்)
    group = b.Close.resample("15min", origin="start_day")
    big = group.last()[group.count() == 3]
    if len(big) >= 22:
        side = lambda c: int(c.ewm(span=9, adjust=False).mean().iloc[-1] > c.ewm(span=21, adjust=False).mean().iloc[-1])
        slow, fast = side(big), side(b.Close)
        parts.append(f"15 நிமிட போக்கு {'ஏற்றம்' if slow else 'இறக்கம்'}, "
                     f"{'5 நிமிடத்தோடு ஒத்துப்போகிறது' if slow == fast else '5 நிமிடத்துக்கு எதிராக உள்ளது, கவனம்'}")

    # 2) அசைவு: கடைசி 6 candle-ன் சராசரி நீளம், அதற்கு முந்தைய 30-உடன்
    size = b.High - b.Low
    before = float(size.iloc[-36:-6].mean())
    if before > 0:
        ratio = float(size.iloc[-6:].mean()) / before
        parts.append("அசைவு குறைவு, பக்கவாட்டில் நகர வாய்ப்பு" if ratio < 0.7
                     else "அசைவு அதிகம், கவனம்" if ratio > 1.5 else "அசைவு சாதாரணம்")

    # 3) இன்றைய உச்சம் - தாழ்வு நடுவில் விலை எங்கே
    high, low, price = float(today.High.max()), float(today.Low.min()), float(today.Close.iloc[-1])
    if high > low:
        at = (price - low) / (high - low)
        parts.append("விலை இன்றைய உச்சத்துக்கு அருகில்" if at >= 0.8
                     else "விலை இன்றைய தாழ்வுக்கு அருகில்" if at <= 0.2 else "விலை இன்றைய range நடுவில்")
    return ". ".join(parts) + "." if parts else ""
