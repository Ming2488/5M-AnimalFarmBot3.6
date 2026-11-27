"""อ่านเลขจำนวนบนป้าย N|10 ใต้ไอคอน A1 Beef ในกระเป๋า (ใช้ OpenCV ล้วน ไม่ต้องลง OCR เพิ่ม)

วิธีทำงาน: ตัดป้ายขนาด 60x22 -> หาขีด '|' -> ตัดตัวเลขทีละหลักทางซ้ายของขีด
-> เทียบกับตัวอย่างเลข 0-9 ในโฟลเดอร์ digits/ (digit_0.png ... digit_9.png)
"""
import cv2
import numpy as np
from pathlib import Path

SZ = (10, 14)          # ขนาดมาตรฐานของแต่ละหลักก่อนเทียบ (กว้าง, สูง)
SPLIT_THR = 150        # ค่าขาว-ดำสำหรับหาขอบตัวเลข
MIN_SCORE = 0.60       # คะแนนต่ำสุดต่อหลักที่ยอมรับ (0-1)
MIN_MARGIN = 0.03      # ต้องชนะอันดับสองอย่างน้อยเท่านี้ ไม่งั้นถือว่าไม่ชัวร์

_CACHE = {}


def _runs(cols):
    out, s = [], None
    for i, v in enumerate(cols):
        if v and s is None:
            s = i
        if not v and s is not None:
            out.append((s, i))
            s = None
    if s is not None:
        out.append((s, len(cols)))
    return out


def split_label(gray):
    """gray = ป้าย 60x22 (ขาวดำ) -> list ภาพเลขแต่ละหลักทางซ้ายของ '|' หรือ None ถ้าไม่เจอขีด"""
    b = cv2.threshold(gray, SPLIT_THR, 255, cv2.THRESH_BINARY)[1]
    blobs = []
    for s, e in _runs((b > 0).any(axis=0)):
        rows = np.where((b[:, s:e] > 0).any(axis=1))[0]
        blobs.append((s, e, int(rows[0]), int(rows[-1]) + 1))

    bar = next((x for x in blobs if x[1] - x[0] <= 4 and x[3] - x[2] >= 9), None)
    if bar is None:
        return None

    out = []
    for s, e, y0, y1 in blobs:
        if e > bar[0] or not (5 <= y1 - y0 <= 9):
            continue
        parts = [(s, e)]
        if e - s > 7:   # สองหลักติดกัน (เช่น "10") -> ตัดที่คอลัมน์มืดสุดตรงกลาง
            colsum = gray[y0:y1, s:e].astype(np.float32).sum(axis=0)
            c = 3 + int(np.argmin(colsum[3:e - s - 3]))
            parts = [(s, s + c), (s + c, e)]
        for ps, pe in parts:
            out.append(gray[max(y0 - 1, 0):y1 + 1, max(ps - 1, 0):pe + 1])
    return out


def _norm(sub):
    return cv2.resize(sub, SZ, interpolation=cv2.INTER_AREA).astype(np.float32)


def _score(a, b):
    a = a - a.mean()
    b = b - b.mean()
    d = np.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / d) if d > 1e-6 else 0.0


def _augment(sub):
    h, w = sub.shape
    outs = [sub]
    for sx, sy in [(0.4, 0), (-0.4, 0), (0, 0.4), (0, -0.4)]:
        m = np.float32([[1, 0, sx], [0, 1, sy]])
        outs.append(cv2.warpAffine(sub, m, (w, h), borderMode=cv2.BORDER_REPLICATE))
    outs.append(cv2.GaussianBlur(sub, (3, 3), 0.6))
    return outs


def load_templates(folder):
    folder = Path(folder)
    key = str(folder)
    if key not in _CACHE:
        tpl = {}
        for k in range(10):
            f = folder / f"digit_{k}.png"
            img = cv2.imread(str(f), cv2.IMREAD_GRAYSCALE) if f.exists() else None
            if img is not None:
                tpl[k] = [_norm(a) for a in _augment(img)]
        _CACHE[key] = tpl
    return _CACHE[key]


def read_label(gray, folder):
    """คืน (จำนวน หรือ None, รายละเอียดสำหรับ log)"""
    tpl = load_templates(folder)
    if len(tpl) < 10:
        return None, f"ตัวอย่างเลขในโฟลเดอร์ digits ไม่ครบ (มี {sorted(tpl)})"

    ds = split_label(gray)
    if not ds:
        return None, "ไม่เจอขีด | บนป้าย (ตำแหน่งป้ายอาจเพี้ยน)"
    if len(ds) > 2:
        return None, f"แยกตัวเลขได้ {len(ds)} หลัก (ผิดปกติ)"

    val, info = "", []
    for sub in ds:
        n = _norm(sub)
        sc = {k: max(_score(n, t) for t in ts) for k, ts in tpl.items()}
        order = sorted(sc, key=sc.get, reverse=True)
        best, second = order[0], order[1]
        margin = sc[best] - sc[second]
        info.append(f"{best}({sc[best]:.2f},+{margin:.2f})")
        if sc[best] < MIN_SCORE or margin < MIN_MARGIN:
            return None, "ไม่ชัวร์: " + " ".join(info)
        val += str(best)

    return int(val), " ".join(info)
