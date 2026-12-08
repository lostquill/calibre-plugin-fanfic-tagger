#!/usr/bin/env python
# Draws images/icon.png: a white price-tag with a heart on a plum background
# (visible on dark and light themes alike).
#   "C:\Program Files\Calibre2\calibre-debug.exe" -e tools\make_icon.py
import os

from qt.core import QBrush, QColor, QImage, QPainter, QPainterPath, QPen, QPointF, QRectF, Qt

S = 256
PLUM = QColor('#8e3b6d')
img = QImage(S, S, QImage.Format.Format_ARGB32)
img.fill(Qt.GlobalColor.transparent)
p = QPainter(img)
p.setRenderHint(QPainter.RenderHint.Antialiasing)

# background: rounded square, thin white edge so it stands out on any background
p.setPen(QPen(QColor('#ffffff'), 8))
p.setBrush(QBrush(PLUM))
p.drawRoundedRect(QRectF(10, 10, S - 20, S - 20), 46, 46)

# the tag: a pentagon pointing left, with a hole for the string
p.setPen(Qt.PenStyle.NoPen)
p.setBrush(QBrush(QColor('#ffffff')))
tag = QPainterPath()
tag.moveTo(QPointF(40, 128))
tag.lineTo(QPointF(92, 70))
tag.lineTo(QPointF(214, 70))
tag.lineTo(QPointF(214, 186))
tag.lineTo(QPointF(92, 186))
tag.closeSubpath()
p.drawPath(tag)
p.setBrush(QBrush(PLUM))
p.drawEllipse(QPointF(84, 128), 11, 11)

# the heart
heart = QPainterPath()
cx, cy = 156.0, 132.0
heart.moveTo(QPointF(cx, cy + 34))
heart.cubicTo(QPointF(cx - 52, cy + 2), QPointF(cx - 30, cy - 42), QPointF(cx, cy - 16))
heart.cubicTo(QPointF(cx + 30, cy - 42), QPointF(cx + 52, cy + 2), QPointF(cx, cy + 34))
p.drawPath(heart)
p.end()

here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(os.path.join(here, 'images'), exist_ok=True)
dest = os.path.join(here, 'images', 'icon.png')
img.scaled(128, 128, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation).save(dest)
print('icon written:', dest)
