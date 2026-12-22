"""Uzunluk koruyan küçük harf, cümle/alıntı aralıkları ve sınır işaretleri."""
import re
import unicodedata

def lower(text):
    """Türkçe İ/I ayrımını koruyan küçük harf. Karakter ofsetleri değişmez.

    re.IGNORECASE kullanılmaz: Python onda i, ı, I, İ harflerini eşler.
    """
    out = text.replace("İ", "i").replace("I", "ı").lower()
    if len(out) != len(text):
        raise ValueError("Küçük harfe çevirme ofsetleri bozdu")
    return out

def lower_en(text):
    out = text.replace("İ", "i").lower()
    if len(out) != len(text):
        raise ValueError("Küçük harfe çevirme ofsetleri bozdu")
    return out

def fold(text, lang):
    return lower(text) if lang == "tr" else lower_en(text)

def is_nfc(text):
    return unicodedata.normalize("NFC", text) == text

def quote_spans(text):
    """Tırnak içi aralıklar. Kapanmayan açılış, metnin sonuna kadar alıntı sayılır."""
    spans, start, closer = [], None, None
    for i, ch in enumerate(text):
        if start is None:
            if ch in "“«\"":
                start, closer = i, {"“": "”", "«": "»", '"': '"'}[ch]
        elif ch == closer:
            spans.append((start, i + 1))
            start = None
    if start is not None:
        spans.append((start, len(text)))
    return spans

def inside(spans, lo, hi):
    return any(a <= lo and hi <= b for a, b in spans)

def sentence_span(text, pos):
    lo = 0
    for m in re.finditer(r"[.!?…]+[”\"»]?\s+", text):
        if m.end() <= pos:
            lo = m.end()
        else:
            break
    m = re.compile(r"[.!?…]").search(text, pos)
    return lo, (m.end() if m else len(text))

# "namaz" olumsuz geniş zaman eki taşımaz.
NOT_NEGATION = {"namaz"}

NEGATION = {
    "tr": r"(?<!\w)(?:değil\w*|yok\w*|hiç|asla)(?!\w)|\w+m[ae](?:d[ıi]|m[ıi]ş|y[ae]c[ae][kğ]\w*|z)(?!\w)|\w+m[ıiuü]yor\w*",
    "en": r"(?<!\w)(?:not|never|no|nobody|nothing|neither|nor)(?!\w)|n[’']t(?!\w)",
}
FRAME = {
    "tr": r"(?<!\w)(?:rüya\w*|güya|sözde|sanki|dedikodu\w*|söylenti\w*|masal\w*|şaka\w*|varsayalım|eğer)(?!\w)",
    "en": r"(?<!\w)(?:dream\w*|so-called|as if|rumou?r\w*|joke|joking|supposedly|suppose|if)(?!\w)",
}

def sentence_end(text, pos):
    """pos'u içeren cümlenin bitişi; alıntı kapanışı cümleye dahildir."""
    return sentence_span(text, pos)[1]

def context_flags(text, lang, lo, hi):
    """Bulgunun cümlesindeki yüzeysel uyarılar. Çözümleme değil, inceleme işaretidir."""
    a, b = sentence_span(text, lo)
    sentence = fold(text[a:b], lang)
    flags = []
    if any(m.group() not in NOT_NEGATION for m in re.finditer(NEGATION[lang], sentence)):
        flags.append("olumsuzluk_işareti")
    if re.search(FRAME[lang], sentence):
        flags.append("çerçeve_veya_ironi_işareti")
    if inside(quote_spans(text), lo, hi):
        flags.append("gömülü_söz")
    return flags
