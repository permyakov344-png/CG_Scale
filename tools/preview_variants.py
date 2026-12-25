#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПРЕДПРОСМОТР 10 ВАРИАНТОВ ГЛАВНОГО ЭКРАНА CG_Scale (v6.40) БЕЗ ЖЕЛЕЗА.

Рендерит те же экраны, что рисует блок вариантов в sketch_CG.ino
(строки 1047-1960) и шрифты из uifont.h, в PNG 320x170 через Pillow.

Это только предпросмотр (не генератор прошивки): при правках вёрстки в .ino
нужно повторить их и здесь. Генераторы блока (rad_variants.py и др.) были в
%TEMP%\\opencode и утеряны при чистке Temp — этот скрипт лежит в tools\\ и
хранится в git вместе с проектом.

Запуск из папки проекта:
    python tools\\preview_variants.py [папка_вывода]

По умолчанию пишет в %TEMP%\\opencode\\prev\\rad:
    v_all10.png        — сводный лист 10 экранов (типичное взвешивание)
    v_all10_worst.png  — сводный лист с крайними значениями
    v01.png … v10.png  — отдельные экраны
"""
import math
import os
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT_H = ROOT / "uifont.h"

SCR_W, SCR_H = 320, 170
SPR_W, SPR_H = 288, 48
DIAL_W, DIAL_H = 128, 128

# Значения для листа «как на весах» (демо-режим прошивки: w1=520, w2=210,
# w3=530 -> W=1260, cg=50+530*200/1260=134.1, лев=785, прав=475).
TYPICAL = (1260, 785, 475, 134.1)
# Крайние значения: длинные строки (5000, 145.0, «НА 4800 г»).
WORST = (5000, 4900, 100, 145.0)

BAT_V = 4.12
DEMO = False


# ---------------------------------------------------------------------------
# цвета
# ---------------------------------------------------------------------------
def rgb(c):
    return ((c >> 16) & 255, (c >> 8) & 255, c & 255)


def c565(r, g, b):
    """Adafruit_GFX::color565 -> RGB565 -> снова 24 бита (как на ST7789)."""
    r5 = r >> 3
    g6 = g >> 2
    b5 = b >> 3
    R = (r5 << 3) | (r5 >> 2)
    G = (g6 << 2) | (g6 >> 2)
    B = (b5 << 3) | (b5 >> 2)
    return (R << 16) | (G << 8) | B


def c24(h):
    return c565((h >> 16) & 255, (h >> 8) & 255, h & 255)


WHITE = 0xFFFFFF

# --- светлая палитра U_* (sketch_CG.ino, строки 519-534) ---
U_BG = c565(0xEC, 0xEF, 0xF4)
U_CARD = c565(0xFF, 0xFE, 0xFA)
U_LINE = c565(0xE2, 0xE7, 0xEF)
U_RULE = c565(0xE4, 0xDE, 0xD2)
U_INK = c565(0x1A, 0x18, 0x14)
U_WARM = c565(0x8A, 0x80, 0x6E)
U_ROWL = c565(0x6E, 0x66, 0x58)
U_TXSH = c565(0xCB, 0xD4, 0xE2)
U_AMBER = c565(0xF7, 0x90, 0x09)
U_MINT = c565(0x16, 0xB3, 0x64)
U_DRED = c565(0xD6, 0x45, 0x45)
U_BG24 = 0xECEFF4
U_AMB_T = 0xFADDB6
U_SHD = 0xE2E7EF
U_SH1 = 0xDBE1EB
U_SH2 = 0xE6EBF3

# --- палитра G_* (строки 1065-1086) ---
G_BG = c565(0xEC, 0xEF, 0xF4)
G_WHITE = WHITE
G_INK = c565(0x0B, 0x12, 0x20)
G_MUT = c565(0x64, 0x70, 0x8A)
G_FAINT = c565(0x9A, 0xA4, 0xB6)
G_LINE = c565(0xE2, 0xE7, 0xEF)
G_BLUE = c565(0x2E, 0x6B, 0xFF)
G_MINT = c565(0x16, 0xB3, 0x64)
G_AMBER = c565(0xF7, 0x90, 0x09)
G_MINT_T = 0xB9E8D2
G_BLUE_T = 0xC2D6FF
G_GRARC = c565(0xE1, 0xE7, 0xF1)
G_CARD2 = c565(0xF5, 0xFE, 0xFA)
G_GRN_L = c565(0x4A, 0x7F, 0x65)
G_GRN_V = c565(0x06, 0x39, 0x22)
G_BG7 = c565(0xFB, 0xFB, 0xFC)
G_BAR7 = c565(0xC8, 0xCE, 0xD8)
G_TIT7 = c565(0x3A, 0x44, 0x56)
G_MUT7 = c565(0x7A, 0x84, 0x94)
G_CARD9 = c565(0xF4, 0xFE, 0xF9)
G_RULE9 = c565(0xC5, 0xE6, 0xD5)
G_PILL5 = c565(0xF1, 0xF5, 0xFB)

# --- тёмная палитра D_* (строки 1200-1233) ---
D_BG = c565(0x0E, 0x11, 0x16)
D_WHITE = c565(0x1A, 0x20, 0x29)
D_INK = c565(0xED, 0xF1, 0xF8)
D_MUT = c565(0x97, 0xA1, 0xB4)
D_FAINT = c565(0x7C, 0x87, 0x98)
D_LINE = c565(0x2A, 0x33, 0x42)
D_BLUE = c565(0x5C, 0x97, 0xFF)
D_MINT = c565(0x24, 0xC9, 0x7C)
D_AMBER = c565(0xFF, 0xA5, 0x3C)
D_MINT_T = 0x0E4B33
D_BLUE_T = 0x16335E
D_AMB_T = 0x4B3512
D_GRARC = c565(0x33, 0x3C, 0x4B)
D_CARD2 = c565(0x16, 0x24, 0x21)
D_GRN_L = c565(0x6F, 0xDB, 0xA4)
D_GRN_V = c565(0xA8, 0xF5, 0xCE)
D_BG7 = c565(0x14, 0x17, 0x1D)
D_BAR7 = c565(0x2A, 0x31, 0x40)
D_TIT7 = c565(0xB9, 0xC2, 0xD2)
D_MUT7 = c565(0x8C, 0x96, 0xA8)
D_CARD9 = c565(0x16, 0x24, 0x1F)
D_RULE9 = c565(0x27, 0x46, 0x3A)
D_PILL5 = c565(0x1B, 0x22, 0x2D)
D_WCARD = c565(0x1E, 0x1C, 0x18)
D_WRULE = c565(0x33, 0x2F, 0x28)
D_WINK = c565(0xF5, 0xF1, 0xE8)
D_WWARM = c565(0xA7, 0x9A, 0x85)
D_WROWL = c565(0x8D, 0x84, 0x74)
D_TXSH = c565(0x05, 0x07, 0x0A)
D_HL = c565(0x3E, 0x49, 0x5C)
D_BG24 = 0x0E1116
D_SHD = 0x05070A
D_SH1 = 0x080B10
D_SH2 = 0x0E1219

# --- палитра приборных шкал (строки 1259-1294) ---
DIAL_L_OUT = c565(0xDF, 0xE4, 0xEC)
DIAL_L_EDGE = c565(0x93, 0x9C, 0xAC)
DIAL_L_MID = c565(0xC9, 0xD1, 0xDD)
DIAL_L_HI = c565(0xF4, 0xF7, 0xFB)
DIAL_L_BEVHI = c565(0xFF, 0xFF, 0xFF)
DIAL_L_BEVLO = c565(0xB4, 0xBD, 0xCD)
DIAL_L_BRIGHT = c565(0xFF, 0xFF, 0xFF)
DIAL_L_SHADE = c565(0xC4, 0xCC, 0xDA)
DIAL_L_TMIN = c565(0xB3, 0xBC, 0xCA)
DIAL_L_TMAJ = c565(0x3B, 0x45, 0x57)
DIAL_L_LAB = c565(0x5C, 0x66, 0x7A)
DIAL_L_RED = c565(0xDE, 0x3F, 0x28)
DIAL_L_NEEDLE = c565(0xE8, 0x45, 0x2C)
DIAL_L_NHI = c565(0xFF, 0x8F, 0x74)
DIAL_L_NSH = c565(0xD2, 0xD9, 0xE3)
DIAL_L_FACE24 = 0xF2F5FA
DIAL_L_HIL24 = 0xFFFFFF
DIAL_L_DKL24 = 0xD7DEE9
DIAL_D_OUT = c565(0x14, 0x18, 0x1E)
DIAL_D_EDGE = c565(0x1A, 0x20, 0x29)
DIAL_D_MID = c565(0x3A, 0x43, 0x51)
DIAL_D_HI = c565(0x60, 0x6C, 0x7D)
DIAL_D_BEVHI = c565(0x7A, 0x87, 0x9A)
DIAL_D_BEVLO = c565(0x07, 0x09, 0x0D)
DIAL_D_BRIGHT = c565(0x27, 0x33, 0x45)
DIAL_D_SHADE = c565(0x06, 0x08, 0x0C)
DIAL_D_TMIN = c565(0x59, 0x65, 0x76)
DIAL_D_TMAJ = c565(0xC6, 0xD1, 0xE2)
DIAL_D_LAB = c565(0x93, 0x9E, 0xB1)
DIAL_D_RED = c565(0xFF, 0x5F, 0x48)
DIAL_D_NEEDLE = c565(0xFF, 0x5F, 0x48)
DIAL_D_NHI = c565(0xFF, 0xD2, 0xC8)
DIAL_D_NSH = c565(0x05, 0x07, 0x0A)
DIAL_D_FACE24 = 0x0B0F15
DIAL_D_HIL24 = 0x2A3442
DIAL_D_DKL24 = 0x04060A

DIAL_A0 = 135.0
DIAL_A1 = 405.0


# ---------------------------------------------------------------------------
# шрифты uifont.h (таблицы глифов 1 бит)
# ---------------------------------------------------------------------------
class BitFont:
    def __init__(self, base, glyphs):
        self.base = base
        self.glyphs = glyphs

    def width(self, s, sp=0):
        w = 0
        for ch in s:
            g = self.glyphs.get(ord(ch))
            w += (g[0] + 1 + sp) if g else 4
        return w


FONTS = {}
UF_XL = UF_BIG = UF_MD2 = UF_SML = None


def load_fonts():
    global UF_XL, UF_BIG, UF_MD2, UF_SML
    txt = FONT_H.read_text(encoding="utf-8", errors="ignore")
    for name in ("UI_XL", "UI_BIG", "UI_MD2", "UI_SML"):
        m = re.search(r"static const uint32_t %s\[\] PROGMEM = \{(.*?)\};" % name, txt, re.S)
        words = [int(x, 16) for x in re.findall(r"0x[0-9A-Fa-f]+", m.group(1))]
        base = int(re.search(r"#define %s_BASE (\d+)" % name, txt).group(1))
        n = words[1]
        p = 2
        glyphs = {}
        for _ in range(n):
            a = words[p]
            asc = words[p + 1] & 0xFF
            p += 2
            cp = a & 0xFFFF
            gw = (a >> 16) & 0xFF
            gh = (a >> 24) & 0xFF
            rows = tuple(words[p:p + gh])
            p += gh
            glyphs[cp] = (gw, gh, asc, rows)
        FONTS[name] = BitFont(base, glyphs)
    UF_XL = FONTS["UI_XL"]
    UF_BIG = FONTS["UI_BIG"]
    UF_MD2 = FONTS["UI_MD2"]
    UF_SML = FONTS["UI_SML"]


# ---------------------------------------------------------------------------
# мини-холст с примитивами Adafruit_GFX
# ---------------------------------------------------------------------------
class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.img = Image.new("RGB", (w, h), (0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def fill_screen(self, c):
        self.d.rectangle((0, 0, self.w - 1, self.h - 1), fill=rgb(c))

    def hline(self, x, y, w, c):
        if w <= 0 or y < 0 or y >= self.h:
            return
        x0 = max(0, x)
        x1 = min(self.w - 1, x + w - 1)
        if x0 <= x1:
            self.d.line((x0, y, x1, y), fill=rgb(c))

    def fill_rect(self, x, y, w, h, c):
        if w <= 0 or h <= 0:
            return
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w - 1, x + w - 1)
        y1 = min(self.h - 1, y + h - 1)
        if x0 <= x1 and y0 <= y1:
            self.d.rectangle((x0, y0, x1, y1), fill=rgb(c))

    def fill_round_rect(self, x, y, w, h, r, c):
        if w <= 0 or h <= 0:
            return
        r = max(0, min(int(r), w // 2, h // 2))
        if r == 0:
            self.fill_rect(x, y, w, h, c)
            return
        self.d.rounded_rectangle((x, y, x + w - 1, y + h - 1), radius=r, fill=rgb(c))

    def draw_round_rect(self, x, y, w, h, r, c):
        if w <= 0 or h <= 0:
            return
        r = max(0, min(int(r), w // 2, h // 2))
        if r == 0:
            self.d.rectangle((x, y, x + w - 1, y + h - 1), outline=rgb(c))
        else:
            self.d.rounded_rectangle((x, y, x + w - 1, y + h - 1), radius=r, outline=rgb(c), width=1)

    def fill_circle(self, cx, cy, r, c):
        if r < 0:
            return
        if r == 0:
            if 0 <= cx < self.w and 0 <= cy < self.h:
                self.img.putpixel((cx, cy), rgb(c))
            return
        self.d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=rgb(c))

    def draw_line(self, x0, y0, x1, y1, c):
        self.d.line((x0, y0, x1, y1), fill=rgb(c), width=1)

    def fill_triangle(self, x0, y0, x1, y1, x2, y2, c):
        self.d.polygon(((x0, y0), (x1, y1), (x2, y2)), fill=rgb(c))

    def blit(self, src, dx, dy, sx=0, sy=0, w=None, h=None):
        w = (src.w - sx) if w is None else w
        h = (src.h - sy) if h is None else h
        x0 = max(0, dx)
        y0 = max(0, dy)
        x1 = min(self.w, dx + w)
        y1 = min(self.h, dy + h)
        if x1 <= x0 or y1 <= y0:
            return
        sx0 = sx + (x0 - dx)
        sy0 = sy + (y0 - dy)
        region = src.img.crop((sx0, sy0, sx0 + (x1 - x0), sy0 + (y1 - y0)))
        self.img.paste(region, (x0, y0))


def uiTG(g, x, y, s, f, col, sp=0, align=0):
    w = f.width(s, sp)
    if align == 1:
        x -= w // 2
    elif align == 2:
        x -= w
    cx = x
    for ch in s:
        gd = f.glyphs.get(ord(ch))
        if gd is None:
            cx += 4
            continue
        gw, gh, asc, rows = gd
        ytop = y + f.base - asc
        for r in range(gh):
            yy = ytop + r
            if yy < 0:
                continue
            bits = rows[r]
            run = -1
            for b in range(gw + 1):
                on = (b < gw) and ((bits >> (gw - 1 - b)) & 1)
                if on:
                    if run < 0:
                        run = b
                elif run >= 0:
                    g.hline(cx + run, yy, b - run, col)
                    run = -1
        cx += gw + 1 + sp
    return w


def uiW(f, s, sp=0):
    return f.width(s, sp)


# ---------------------------------------------------------------------------
# хелперы блока вариантов
# ---------------------------------------------------------------------------
tft = None
spr = None
dialBuf = None
uiShd = uiLab = uiVM = uiVA = 0


def uCh(a, b, t):
    return int(a + (b - a) * t)


def uMix24(a, b, t):
    return ((uCh((a >> 16) & 255, (b >> 16) & 255, t) << 16)
            | (uCh((a >> 8) & 255, (b >> 8) & 255, t) << 8)
            | uCh(a & 255, b & 255, t))


def uC24(c):
    return c24(c)


def uBlob(cx, cy, r, tint=U_AMB_T):
    for i in range(24, 0, -1):
        f = i / 24.0
        t = pow(1.0 - f, 1.7) * 0.5
        rad = int(r * f)
        if rad < 1:
            rad = 1
        tft.fill_circle(cx, cy, rad, uC24(uMix24(U_BG24, tint, t)))


def uBlobD(cx, cy, r, tint):
    for i in range(24, 0, -1):
        f = i / 24.0
        t = pow(1.0 - f, 1.7) * 0.5
        rad = int(r * f)
        if rad < 1:
            rad = 1
        tft.fill_circle(cx, cy, rad, uC24(uMix24(D_BG24, tint, t)))


def uCard(x0, y0, x1, y1, rad, fill=U_CARD):
    w = x1 - x0 + 1
    h = y1 - y0 + 1
    tft.fill_round_rect(x0, y0 + 5, w, h, rad, uC24(U_SHD))
    tft.fill_round_rect(x0, y0 + 3, w, h, rad, uC24(U_SH1))
    tft.fill_round_rect(x0, y0 + 1, w, h, rad, uC24(U_SH2))
    tft.fill_round_rect(x0, y0, w, h, rad, fill)
    tft.draw_round_rect(x0, y0, w, h, rad, U_LINE)
    tft.hline(x0 + rad - 2, y0 + 1, w - 2 * (rad - 2), WHITE)


def uDCard(x0, y0, x1, y1, rad, fill):
    w = x1 - x0 + 1
    h = y1 - y0 + 1
    tft.fill_round_rect(x0, y0 + 5, w, h, rad, uC24(D_SHD))
    tft.fill_round_rect(x0, y0 + 3, w, h, rad, uC24(D_SH1))
    tft.fill_round_rect(x0, y0 + 1, w, h, rad, uC24(D_SH2))
    tft.fill_round_rect(x0, y0, w, h, rad, fill)
    tft.draw_round_rect(x0, y0, w, h, rad, D_LINE)
    tft.hline(x0 + rad - 2, y0 + 1, w - 2 * (rad - 2), D_HL)


def uRule(x0, x1, y, col=U_RULE):
    tft.hline(x0, y, x1 - x0 + 1, col)


def uPill(x0, y0, x1, y1, fill):
    tft.fill_round_rect(x0, y0, x1 - x0 + 1, y1 - y0 + 1, (y1 - y0 + 1) // 2, fill)


def uWingLab(x, y, lab, dot):
    tft.fill_circle(x + 4, y + 6, 3, dot)
    uiL(x + 12, y, lab, UF_SML, uiLab, 1)


def uiC(x, y, s, f, col, sp=0):
    return uiTG(tft, x, y, s, f, col, sp, 1)


def uiL(x, y, s, f, col, sp=0):
    return uiTG(tft, x, y, s, f, col, sp, 0)


def uiR(x, y, s, f, col, sp=0):
    return uiTG(tft, x, y, s, f, col, sp, 2)


def uiNumBox(s, f, col, unit, ucol, bg, x, y, sp, dy, h, align, xr):
    uw = uiW(UF_SML, unit, 0) if unit else 0
    tw = uiW(f, s, sp)
    w1 = tw + (uw + 5 if unit else 0)
    b1 = (x - w1) if align == 2 else ((x - w1 // 2) if align == 1 else x)
    bx = b1
    bx1 = b1 + w1
    bw = bx1 - bx + 4
    if bx + bw > xr:
        bw = xr - bx
    if bw < 4:
        bw = 4
    if bw > SPR_W:
        bw = SPR_W
    px = bx - 2
    if px < 0:
        bw -= -px
        px = 0
    spr.fill_screen(bg)
    if dy:
        uiTG(spr, 2 + (b1 - bx), dy, s, f, uiShd, sp, 0)
    uiTG(spr, 2 + (b1 - bx), 0, s, f, col, sp, 0)
    if unit:
        uiTG(spr, 2 + (b1 - bx) + tw + 5, f.base - UF_SML.base, unit, UF_SML, ucol, 0, 0)
    tft.blit(spr, px, y, 0, 0, bw, h)


def uiTxtBox(s, f, col, bg, x, y, sp, h, align, xr):
    w1 = uiW(f, s, sp)
    b1 = (x - w1) if align == 2 else ((x - w1 // 2) if align == 1 else x)
    bx = b1
    bx1 = b1 + w1
    bw = bx1 - bx + 4
    if bx + bw > xr:
        bw = xr - bx
    if bw < 4:
        bw = 4
    if bw > SPR_W:
        bw = SPR_W
    px = bx - 2
    if px < 0:
        bw -= -px
        px = 0
    spr.fill_screen(bg)
    uiTG(spr, 2 + (b1 - bx), 0, s, f, col, sp, 0)
    tft.blit(spr, px, y, 0, 0, bw, h)


def uiBatBox(xR, y, bg):
    col = uiVM if BAT_V > 3.6 else (uiVA if BAT_V > 3.3 else U_DRED)
    if DEMO:
        buf = "ДЕМО"
        col = uiVA
    else:
        buf = "%.2f В" % BAT_V
    uiTxtBox(buf, UF_SML, col, bg, xR, y, 0, 12, 2, 319)


def uiHtxt(d):
    if d > 5:
        return "ЛЕВОЕ ТЯЖЕЛЕЕ", (uiVM if d <= 40 else uiVA)
    if d < -5:
        return "ПРАВОЕ ТЯЖЕЛЕЕ", (uiVM if -d <= 40 else uiVA)
    return "КРЫЛЬЯ РОВНЫ", uiVM


# ---------------------------------------------------------------------------
# приборные шкалы (dialArc … dialNeedle)
# ---------------------------------------------------------------------------
def dialArc(cx, cy, r, a0, a1, w, col):
    n = int(abs(a1 - a0) * 1.6) + 2
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        dialBuf.fill_circle(cx + int(r * math.cos(a)), cy + int(r * math.sin(a)), w // 2, col)


def dialTicks(cMin, cMaj, cShd):
    for k in range(55):
        a = math.radians(DIAL_A0 + 5.0 * k)
        maj = (k % 3 == 0)
        r1 = 43 if maj else 47
        x0 = 64 + int(52 * math.cos(a))
        y0 = 64 + int(52 * math.sin(a))
        x1 = 64 + int(r1 * math.cos(a))
        y1 = 64 + int(r1 * math.sin(a))
        dialBuf.draw_line(x0 + 1, y0 + 1, x1 + 1, y1 + 1, cShd)
        dialBuf.draw_line(x0, y0, x1, y1, cMaj if maj else cMin)
        if maj:
            dialBuf.draw_line(x0 + int(-math.sin(a)), y0 + int(math.cos(a)),
                              x1 + int(-math.sin(a)), y1 + int(math.cos(a)), cMaj)


def dialFrame(d, dark):
    page = D_BG if dark else G_BG
    out = DIAL_D_OUT if dark else DIAL_L_OUT
    edge = DIAL_D_EDGE if dark else DIAL_L_EDGE
    mid = DIAL_D_MID if dark else DIAL_L_MID
    hi = DIAL_D_HI if dark else DIAL_L_HI
    bevHi = DIAL_D_BEVHI if dark else DIAL_L_BEVHI
    bevLo = DIAL_D_BEVLO if dark else DIAL_L_BEVLO
    face24 = DIAL_D_FACE24 if dark else DIAL_L_FACE24
    hil24 = DIAL_D_HIL24 if dark else DIAL_L_HIL24
    dkl24 = DIAL_D_DKL24 if dark else DIAL_L_DKL24
    face = uC24(face24)
    bright = DIAL_D_BRIGHT if dark else DIAL_L_BRIGHT
    shade = DIAL_D_SHADE if dark else DIAL_L_SHADE
    tmin = DIAL_D_TMIN if dark else DIAL_L_TMIN
    tmaj = DIAL_D_TMAJ if dark else DIAL_L_TMAJ
    lab = DIAL_D_LAB if dark else DIAL_L_LAB
    red = DIAL_D_RED if dark else DIAL_L_RED
    dialBuf.fill_screen(page)
    dialBuf.fill_circle(64, 64, 62, out)
    dialBuf.fill_circle(64, 64, 61, edge)
    dialBuf.fill_circle(64, 64, 60, mid)
    dialBuf.fill_circle(64, 64, 58, hi)
    dialBuf.fill_circle(64, 64, 56, face)
    dialArc(64, 64, 59.5, 195, 320, 1, bevHi)
    dialArc(64, 64, 59.5, 20, 110, 1, bevLo)
    dialArc(64, 64, 54.5, 168, 372, 2, shade)
    for k in range(7):
        rr = 26.0 + 3.0 * k
        t = 1.0 - abs(k - 3.0) / 3.0
        dialArc(64, 64, rr, 200, 340, 2, uC24(uMix24(face24, hil24, 0.30 * t)))
        dialArc(64, 64, rr, 20, 160, 2, uC24(uMix24(face24, dkl24, 0.22 * t)))
    dialArc(64, 64, 41.0, 205, 335, 1, bright)
    dialArc(64, 64, 50.0, 364, 405, 3, red)
    dialTicks(tmin, tmaj, shade)
    uiTG(dialBuf, 41, 81, "50" if d else "100", UF_SML, lab, 0, 1)
    uiTG(dialBuf, 64, 28, "100" if d else "2000", UF_SML, lab, 0, 1)
    uiTG(dialBuf, 87, 81, "145" if d else "5 КГ", UF_SML, lab, 0, 1)


def dialPush(x, y):
    tft.blit(dialBuf, x, y, 0, 0, DIAL_W, DIAL_H)


def dialAngle(d, v):
    lo = 50.0 if d else 100.0
    md = 100.0 if d else 2000.0
    hi = 145.0 if d else 5000.0
    if v <= lo:
        return DIAL_A0
    if v >= hi:
        return DIAL_A1
    if v <= md:
        return 270.0 - (270.0 - DIAL_A0) * (v - lo) / (md - lo)
    return 270.0 + (DIAL_A1 - 270.0) * (v - md) / (hi - md)


def dialNeedle(x, y, dark, d, v):
    cn = DIAL_D_NEEDLE if dark else DIAL_L_NEEDLE
    ch = DIAL_D_NHI if dark else DIAL_L_NHI
    cs = DIAL_D_NSH if dark else DIAL_L_NSH
    a = math.radians(dialAngle(d, v))
    ca = math.cos(a)
    sa = math.sin(a)
    nx = -sa
    ny = ca
    cx = x + 64
    cy = y + 64
    bx0 = cx + int(40 * ca - 3.5 * nx)
    by0 = cy + int(40 * sa - 3.5 * ny)
    bx1 = cx + int(40 * ca + 3.5 * nx)
    by1 = cy + int(40 * sa + 3.5 * ny)
    tx = cx + int(58 * ca)
    ty = cy + int(58 * sa)
    tft.fill_triangle(bx0 + 1, by0 + 1, bx1 + 1, by1 + 1, tx + 1, ty + 1, cs)
    tft.fill_triangle(bx0, by0, bx1, by1, tx, ty, cn)
    tft.draw_line(bx0, by0, tx, ty, ch)


# ---------------------------------------------------------------------------
# 10 вариантов: uiSt1…uiSt10 (кадр) и uiVa1…uiVa10 (значения)
# ---------------------------------------------------------------------------
def st1():
    global uiShd, uiLab, uiVM, uiVA
    uiShd = D_TXSH; uiLab = D_MUT; uiVM = D_MINT; uiVA = D_AMBER
    tft.fill_screen(D_BG)
    uBlobD(46, 36, 84, D_MINT_T)
    uBlobD(286, 146, 84, D_AMB_T)
    uDCard(8, 8, 148, 162, 22, D_CARD9)
    uDCard(156, 8, 312, 162, 22, D_WHITE)
    uiL(20, 14, "ЦЕНТР ТЯЖЕСТИ", UF_SML, D_GRN_L, 1)
    uRule(20, 136, 92, D_RULE9)
    uiL(168, 14, "МАССА", UF_SML, D_GRN_L, 1)
    uRule(168, 300, 88, D_LINE)
    uWingLab(168, 96, "ЛЕВОЕ", D_MINT)
    uWingLab(168, 126, "ПРАВОЕ", D_BLUE)
    uiL(20, 148, "1/10", UF_SML, D_MUT, 0)


def st2():
    global uiShd, uiLab, uiVM, uiVA
    uiShd = U_TXSH; uiLab = G_MUT; uiVM = G_MINT; uiVA = G_AMBER
    tft.fill_screen(G_BG)
    uBlob(36, 14, 80, G_MINT_T)
    uBlob(302, 162, 92, G_BLUE_T)
    uCard(8, 22, 152, 106, 18, G_WHITE)
    uCard(160, 22, 312, 106, 18, G_WHITE)
    uCard(8, 114, 176, 162, 15, G_WHITE)
    uCard(184, 114, 312, 162, 15, G_WHITE)
    uiL(18, 26, "ЦТ", UF_SML, G_FAINT, 2)
    uiL(170, 26, "МАССА", UF_SML, G_FAINT, 2)
    uWingLab(194, 119, "ЛЕВ", G_MINT)
    uWingLab(194, 138, "ПРАВ", G_BLUE)
    uiL(2, 4, "2/10", UF_SML, G_FAINT, 0)


def st3():
    global uiShd, uiLab, uiVM, uiVA
    uiShd = U_TXSH; uiLab = G_MUT; uiVM = G_MINT; uiVA = G_AMBER
    tft.fill_screen(G_BG)
    uBlob(56, 18, 76, U_AMB_T)
    uBlob(286, 152, 84, U_AMB_T)
    uCard(6, 6, 313, 156, 18, U_CARD)
    uiL(22, 13, "CG SCALE · ВЗВЕШИВАНИЕ", UF_SML, U_WARM, 1)
    uiR(256, 13, "3/10", UF_SML, U_ROWL, 0)
    uRule(22, 297, 29, U_RULE)
    uiR(297, 37, "ЦЕНТР", UF_SML, U_WARM, 1)
    uiR(297, 52, "ТЯЖЕСТИ", UF_SML, U_WARM, 1)
    uRule(22, 297, 81, U_RULE)
    uiL(22, 91, "МАССА", UF_SML, U_ROWL, 1)
    uiL(22, 115, "ЛЕВОЕ", UF_SML, U_ROWL, 1)
    uiL(180, 115, "ПРАВОЕ", UF_SML, U_ROWL, 1)
    uRule(22, 297, 133, U_RULE)


def st4():
    global uiShd, uiLab, uiVM, uiVA
    uiShd = U_TXSH; uiLab = G_MUT; uiVM = G_MINT; uiVA = G_AMBER
    tft.fill_screen(G_BG)
    uBlob(46, 36, 84, G_MINT_T)
    uBlob(286, 146, 84, U_AMB_T)
    uCard(8, 8, 148, 162, 22, G_CARD9)
    uCard(156, 8, 312, 162, 22, G_WHITE)
    uiL(20, 14, "ЦЕНТР ТЯЖЕСТИ", UF_SML, G_GRN_L, 1)
    uRule(20, 136, 92, G_RULE9)
    uiL(168, 14, "МАССА", UF_SML, G_GRN_L, 1)
    uRule(168, 300, 88, G_LINE)
    uWingLab(168, 96, "ЛЕВОЕ", G_MINT)
    uWingLab(168, 126, "ПРАВОЕ", G_BLUE)
    uiL(20, 148, "4/10", UF_SML, G_MUT, 0)


def st5():
    global uiShd, uiLab, uiVM, uiVA
    uiShd = D_TXSH; uiLab = D_MUT; uiVM = D_MINT; uiVA = D_AMBER
    tft.fill_screen(D_BG)
    uBlobD(36, 14, 80, D_MINT_T)
    uBlobD(302, 162, 92, D_BLUE_T)
    uDCard(8, 22, 152, 106, 18, D_WHITE)
    uDCard(160, 22, 312, 106, 18, D_WHITE)
    uDCard(8, 114, 176, 162, 15, D_WHITE)
    uDCard(184, 114, 312, 162, 15, D_WHITE)
    uiL(18, 26, "ЦТ", UF_SML, D_FAINT, 2)
    uiL(170, 26, "МАССА", UF_SML, D_FAINT, 2)
    uWingLab(194, 119, "ЛЕВ", D_MINT)
    uWingLab(194, 138, "ПРАВ", D_BLUE)
    uiL(2, 4, "5/10", UF_SML, D_FAINT, 0)


def st6():
    global uiShd, uiLab, uiVM, uiVA
    uiShd = D_TXSH; uiLab = D_MUT; uiVM = D_MINT; uiVA = D_AMBER
    tft.fill_screen(D_BG)
    uBlobD(40, 34, 96, D_MINT_T)
    uBlobD(296, 152, 84, D_MINT_T)
    uDCard(8, 22, 312, 104, 20, D_CARD2)
    uDCard(8, 112, 156, 162, 15, D_WHITE)
    uDCard(164, 112, 312, 162, 15, D_WHITE)
    uiL(22, 26, "ЦЕНТР ТЯЖЕСТИ", UF_SML, D_GRN_L, 1)
    uiR(300, 26, "МАССА", UF_SML, D_GRN_L, 1)
    uWingLab(174, 117, "ЛЕВОЕ", D_MINT)
    uWingLab(174, 137, "ПРАВОЕ", D_BLUE)
    uiL(2, 4, "6/10", UF_SML, D_FAINT, 0)


def st7():
    global uiShd, uiLab, uiVM, uiVA
    uiShd = D_TXSH; uiLab = D_MUT; uiVM = D_MINT; uiVA = D_AMBER
    tft.fill_screen(D_BG)
    uBlobD(160, 54, 116, D_BLUE_T)
    uBlobD(34, 152, 70, D_MINT_T)
    uDCard(8, 18, 312, 162, 22, D_WHITE)
    uiC(160, 24, "ЦЕНТР ТЯЖЕСТИ, ММ", UF_SML, D_FAINT, 2)
    uRule(98, 222, 92, D_LINE)
    uPill(50, 134, 270, 160, D_PILL5)
    uiC(66, 122, "МАССА", UF_SML, D_FAINT, 1)
    uiC(160, 122, "ЛЕВОЕ", UF_SML, D_FAINT, 1)
    uiC(254, 122, "ПРАВОЕ", UF_SML, D_FAINT, 1)
    uiL(2, 2, "7/10", UF_SML, D_FAINT, 0)


def st8():
    global uiShd, uiLab, uiVM, uiVA
    uiShd = D_TXSH; uiLab = D_MUT; uiVM = D_MINT; uiVA = D_AMBER
    tft.fill_screen(D_BG)
    uBlobD(56, 18, 76, D_AMB_T)
    uBlobD(286, 152, 84, D_AMB_T)
    uDCard(6, 6, 313, 156, 18, D_WCARD)
    uiL(22, 13, "CG SCALE · ВЗВЕШИВАНИЕ", UF_SML, D_WWARM, 1)
    uiR(256, 13, "8/10", UF_SML, D_WROWL, 0)
    uRule(22, 297, 29, D_WRULE)
    uiR(297, 37, "ЦЕНТР", UF_SML, D_WWARM, 1)
    uiR(297, 52, "ТЯЖЕСТИ", UF_SML, D_WWARM, 1)
    uRule(22, 297, 81, D_WRULE)
    uiL(22, 91, "МАССА", UF_SML, D_WROWL, 1)
    uiL(22, 115, "ЛЕВОЕ", UF_SML, D_WROWL, 1)
    uiL(180, 115, "ПРАВОЕ", UF_SML, D_WROWL, 1)
    uRule(22, 297, 133, D_WRULE)


def st9():
    global uiShd, uiLab, uiVM, uiVA
    uiShd = U_TXSH; uiLab = G_MUT; uiVM = G_MINT; uiVA = G_AMBER
    tft.fill_screen(G_BG)
    dialFrame(0, 0); dialPush(0, 2)
    dialFrame(1, 0); dialPush(192, 2)
    uiC(160, 3, "9/10", UF_SML, G_FAINT, 0)


def st10():
    global uiShd, uiLab, uiVM, uiVA
    uiShd = D_TXSH; uiLab = D_MUT; uiVM = D_MINT; uiVA = D_AMBER
    tft.fill_screen(D_BG)
    dialFrame(0, 1); dialPush(0, 2)
    dialFrame(1, 1); dialPush(192, 2)
    uiC(160, 3, "10/10", UF_SML, D_FAINT, 0)


def va1(mi, li, ri, d, cg):
    global uiShd, uiLab, uiVM, uiVA
    uiShd = D_TXSH; uiLab = D_MUT; uiVM = D_MINT; uiVA = D_AMBER
    uiBatBox(136, 148, D_CARD9)
    uiNumBox("%.1f" % cg, UF_XL, D_GRN_V, "мм", D_GRN_L, D_CARD9, 18, 37, 2, 3, 46, 0, 146)
    ht, col = uiHtxt(d)
    uiTxtBox(ht, UF_SML, D_GRN_L, D_CARD9, 20, 99, 1, 12, 0, 319)
    uiTxtBox(("НА %d г" % abs(d)) if abs(d) > 5 else "", UF_MD2, col, D_CARD9, 18, 116, 0, 17, 0, 319)
    uiNumBox("%d" % mi, UF_XL, D_GRN_V, "г", D_GRN_L, D_WHITE, 166, 37, 2, 3, 46, 0, 310)
    uiTxtBox("%d г" % li, UF_MD2, D_INK, D_WHITE, 300, 96, 0, 17, 2, 319)
    uiTxtBox("%d г" % ri, UF_MD2, D_INK, D_WHITE, 300, 126, 0, 17, 2, 319)


def va2(mi, li, ri, d, cg):
    global uiShd, uiLab, uiVM, uiVA
    uiShd = U_TXSH; uiLab = G_MUT; uiVM = G_MINT; uiVA = G_AMBER
    uiNumBox("%.1f" % cg, UF_XL, G_INK, "мм", G_MUT, G_WHITE, 16, 50, 2, 3, 46, 0, 150)
    uiNumBox("%d" % mi, UF_XL, G_INK, "г", G_MUT, G_WHITE, 168, 50, 2, 3, 46, 0, 310)
    ht, col = uiHtxt(d)
    uiTxtBox(ht, UF_SML, G_FAINT, G_WHITE, 18, 118, 1, 12, 0, 319)
    uiTxtBox(("НА %d г" % abs(d)) if abs(d) > 5 else "", UF_MD2, col, G_WHITE, 16, 137, 0, 17, 0, 319)
    uiTxtBox("%d г" % li, UF_SML, G_INK, G_WHITE, 300, 119, 0, 12, 2, 319)
    uiTxtBox("%d г" % ri, UF_SML, G_INK, G_WHITE, 300, 138, 0, 12, 2, 319)
    uiBatBox(312, 5, G_BG)


def va3(mi, li, ri, d, cg):
    global uiShd, uiLab, uiVM, uiVA
    uiShd = U_TXSH; uiLab = G_MUT; uiVM = G_MINT; uiVA = G_AMBER
    uiBatBox(297, 13, U_CARD)
    uiNumBox("%.1f" % cg, UF_XL, U_INK, "мм", U_WARM, U_CARD, 22, 33, 2, 3, 46, 0, 310)
    uiNumBox("%d" % mi, UF_BIG, U_INK, "г", U_WARM, U_CARD, 297, 84, 1, 2, 28, 2, 310)
    uiTxtBox("%d г" % li, UF_MD2, U_INK, U_CARD, 140, 113, 0, 17, 2, 319)
    uiTxtBox("%d г" % ri, UF_MD2, U_INK, U_CARD, 297, 113, 0, 17, 2, 319)
    ht, col = uiHtxt(d)
    buf = ("%s НА %d г" % (ht, abs(d))) if abs(d) > 5 else ht
    uiTxtBox(buf, UF_MD2, col, U_CARD, 22, 136, 0, 17, 0, 319)


def va4(mi, li, ri, d, cg):
    global uiShd, uiLab, uiVM, uiVA
    uiShd = U_TXSH; uiLab = G_MUT; uiVM = G_MINT; uiVA = G_AMBER
    uiBatBox(136, 148, G_CARD9)
    uiNumBox("%.1f" % cg, UF_XL, G_GRN_V, "мм", G_GRN_L, G_CARD9, 18, 37, 2, 3, 46, 0, 146)
    ht, col = uiHtxt(d)
    uiTxtBox(ht, UF_SML, G_GRN_L, G_CARD9, 20, 99, 1, 12, 0, 319)
    uiTxtBox(("НА %d г" % abs(d)) if abs(d) > 5 else "", UF_MD2, col, G_CARD9, 18, 116, 0, 17, 0, 319)
    uiNumBox("%d" % mi, UF_XL, G_GRN_V, "г", G_GRN_L, G_WHITE, 166, 37, 2, 3, 46, 0, 310)
    uiTxtBox("%d г" % li, UF_MD2, G_INK, G_WHITE, 300, 96, 0, 17, 2, 319)
    uiTxtBox("%d г" % ri, UF_MD2, G_INK, G_WHITE, 300, 126, 0, 17, 2, 319)


def va5(mi, li, ri, d, cg):
    global uiShd, uiLab, uiVM, uiVA
    uiShd = D_TXSH; uiLab = D_MUT; uiVM = D_MINT; uiVA = D_AMBER
    uiNumBox("%.1f" % cg, UF_XL, D_INK, "мм", D_MUT, D_WHITE, 16, 50, 2, 3, 46, 0, 150)
    uiNumBox("%d" % mi, UF_XL, D_INK, "г", D_MUT, D_WHITE, 168, 50, 2, 3, 46, 0, 310)
    ht, col = uiHtxt(d)
    uiTxtBox(ht, UF_SML, D_FAINT, D_WHITE, 18, 118, 1, 12, 0, 319)
    uiTxtBox(("НА %d г" % abs(d)) if abs(d) > 5 else "", UF_MD2, col, D_WHITE, 16, 137, 0, 17, 0, 319)
    uiTxtBox("%d г" % li, UF_SML, D_INK, D_WHITE, 300, 119, 0, 12, 2, 319)
    uiTxtBox("%d г" % ri, UF_SML, D_INK, D_WHITE, 300, 138, 0, 12, 2, 319)
    uiBatBox(312, 5, D_BG)


def va6(mi, li, ri, d, cg):
    global uiShd, uiLab, uiVM, uiVA
    uiShd = D_TXSH; uiLab = D_MUT; uiVM = D_MINT; uiVA = D_AMBER
    uiNumBox("%.1f" % cg, UF_XL, D_GRN_V, "мм", D_GRN_L, D_CARD2, 20, 50, 2, 3, 46, 0, 310)
    uiNumBox("%d" % mi, UF_XL, D_INK, "г", D_MUT, D_CARD2, 300, 50, 2, 3, 46, 2, 310)
    ht, col = uiHtxt(d)
    uiTxtBox(ht, UF_SML, D_FAINT, D_WHITE, 20, 115, 1, 12, 0, 319)
    uiTxtBox(("НА %d г" % abs(d)) if abs(d) > 5 else "", UF_MD2, col, D_WHITE, 18, 131, 0, 17, 0, 319)
    uiTxtBox("%d г" % li, UF_SML, D_INK, D_WHITE, 302, 117, 0, 12, 2, 319)
    uiTxtBox("%d г" % ri, UF_SML, D_INK, D_WHITE, 302, 137, 0, 12, 2, 319)
    uiBatBox(312, 5, D_BG)


def va7(mi, li, ri, d, cg):
    global uiShd, uiLab, uiVM, uiVA
    uiShd = D_TXSH; uiLab = D_MUT; uiVM = D_MINT; uiVA = D_AMBER
    uiNumBox("%.1f" % cg, UF_XL, D_INK, None, D_MUT, D_WHITE, 160, 46, 2, 3, 46, 1, 319)
    uiNumBox("%d" % mi, UF_BIG, D_INK, "г", D_MUT, D_WHITE, 66, 94, 1, 2, 28, 1, 319)
    uiTxtBox("%d г" % li, UF_MD2, D_INK, D_WHITE, 160, 103, 0, 17, 1, 319)
    uiTxtBox("%d г" % ri, UF_MD2, D_INK, D_WHITE, 254, 103, 0, 17, 1, 319)
    ht, col = uiHtxt(d)
    buf = ("%s НА %d г" % (ht, abs(d))) if abs(d) > 5 else ht
    uiTxtBox(buf, UF_MD2, col, D_PILL5, 160, 141, 0, 17, 1, 319)
    uiBatBox(312, 3, D_BG)


def va8(mi, li, ri, d, cg):
    global uiShd, uiLab, uiVM, uiVA
    uiShd = D_TXSH; uiLab = D_MUT; uiVM = D_MINT; uiVA = D_AMBER
    uiBatBox(297, 13, D_WCARD)
    uiNumBox("%.1f" % cg, UF_XL, D_WINK, "мм", D_WWARM, D_WCARD, 22, 33, 2, 3, 46, 0, 310)
    uiNumBox("%d" % mi, UF_BIG, D_WINK, "г", D_WWARM, D_WCARD, 297, 84, 1, 2, 28, 2, 310)
    uiTxtBox("%d г" % li, UF_MD2, D_WINK, D_WCARD, 140, 113, 0, 17, 2, 319)
    uiTxtBox("%d г" % ri, UF_MD2, D_WINK, D_WCARD, 297, 113, 0, 17, 2, 319)
    ht, col = uiHtxt(d)
    buf = ("%s НА %d г" % (ht, abs(d))) if abs(d) > 5 else ht
    uiTxtBox(buf, UF_MD2, col, D_WCARD, 22, 136, 0, 17, 0, 319)


def va9(mi, li, ri, d, cg):
    global uiShd, uiLab, uiVM, uiVA
    uiShd = U_TXSH; uiLab = G_MUT; uiVM = G_MINT; uiVA = G_AMBER
    mv = mi if mi <= 5000 else 5000
    dialFrame(0, 0); dialPush(0, 2)
    uiNumBox("%d" % mi, UF_BIG, G_INK, "г", G_MUT, G_BG, 64, 53, 1, 2, 28, 1, 319)
    dialNeedle(0, 2, 0, 0, mv)
    dialFrame(1, 0); dialPush(192, 2)
    uiNumBox("%.1f" % cg, UF_BIG, G_INK, "мм", G_MUT, G_BG, 256, 53, 1, 2, 28, 1, 319)
    dialNeedle(192, 2, 0, 1, cg)
    uiBatBox(188, 18, G_BG)
    ht, col = uiHtxt(d)
    buf = ("%s НА %d г" % (ht, abs(d))) if abs(d) > 5 else ht
    uiTxtBox(buf, UF_MD2, col, G_BG, 160, 133, 0, 17, 1, 319)


def va10(mi, li, ri, d, cg):
    global uiShd, uiLab, uiVM, uiVA
    uiShd = D_TXSH; uiLab = D_MUT; uiVM = D_MINT; uiVA = D_AMBER
    mv = mi if mi <= 5000 else 5000
    dialFrame(0, 1); dialPush(0, 2)
    uiNumBox("%d" % mi, UF_BIG, D_INK, "г", D_MUT, D_BG, 64, 53, 1, 2, 28, 1, 319)
    dialNeedle(0, 2, 1, 0, mv)
    dialFrame(1, 1); dialPush(192, 2)
    uiNumBox("%.1f" % cg, UF_BIG, D_INK, "мм", D_MUT, D_BG, 256, 53, 1, 2, 28, 1, 319)
    dialNeedle(192, 2, 1, 1, cg)
    uiBatBox(188, 18, D_BG)
    ht, col = uiHtxt(d)
    buf = ("%s НА %d г" % (ht, abs(d))) if abs(d) > 5 else ht
    uiTxtBox(buf, UF_MD2, col, D_BG, 160, 133, 0, 17, 1, 319)


ST = [st1, st2, st3, st4, st5, st6, st7, st8, st9, st10]
VA = [va1, va2, va3, va4, va5, va6, va7, va8, va9, va10]

LABELS = [
    "1/10 · тёмная (две карточки)",
    "2/10 · светлая 2×2",
    "3/10 · светлая «ЧЕК»",
    "4/10 · светлая (две карточки)",
    "5/10 · тёмная 2×2",
    "6/10 · тёмная (ЦТ+масса сверху)",
    "7/10 · тёмная «витрина» ЦТ",
    "8/10 · тёмная «ЧЕК»",
    "9/10 · светлая приборная шкала",
    "10/10 · тёмная приборная шкала",
]


def render(idx, vals):
    global uiShd, uiLab, uiVM, uiVA
    mi, li, ri, cg = vals
    tft.fill_screen(0)
    ST[idx]()
    VA[idx](mi, li, ri, li - ri, cg)
    return tft.img.copy()


def label_font(size):
    for p in (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\segoeui.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


def make_sheet(screens, labels, out_path):
    scale = 2
    cw, ch = SCR_W * scale, SCR_H * scale
    pad, lab_h = 14, 30
    cols = 2
    rows = (len(screens) + cols - 1) // cols
    W = pad * 2 + cols * cw + (cols - 1) * pad
    H = pad * 2 + rows * (lab_h + ch) + (rows - 1) * pad
    sheet = Image.new("RGB", (W, H), (16, 19, 24))
    d = ImageDraw.Draw(sheet)
    f = label_font(19)
    for i, (im, lab) in enumerate(zip(screens, labels)):
        cx = pad + (i % cols) * (cw + pad)
        cy = pad + (i // cols) * (ch + lab_h + pad)
        d.text((cx + 2, cy + 4), lab, fill=(214, 222, 234), font=f)
        sheet.paste(im.resize((cw, ch), Image.NEAREST), (cx, cy + lab_h))
        d.rectangle((cx - 1, cy + lab_h - 1, cx + cw, cy + lab_h + ch), outline=(60, 68, 82))
    sheet.save(out_path)
    return W, H


def main():
    global tft, spr, dialBuf
    load_fonts()
    tft = Canvas(SCR_W, SCR_H)
    spr = Canvas(SPR_W, SPR_H)
    dialBuf = Canvas(DIAL_W, DIAL_H)

    if len(sys.argv) > 1:
        out_dir = Path(sys.argv[1])
    else:
        out_dir = Path(os.environ.get("TEMP", ".")) / "opencode" / "prev" / "rad"
    out_dir.mkdir(parents=True, exist_ok=True)

    typ = [render(i, TYPICAL) for i in range(10)]
    for i, im in enumerate(typ):
        im.save(out_dir / ("v%02d.png" % (i + 1)))
    w, h = make_sheet(typ, LABELS, out_dir / "v_all10.png")
    print("v_all10.png %dx%d -> %s" % (w, h, out_dir / "v_all10.png"))

    worst = [render(i, WORST) for i in range(10)]
    w, h = make_sheet(worst, [l + "  [крайние]" for l in LABELS], out_dir / "v_all10_worst.png")
    print("v_all10_worst.png %dx%d -> %s" % (w, h, out_dir / "v_all10_worst.png"))


if __name__ == "__main__":
    main()
