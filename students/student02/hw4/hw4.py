"""Homework 4 - OTP malleability (DRAFT).

Assumptions to verify against solution_template.py:
  * ciphertext is a hex string (str); the result is returned in the same type
    it was given (hex str for str, bytes for bytes).
  * bob / eve are 4-digit account strings.
  * account_offset() returns a BYTE index (not a character index, not a hex-digit index).
"""

# Message layout (UTF-8):  העבר <7 digits> ₪ לחשבון <4 digits> אסמכתא <1 digit> + 1 check byte
_BEFORE_ACCOUNT = "העבר ".encode("utf-8"), 7, " ₪ לחשבון ".encode("utf-8")


def account_offset():
    """Byte position of the first account digit: 9 + 7 + 18 = 34.

    Hebrew letters take 2 bytes, the shekel sign takes 3 bytes, space and digits take 1.
    """
    head, amount_digits, mid = _BEFORE_ACCOUNT
    return len(head) + amount_digits + len(mid)


def _to_bytes(ct):
    return bytes.fromhex(ct) if isinstance(ct, str) else bytes(ct)


def _back(data, like):
    return data.hex() if isinstance(like, str) else bytes(data)


def _forge(ciphertext, bob, eve, fix_check):
    ct = bytearray(_to_bytes(ciphertext))
    off = account_offset()
    total = 0
    for i, (b, e) in enumerate(zip(bob, eve)):
        delta = ord(b) ^ ord(e)       # the bits that differ between the two digits
        ct[off + i] ^= delta          # flips exactly those bits in the plaintext
        total ^= delta
    if fix_check:
        ct[-1] ^= total               # check byte = XOR of all bytes, so it changes by the same XOR
    return _back(ct, ciphertext)


def forge_xor(ciphertext, bob, eve):
    """Stage A: check byte is the XOR of all bytes. Always possible."""
    return _forge(ciphertext, bob, eve, fix_check=True)


def forge_sum(ciphertext, bob, eve):
    """Stage B: check byte is the sum mod 256.

    The plaintext sum changes by sum(eve) - sum(bob). We cannot add a number to a byte
    that is hidden under an unknown XOR key, so we only succeed when that change is 0.
    """
    if sum(map(ord, bob)) != sum(map(ord, eve)):
        return None
    return _forge(ciphertext, bob, eve, fix_check=False)


def key_for(ciphertext, message):
    """The key that decrypts `ciphertext` into `message` (works for ANY message of that length)."""
    ct = _to_bytes(ciphertext)
    msg = message.encode("utf-8") if isinstance(message, str) else bytes(message)
    key = bytes(c ^ m for c, m in zip(ct, msg))
    return _back(key, ciphertext)








