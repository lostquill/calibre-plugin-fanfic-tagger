#!/usr/bin/env python
# Draws the icons of the two categories the plugin creates in the Tag browser, in the style of the
# library's other category icons (flat teal shapes, like the "Featuring" group of people):
#   images/mentionnes.png         one person, outlined only (cited, not present), with quotation marks
#   images/relations_passees.png  two linked rings, outlined, with a small clock (in the past)
#   images/amities.png            two people side by side, filled as in "Featuring", a small heart above
#   images/references.png         an open book with a quotation mark (works, myths, other fandoms cited)
#   images/magie.png              a wand with sparkles (the wizarding world)
#   images/themes.png             a lightbulb (what the story is about)
#   images/format.png             a page with lines and a folded corner (the shape of the text)
#   images/credits.png            a rosette with two ribbons (fests, challenges, gifts, credits)
#   images/genre_fic.png          the two theatre masks (the kind of story)
#   "C:\Program Files\Calibre2\calibre-debug.exe" -e tools\make_category_icons.py
import os

from qt.core import QColor, QImage, QPainter, QPainterPath, QPen, QPointF, QRectF, Qt

S = 256
TEAL = QColor('#21788a')
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def canvas():
    img = QImage(S, S, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    return img, p


def save(img, name):
    dest = os.path.join(here, 'images', name)
    img.scaled(128, 128, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation).save(dest)
    print('icon written:', dest)


def mentioned():
    img, p = canvas()
    pen = QPen(TEAL, 14)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    # the person, as in the Featuring icon, but drawn as an outline
    p.drawEllipse(QPointF(100, 86), 44, 44)
    body = QPainterPath()
    body.moveTo(QPointF(26, 236))
    body.lineTo(QPointF(26, 196))
    body.cubicTo(QPointF(26, 160), QPointF(52, 140), QPointF(88, 140))
    body.lineTo(QPointF(112, 140))
    body.cubicTo(QPointF(148, 140), QPointF(174, 160), QPointF(174, 196))
    body.lineTo(QPointF(174, 236))
    p.drawPath(body)
    # quotation marks: the person is only cited
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(TEAL)
    for x in (184, 222):
        p.drawEllipse(QPointF(x, 62), 15, 15)
        tail = QPainterPath()
        tail.moveTo(QPointF(x + 15, 62))
        tail.cubicTo(QPointF(x + 16, 92), QPointF(x - 2, 108), QPointF(x - 16, 112))
        tail.cubicTo(QPointF(x - 4, 100), QPointF(x + 2, 86), QPointF(x - 2, 72))
        tail.closeSubpath()
        p.drawPath(tail)
    p.end()
    save(img, 'mentionnes.png')


def past_relations():
    img, p = canvas()
    pen = QPen(TEAL, 16)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    # two linked rings (a relation), outlined
    p.drawRoundedRect(QRectF(18, 92, 118, 74), 37, 37)
    p.drawRoundedRect(QRectF(96, 92, 118, 74), 37, 37)
    # a small clock: in the past
    p.setPen(QPen(QColor('#ffffff'), 10))
    p.setBrush(TEAL)
    p.drawEllipse(QPointF(196, 196), 50, 50)
    hands = QPen(QColor('#ffffff'), 10)
    hands.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(hands)
    p.drawLine(QPointF(196, 196), QPointF(196, 166))
    p.drawLine(QPointF(196, 196), QPointF(172, 210))
    p.end()
    save(img, 'relations_passees.png')


def friendship():
    img, p = canvas()
    p.setPen(QPen(QColor('#ffffff'), 10))
    p.setBrush(TEAL)
    for cx in (80, 176):
        body = QPainterPath()
        body.moveTo(QPointF(cx - 64, 240))
        body.lineTo(QPointF(cx - 64, 196))
        body.cubicTo(QPointF(cx - 64, 160), QPointF(cx - 40, 140), QPointF(cx - 6, 140))
        body.lineTo(QPointF(cx + 6, 140))
        body.cubicTo(QPointF(cx + 40, 140), QPointF(cx + 64, 160), QPointF(cx + 64, 196))
        body.lineTo(QPointF(cx + 64, 240))
        body.closeSubpath()
        p.drawPath(body)
        p.drawEllipse(QPointF(cx, 100), 40, 40)
    # a small heart above, between their heads
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(TEAL)
    heart = QPainterPath()
    cx, cy = 128.0, 30.0
    heart.moveTo(QPointF(cx, cy + 22))
    heart.cubicTo(QPointF(cx - 34, cy + 2), QPointF(cx - 20, cy - 28), QPointF(cx, cy - 10))
    heart.cubicTo(QPointF(cx + 20, cy - 28), QPointF(cx + 34, cy + 2), QPointF(cx, cy + 22))
    p.drawPath(heart)
    p.end()
    save(img, 'amities.png')


def star(p, cx, cy, r):
    path = QPainterPath()
    for k in range(8):
        radius = r if k % 2 == 0 else r * 0.35
        angle = k * 3.14159265 / 4
        import math
        pt = QPointF(cx + radius * math.sin(angle), cy - radius * math.cos(angle))
        path.moveTo(pt) if k == 0 else path.lineTo(pt)
    path.closeSubpath()
    p.drawPath(path)


def references():
    img, p = canvas()
    p.setPen(QPen(QColor('#ffffff'), 8))
    p.setBrush(TEAL)
    left = QPainterPath()
    left.moveTo(QPointF(128, 70))
    left.cubicTo(QPointF(96, 50), QPointF(56, 50), QPointF(16, 62))
    left.lineTo(QPointF(16, 214))
    left.cubicTo(QPointF(56, 202), QPointF(96, 202), QPointF(128, 222))
    left.closeSubpath()
    right = QPainterPath()
    right.moveTo(QPointF(128, 70))
    right.cubicTo(QPointF(160, 50), QPointF(200, 50), QPointF(240, 62))
    right.lineTo(QPointF(240, 214))
    right.cubicTo(QPointF(200, 202), QPointF(160, 202), QPointF(128, 222))
    right.closeSubpath()
    p.drawPath(left)
    p.drawPath(right)
    # a quotation mark on the right page
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor('#ffffff'))
    for x in (168, 204):
        p.drawEllipse(QPointF(x, 112), 13, 13)
        tail = QPainterPath()
        tail.moveTo(QPointF(x + 13, 112))
        tail.cubicTo(QPointF(x + 14, 138), QPointF(x - 2, 152), QPointF(x - 14, 155))
        tail.cubicTo(QPointF(x - 4, 144), QPointF(x + 1, 132), QPointF(x - 2, 122))
        tail.closeSubpath()
        p.drawPath(tail)
    p.end()
    save(img, 'references.png')


