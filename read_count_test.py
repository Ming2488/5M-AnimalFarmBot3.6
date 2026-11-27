"""ทดสอบอ่านจำนวนเนื้อจากภาพหน้าจอ (ไม่ต้องเปิดเกม)
ใช้:  python read_count_test.py 1.png 2.png ...
"""
import sys
import cv2
from pathlib import Path
from beef_reader import read_label

BASE = Path(__file__).resolve().parent
beef = cv2.imread(str(BASE / "animal_beef_item.png"))

for p in sys.argv[1:]:
    im = cv2.imread(p)
    r = cv2.matchTemplate(im, beef, cv2.TM_CCOEFF_NORMED)
    _, mx, _, (l, t) = cv2.minMaxLoc(r)
    gray = cv2.cvtColor(im[t + 12:t + 34, l + 35:l + 95], cv2.COLOR_BGR2GRAY)
    n, info = read_label(gray, BASE / "digits")
    print(f"{Path(p).name}: beef match {mx:.2f} -> count = {n}   [{info}]")