"""1. למה אפשר לשנות חשבון ולתקן את בייט הביקורת בלי המפתח?
הצפנה היא C = P ⊕ K. אם איב מבצעת XOR עם Δ על הצופן, הפענוח הוא C ⊕ Δ ⊕ K = P ⊕ Δ. המפתח מתבטל, והשינוי בהודעה הוא בדיוק Δ. איב יודעת מה הספרה של בוב ומה היא רוצה, ולכן Δ = ord(bob) ⊕ ord(eve). בייט הביקורת הוא XOR של כל הבייטים, אז שינוי Δ בבייט אחד משנה אותו ב-Δ בדיוק. לכן איב עושה XOR של בייט הביקורת המוצפן עם XOR של כל ה-Δ שהוסיפה. התכונה היא שהמפתח מתבטל והשינוי נשמר כמו שהוא, בלי תלות בערך.

2. למה בשלב B אי אפשר לתקן, ומתי כן?
בייט הביקורת הוא סכום מודולו 256, ושינוי ספרה בוב→איב משנה את הסכום ב-סכום ספרות איב − סכום ספרות בוב. הבייט המוצפן מוסתר מתחת למפתח לא ידוע. איב יכולה להפוך ביטים בו, כלומר לעשות XOR, אבל לא יכולה "להוסיף 5". אותו XOR עם Δ משנה את הערך ב-+Δ או ב-−Δ, לפי הביטים הלא ידועים של המפתח. המקרה היחיד שבו היא בטוחה הוא כשהשינוי הנדרש הוא 0, כלומר סכומי הספרות שווים, ואז אין מה לתקן. אצלכם צריך לבדוק שסכום הספרות של בוב שווה לשל איב, כי רק אז forge_sum לא מחזיר None. את המספרים הכתבו מ-hw4.txt.

3. אם סכום הספרות של איב היה שונה?
איב יכולה לנסות להפוך ביט אחד בבייט הביקורת. אם הפער הנדרש הוא בדיוק חזקת 2, למשל 4, היא עושה XOR של ביט אחד שמשנה את הערך ב-+4 או ב-−4. היא לא יודעת איזה, כי זה תלוי בביט הלא ידוע של המפתח. הסיכוי להצליח הוא בערך חצי. לפער שאינו חזקת 2 הסיכוי נמוך יותר, פעם בכמה ביטים שצריך לנחש (בערך 1/2 בחזקת מספר הביטים). בכל מקרה זה הימור: אם נכשלת, הבנק דוחה.

4. XOR עם 08 ועם 01 על ספרה לא ידועה
ספרות ASCII הן 0x30 עד 0x39.

XOR עם 08 הופך את הביט עם הערך 8. הספרות 0,1,8,9 מתחלפות (0↔8, 1↔9) ונשארות ספרות תקינות. הספרות 2 עד 7 הופכות לתווים כמו : או ?, שאינם ספרות, והבנק ידחה. הסיכוי שזה תקין הוא 4 מתוך 10, והשינוי הוא ±8.
XOR עם 01 מחליף כל זוג שכנים (0↔1, 2↔3, וכן הלאה), ולכן תמיד מקבלים ספרה תקינה. השינוי הוא +1 אם הספרה הייתה זוגית ו-−1 אם אי-זוגית.
מה איב יכולה: לגרום לשינוי קטן וידוע בגודלו, בסיכוי טוב בערך חצי לכיוון הנכון. בשלב A אפשר לתקן את בייט הביקורת בדיוק, ולכן 01 תמיד עובר את הבנק.
מה איב לא יכולה: לדעת אם הסכום עלה או ירד, או לקבוע סכום מסוים. כדי שהסכום יעלה בוודאות היא צריכה לדעת את הספרה.

5. למה טעות אחת הופיעה רק בגלל העברית?
אי אפשר לענות בלי הקוד של ה-AI, אבל הניחוש החזק הוא ש-AI חישב היסט לפי מספר תווים ולא לפי בייטים. בעברית אות היא 2 בייטים ו-₪ הוא 3 בייטים, ולכן המקום האמיתי של החשבון הוא 34, לא 28 (מספר התווים עד שם). באנגלית כל תו הוא בייט אחד, ולכן אותו קוד היה עובד במקרה. את התשובה הסופית אסחב אחרי שאראה את הקוד.

6. למה key_for מראה שכוח גס נכשל?
לכל הודעה באורך ההוראה, ולא רק לזו הנכונה, key_for מחזיר מפתח שמפענח את הצופן אליה. כוח גס שמנסה מפתחות מקבל כל טקסט אפשרי, כולל הוראות סבירות לגמרי עם סכומים וחשבונות שונים, ואין דרך להבחין מי האמיתית. לכל הודעה אפשרית יש מפתח שמתאים לה בדיוק, וההסתברות שלהם שווה. לכן הצופן מושלם מבחינת סודיות, והצפן לבדו לא מגלה כלום.

7. סודיות מול שלמות
OTP מבטיח סודיות: מי שרואה את הצופן לא לומד כלום על ההודעה. הוא לא מבטיח שלמות: אף אחד לא מבטיח שההודעה לא שונתה בדרך. איב לא קוראת כלום, אבל XOR נותן לה לשנות ביטים מסוימים בהודעה בצורה צפויה, כי המבנה ידוע. סודיות היא "אף אחד לא יודע מה כתוב", ושלמות היא "מה שהתקבל הוא מה שנשלח". אפשר לקיים אחת בלי השנייה.
"""