def magic():
    img, p = canvas()
    pen = QPen(TEAL, 22)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.drawLine(QPointF(40, 220), QPointF(170, 90))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(TEAL)
    star(p, 200, 60, 40)
    star(p, 112, 54, 22)
    star(p, 214, 150, 22)
    p.end()
    save(img, 'magie.png')


def themes():
    img, p = canvas()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(TEAL)
    bulb = QPainterPath()
    bulb.addEllipse(QPointF(128, 100), 72, 72)
    p.drawPath(bulb)
    p.drawRoundedRect(QRectF(92, 150, 72, 50), 10, 10)
    p.drawRoundedRect(QRectF(98, 206, 60, 16), 8, 8)
    p.drawRoundedRect(QRectF(108, 228, 40, 14), 7, 7)
    # the filament, in white
    pen = QPen(QColor('#ffffff'), 10)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    path = QPainterPath()
    path.moveTo(QPointF(106, 112))
    path.lineTo(QPointF(120, 98))
    path.lineTo(QPointF(136, 112))
    path.lineTo(QPointF(150, 98))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(path)
    p.end()
    save(img, 'themes.png')


def text_format():
    img, p = canvas()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(TEAL)
    page = QPainterPath()
    page.moveTo(QPointF(48, 16))
    page.lineTo(QPointF(168, 16))
    page.lineTo(QPointF(212, 60))
    page.lineTo(QPointF(212, 240))
    page.lineTo(QPointF(48, 240))
    page.closeSubpath()
    p.drawPath(page)
    p.setBrush(QColor('#ffffff'))
    corner = QPainterPath()
    corner.moveTo(QPointF(168, 16))
    corner.lineTo(QPointF(168, 60))
    corner.lineTo(QPointF(212, 60))
    corner.closeSubpath()
    p.drawPath(corner)
    pen = QPen(QColor('#ffffff'), 12)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    for y, end in ((96, 184), (132, 184), (168, 184), (204, 140)):
        p.drawLine(QPointF(76, y), QPointF(end, y))
    p.end()
    save(img, 'format.png')


def credits():
    import math
    img, p = canvas()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(TEAL)
    # two ribbons hanging below the rosette
    for side in (-1, 1):
        path = QPainterPath()
        path.moveTo(128 + side * 10, 140)
        path.lineTo(128 + side * 62, 236)
        path.lineTo(128 + side * 38, 222)
        path.lineTo(128 + side * 30, 248)
        path.lineTo(128 - side * 22, 150)
        path.closeSubpath()
        p.drawPath(path)
    # the rosette: a ring of petals, a white centre with a star
    for i in range(12):
        a = i * math.pi / 6
        p.drawEllipse(QPointF(128 + 70 * math.cos(a), 104 + 70 * math.sin(a)), 22, 22)
    p.drawEllipse(QPointF(128, 104), 74, 74)
    p.setBrush(QColor('white'))
    p.drawEllipse(QPointF(128, 104), 50, 50)
    p.setBrush(TEAL)
    star(p, 128, 104, 34)
    p.end()
    save(img, 'credits.png')


def genre():
    img, p = canvas()
    # two masks, one behind the other: comedy (filled) and tragedy (outlined)
    pen = QPen(TEAL, 12)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(QColor('white'))
    p.drawRoundedRect(QRectF(112, 40, 110, 140), 50, 50)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawLine(QPointF(140, 92), QPointF(160, 100))
    p.drawLine(QPointF(194, 92), QPointF(174, 100))
    path = QPainterPath()
    path.moveTo(140, 150)
    path.quadTo(167, 128, 194, 150)
    p.drawPath(path)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(TEAL)
    p.drawRoundedRect(QRectF(34, 76, 110, 140), 50, 50)
    p.setBrush(QColor('white'))
    p.drawEllipse(QPointF(66, 128), 12, 9)
    p.drawEllipse(QPointF(112, 128), 12, 9)
    path = QPainterPath()
    path.moveTo(62, 166)
    path.quadTo(89, 196, 116, 166)
    path.quadTo(89, 182, 62, 166)
    p.drawPath(path)
    p.end()
    save(img, 'genre_fic.png')


os.makedirs(os.path.join(here, 'images'), exist_ok=True)
mentioned()
past_relations()
friendship()
references()
magic()
themes()
text_format()
credits()
genre()
