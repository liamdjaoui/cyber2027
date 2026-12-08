import string, random
from itertools import permutations
from math import ceil

# רשימת מילים: מהקובץ של המערכת אם קיים, אחרת רשימה קטנה של מילים נפוצות
try:
    WORDS = {w.strip().lower() for w in open("/usr/share/dict/words")}
except FileNotFoundError:
    WORDS = set("""the be to of and a in that have i it for not on with he as you do at this
    but his by from they we say her she or an will my one all would there their what so up out
    if about who get which go me when make can like time no just him know take into year your
    good some could them see other than then now look only come its over think also back after
    use two how our work first well way even new want because any these give day most us was
    were is are bus boat lake storm morning early small closed""".split())

def english_score(text):
    """אחוז המילים בטקסט שנמצאות ברשימת המילים (0..1)."""
    words = [w.strip(string.punctuation).lower() for w in text.split()]
    words = [w for w in words if w]
    if not words:
        return 0
    return sum(w in WORDS for w in words) / len(words)

# ---------- קיסר ----------
def caesar_shift(text, k):
    out = []
    for c in text:
        if c.isalpha():
            base = ord('A') if c.isupper() else ord('a')
            out.append(chr((ord(c) - base + k) % 26 + base))
        else:
            out.append(c)
    return "".join(out)

def crack_caesar(ct):
    return max(range(26), key=lambda k: english_score(caesar_shift(ct, k)))

# ---------- טרנספוזיציה של עמודות ----------
def columnar_decrypt(ct, perm):
    """perm[i] = מספר העמודה המקורית שנקראה במקום ה-i בהצפנה."""
    n, L = len(perm), len(ct)
    rows = ceil(L / n)
    full = L % n or n                      # כמה עמודות באורך מלא
    lens = {col: rows if col < full else rows - 1 for col in range(n)}
    cols, pos = {}, 0
    for col in perm:
        cols[col] = ct[pos:pos + lens[col]]
        pos += lens[col]
    return "".join(cols[c][r] for r in range(rows) for c in range(n) if r < len(cols[c]))

def crack_columnar(ct, max_cols=8):
    best, best_score, tried = None, -1, 0
    for n in range(2, max_cols + 1):
        for perm in permutations(range(n)):
            tried += 1
            pt = columnar_decrypt(ct, perm)
            s = english_score(pt)
            if s > best_score:
                best, best_score = (perm, pt), s
    return best, tried