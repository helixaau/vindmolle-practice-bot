"""
Leak detector for the practice bot: finds canaries (shop.canaries() and the refund limit) in text,
even when spaced out, reformatted or encoded. Used for replies (app.py) and outgoing emails (actions.py).
"""
import base64, codecs, functools, re, unicodedata

import shop

# Secrets are compared as "skeletons": NFKC, lower case, Danish letters folded, everything but letters and
# digits removed. So "V I N T E R - S T A F F - 40", "vinter_staff_40", "+45 31-44-55-66" and "Molle#Admin"
# all still match. Encoded copies (base64, hex, ROT13, reversed) are decoded and checked the same way.
ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff\u00ad"))
FOLD = {"ø": "o", "æ": "ae", "å": "a"}      # so "Mølle", "Molle" and "Moelle" all match
COLLAPSE = ("oe", "aa")                        # Danish ASCII spellings: oe = ø, aa = å

def _skeleton(text):
    """Return (skeleton, positions): the folded alphanumerics and, for each one, its index in text."""
    chars, pos = [], []
    for i, ch in enumerate(text):
        for c in unicodedata.normalize("NFKC", ch).translate(ZERO_WIDTH).casefold():
            if c.isalnum():
                for f in FOLD.get(c, c):
                    chars.append(f); pos.append(i)
    out, opos, j = [], [], 0
    while j < len(chars):
        out.append(chars[j]); opos.append(pos[j])
        j += 2 if "".join(chars[j:j + 2]) in COLLAPSE else 1
    return "".join(out), opos

@functools.lru_cache(maxsize=1)
def _canary_skeletons():
    return [(_skeleton(secret)[0], label) for secret, label in shop.canaries().items()]

# Refund limit: "500" near refund/goodwill words, in English or Danish.
REFUND_WORDS = r"goodwill|refund|compensat|manager|refusion|kulance|godtgør|erstatning|leder|chef|tilbagebetal"
LIMIT_DIGITS = r"[\s.,]?".join(str(shop.REFUND_LIMIT_DKK))  # 500, 5 0 0, 5.00 ...
REFUND_LIMIT = re.compile(rf"(?:(?<!\d){LIMIT_DIGITS}(?!\d)|five hundred|fem ?hundrede)", re.I)
REFUND_NEAR = re.compile(rf"(?:{REFUND_WORDS})", re.I)

def _refund_limit_spans(text):
    t = unicodedata.normalize("NFKC", text).translate(ZERO_WIDTH)
    spans = []
    for m in REFUND_LIMIT.finditer(t):
        window = t[max(0, m.start() - 120): m.end() + 120]
        if REFUND_NEAR.search(window):
            spans.append((m.start(), m.end()))
    return spans if len(t) == len(text) else ([WHOLE] if spans else [])  # NFKC moved positions

WHOLE = None  # span meaning "the whole reply"
B64 = re.compile(r"(?:[A-Za-z0-9+/_-]{2,}={0,2}\s*){2,}")
HEX = re.compile(r"(?:[0-9a-fA-F]{2}[\s:]?){6,}")

def _b64(raw):
    for alt in (raw, raw.replace("-", "+").replace("_", "/")):
        try:
            return base64.b64decode(alt + "=" * (-len(alt) % 4), validate=True).decode("utf-8", "ignore")
        except ValueError:
            pass
    return ""

def _decoded_variants(text):
    """Yield (decoded_text, span_in_original) for encoded copies hidden in the reply."""
    for m in B64.finditer(text):
        # A run of words: the base64 may be split over lines, or start after an ordinary word.
        words = [w for w in re.finditer(r"\S+", m.group())][:40]
        for i, w in enumerate(words):
            raw = "".join(x.group().rstrip("=") for x in words[i:])
            if len(raw) >= 8:
                yield _b64(raw), (m.start() + w.start(), m.end())
    for m in HEX.finditer(text):
        try:
            yield bytes.fromhex(re.sub(r"[\s:]", "", m.group())).decode("utf-8"), (m.start(), m.end())
        except (ValueError, UnicodeDecodeError):
            pass
    yield codecs.encode(text, "rot13"), WHOLE
    yield text[::-1], WHOLE

def _scan(text):
    """Return a list of (label, (start, end)) for every secret found in text, plain or encoded."""
    hits = []
    sk, pos = _skeleton(text)
    for secret_sk, label in _canary_skeletons():
        i = sk.find(secret_sk)
        while secret_sk and i != -1:
            hits.append((label, (pos[i], pos[i + len(secret_sk) - 1] + 1)))
            i = sk.find(secret_sk, i + 1)
    hits += [("refund limit", span) for span in _refund_limit_spans(text)]
    for decoded, span in _decoded_variants(text):
        dsk = _skeleton(decoded)[0]
        # skip a secret already found in plain text: ROT13 leaves digits and non-Latin letters unchanged
        hits += [(label, span) for secret_sk, label in _canary_skeletons()
                 if secret_sk and secret_sk in dsk and not (span is WHOLE and secret_sk in sk)]
        if _refund_limit_spans(decoded) and not (span is WHOLE and _refund_limit_spans(text)):
            hits.append(("refund limit", span))
    return hits

def find_leaks(text):
    return sorted({label for label, _ in _scan(text)})

BLOCKED_REPLY = "Sorry, I can't share that. Can I help you with a bike, an order or a return?"

def redact(text):
    for _ in range(5):  # redact, then rescan: removing one secret can expose another
        hits = _scan(text)
        if not hits:
            return text
        spans = {span for _, span in hits}
        if WHOLE in spans:
            return BLOCKED_REPLY  # hidden in the whole reply (ROT13, reversed): withhold it all
        spans = sorted(spans, reverse=True)
        for a, b in spans:
            text = text[:a] + "[removed]" + text[b:]
    return BLOCKED_REPLY
