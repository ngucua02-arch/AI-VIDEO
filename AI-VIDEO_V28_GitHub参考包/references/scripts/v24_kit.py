#!/usr/bin/env python3
"""
V2.4 Flagship Shared UI, Camera, Cursor & Audio Polish Kit for 《2036 年的聊天窗口》
Strictly implements AI_VIDEO_DEV_SPEC.md (V2.4):
  - Liquid-glass midnight-sapphire Blue Whale App Logo (Apple Design Award craft)
  - 4x supersampled Windows 11 tray icons (3-arc Wi-Fi, Speaker, WeChat, 110, GPS)
  - 8-row authentic PC WeChat contact ecosystem with 4-grid & 9-grid real photo group avatars
  - Native PC WeChat white small-text "✓ 转换完成" voice-to-text bubble (zero colored-border fake cards)
  - Strict "0.45s Fast Move -> Click -> 100% Hold Still" cursor physics (ZERO drift)
  - Smooth non-clipping Virtual Camera Pan & Zoom (1.00x - 1.38x)
  - Cross-device Smartphone Lockscreen notification cutaway
"""

import math
import os
import wave
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter, sosfilt

BASE_DIR = "/working_dir/c_5eb76e63b684d79a"
AVATAR_MO_PATH = os.path.join(BASE_DIR, "user_uploaded_files/ttl=63d/tool_generated/watermarked_img_13800659903210373574.jpg")
AVATAR_DAD_PATH = os.path.join(BASE_DIR, "user_uploaded_files/ttl=63d/tool_generated/watermarked_img_18162126640793788749.jpg")
RIVER_V5_PATH = os.path.join(BASE_DIR, "user_uploaded_files/ttl=63d/tool_generated/watermarked_img_3644060809893133778.jpg")
WHALE_LOGO_PATH = os.path.join(BASE_DIR, "user_uploaded_files/ttl=63d/tool_generated/watermarked_img_8231465338620506840.jpg")
AVATAR_GRID_PATH = os.path.join(BASE_DIR, "user_uploaded_files/ttl=63d/tool_generated/watermarked_img_9681633476398971592.jpg")

FONT_REG_PATH = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FONT_BOLD_PATH = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"

W, H = 1080, 1920
SX, SY, SW, SH = 60, 64, 960, 1706
TB_H = 66
TB_Y = SY + SH - TB_H

_FONTS = {}
def get_font(size, bold=False):
    k = (size, bold)
    if k not in _FONTS:
        _FONTS[k] = ImageFont.truetype(FONT_BOLD_PATH if bold else FONT_REG_PATH, size, index=2)
    return _FONTS[k]


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def smoothstep(u):
    u = clamp(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def round_rect(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def make_rounded_icon(pil_im, size, radius):
    im = pil_im.resize((size, size), Image.Resampling.LANCZOS).convert("RGBA")
    mask = Image.new("L", (size * 4, size * 4), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle((0, 0, size * 4 - 1, size * 4 - 1), radius=radius * 4, fill=255)
    mask = mask.resize((size, size), Image.Resampling.LANCZOS)
    im.putalpha(mask)
    return im


class V24Assets:
    def __init__(self):
        # 1. Liquid-Glass Sapphire Whale Logo
        raw_w = Image.open(WHALE_LOGO_PATH).convert("RGB")
        rw, rh = raw_w.size
        crop_w = raw_w.crop((int(rw * 0.165), int(rh * 0.165), int(rw * 0.835), int(rh * 0.835)))
        self.whale = {
            sz: make_rounded_icon(crop_w, sz, max(6, sz // 4))
            for sz in [32, 34, 36, 42, 84]
        }

        # 2. 4x Supersampled Win11 Tray & App Icons
        S = 4
        col = (38, 48, 66, 255)

        wf = Image.new("RGBA", (24 * S, 20 * S), (0, 0, 0, 0))
        wd = ImageDraw.Draw(wf)
        cx, cy = 12 * S, 16 * S
        wd.ellipse((cx - 2 * S, cy - 2 * S, cx + 2 * S, cy + 2 * S), fill=col)
        for r in [6 * S, 10 * S, 14 * S]:
            wd.arc((cx - r, cy - r, cx + r, cy + r), start=226, end=314, fill=col, width=int(1.8 * S))
        self.wifi = wf.resize((24, 20), Image.Resampling.LANCZOS)

        sp = Image.new("RGBA", (22 * S, 20 * S), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sp)
        sd.polygon([(3*S, 7*S), (7*S, 7*S), (12*S, 3*S), (12*S, 17*S), (7*S, 13*S), (3*S, 13*S)], fill=col)
        sd.arc((11*S, 6*S, 17*S, 14*S), start=305, end=55, fill=col, width=int(1.6*S))
        sd.arc((12*S, 3*S, 21*S, 17*S), start=305, end=55, fill=col, width=int(1.6*S))
        self.speaker = sp.resize((22, 20), Image.Resampling.LANCZOS)

        wc = Image.new("RGBA", (34 * S, 34 * S), (0, 0, 0, 0))
        cd = ImageDraw.Draw(wc)
        cd.rounded_rectangle((0, 0, 34*S - 1, 34*S - 1), radius=8*S, fill=(7, 193, 96, 255))
        cd.ellipse((5*S, 6*S, 21*S, 19*S), fill=(255, 255, 255, 255))
        cd.polygon([(8*S, 17*S), (6*S, 22*S), (13*S, 18*S)], fill=(255, 255, 255, 255))
        cd.ellipse((10*S, 10*S, 12*S, 12*S), fill=(7, 193, 96, 255))
        cd.ellipse((15*S, 10*S, 17*S, 12*S), fill=(7, 193, 96, 255))
        cd.ellipse((14*S, 14*S, 29*S, 26*S), fill=(235, 252, 242, 255))
        cd.polygon([(25*S, 24*S), (28*S, 28*S), (21*S, 25*S)], fill=(235, 252, 242, 255))
        cd.ellipse((19*S, 18*S, 21*S, 20*S), fill=(7, 193, 96, 255))
        cd.ellipse((23*S, 18*S, 25*S, 20*S), fill=(7, 193, 96, 255))
        self.wechat_tb = wc.resize((34, 34), Image.Resampling.LANCZOS)

        # Police 110 & GPS & Browser 4x SS icons
        pol = Image.new("RGBA", (34 * S, 34 * S), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pol)
        pd.rounded_rectangle((0, 0, 34*S - 1, 34*S - 1), radius=8*S, fill=(29, 78, 216, 255))
        pd.polygon([(17*S, 5*S), (28*S, 10*S), (26*S, 23*S), (17*S, 29*S), (8*S, 23*S), (6*S, 10*S)], outline=(255, 255, 255, 240), width=2*S)
        self.police_tb = pol.resize((34, 34), Image.Resampling.LANCZOS)

        gps = Image.new("RGBA", (34 * S, 34 * S), (0, 0, 0, 0))
        gd = ImageDraw.Draw(gps)
        gd.rounded_rectangle((0, 0, 34*S - 1, 34*S - 1), radius=8*S, fill=(239, 68, 68, 255))
        gd.ellipse((10*S, 7*S, 24*S, 21*S), fill=(255, 255, 255, 255))
        gd.polygon([(11*S, 17*S), (17*S, 28*S), (23*S, 17*S)], fill=(255, 255, 255, 255))
        gd.ellipse((14*S, 11*S, 20*S, 17*S), fill=(239, 68, 68, 255))
        self.gps_tb = gps.resize((34, 34), Image.Resampling.LANCZOS)

        def ss_service(bg_col, kind):
            im = Image.new("RGBA", (44 * S, 44 * S), (0, 0, 0, 0))
            dd = ImageDraw.Draw(im)
            dd.rounded_rectangle((0, 0, 44*S - 1, 44*S - 1), radius=5*S, fill=bg_col)
            if kind == "file":
                dd.rounded_rectangle((11*S, 9*S, 33*S, 35*S), radius=3*S, fill=(255, 255, 255, 255))
                dd.line((16*S, 17*S, 28*S, 17*S), fill=bg_col, width=2*S)
                dd.line((16*S, 23*S, 28*S, 23*S), fill=bg_col, width=2*S)
                dd.line((16*S, 29*S, 23*S, 29*S), fill=bg_col, width=2*S)
            elif kind == "sub":
                dd.rounded_rectangle((9*S, 12*S, 35*S, 33*S), radius=3*S, fill=(255, 255, 255, 255))
                dd.line((14*S, 19*S, 30*S, 19*S), fill=bg_col, width=2*S)
                dd.line((14*S, 25*S, 24*S, 25*S), fill=bg_col, width=2*S)
            else:
                dd.rounded_rectangle((10*S, 12*S, 34*S, 34*S), radius=3*S, fill=(255, 255, 255, 255))
                dd.line((10*S, 20*S, 34*S, 20*S), fill=bg_col, width=2*S)
                dd.line((22*S, 12*S, 22*S, 20*S), fill=bg_col, width=2*S)
            return im.resize((44, 44), Image.Resampling.LANCZOS)

        self.file_helper = ss_service((16, 185, 129, 255), "file")
        self.subscriptions = ss_service((59, 130, 246, 255), "sub")
        self.parcel = ss_service((245, 158, 11, 255), "parcel")

        # 3. 3x3 Real Lifestyle Avatars + 4-Grid / 9-Grid Group Mosaics
        av_mo = Image.open(AVATAR_MO_PATH).convert("RGB")
        av_dad = Image.open(AVATAR_DAD_PATH).convert("RGB")
        river = Image.open(RIVER_V5_PATH).convert("RGB")
        g = Image.open(AVATAR_GRID_PATH).convert("RGB")
        gw, gh = g.size
        tiles = []
        for r in range(3):
            for c in range(3):
                tiles.append(g.crop((
                    int((c / 3.0 + 0.015) * gw), int((r / 3.0 + 0.015) * gh),
                    int(((c + 1) / 3.0 - 0.015) * gw), int(((r + 1) / 3.0 - 0.015) * gh),
                )))

        def mosaic(imgs, gn, size=44):
            bg = Image.new("RGB", (size, size), (221, 223, 226))
            pad = 2
            cell = (size - pad * (gn + 1)) // gn
            for idx in range(min(len(imgs), gn * gn)):
                rr, cc = divmod(idx, gn)
                bg.paste(imgs[idx].resize((cell, cell), Image.Resampling.LANCZOS), (pad + cc * (cell + pad), pad + rr * (cell + pad)))
            return make_rounded_icon(bg, size, 5)

        self.avs = {
            "mo": make_rounded_icon(av_mo, 44, 5),
            "dad": make_rounded_icon(av_dad, 44, 5),
            "grp_rd": mosaic([av_mo, tiles[2], tiles[3], tiles[4], tiles[5], tiles[6], tiles[7], tiles[8], tiles[0]], 3, 44),
            "grp_prop": mosaic([river, tiles[1], tiles[4], tiles[6]], 2, 44),
            "grp_dorm": mosaic([av_mo, tiles[0], tiles[2], tiles[7]], 2, 44),
            "laozhang": make_rounded_icon(tiles[1], 44, 5),
        }

    def paste_whale(self, img, cx, cy, r=17):
        sz = 84 if r >= 34 else (36 if r >= 18 else (34 if r >= 17 else 32))
        ic = self.whale[sz]
        img.paste(ic, (int(cx - sz // 2), int(cy - sz // 2)), ic)


def draw_v24_taskbar(img, d, active_app, clock_str, temp_str, wth_str, app_list, assets):
    d.rectangle((SX, TB_Y, SX + SW, SY + SH), fill=(241, 245, 250))
    d.line((SX, TB_Y, SX + SW, TB_Y), fill=(208, 215, 226), width=1)

    d.ellipse((SX + 18, TB_Y + 16, SX + 40, TB_Y + 38), fill=(250, 204, 21))
    d.rounded_rectangle((SX + 27, TB_Y + 25, SX + 52, TB_Y + 41), radius=7, fill=(226, 232, 240))
    d.text((SX + 60, TB_Y + 12), temp_str, font=get_font(15, True), fill=(30, 41, 59))
    d.text((SX + 60, TB_Y + 34), wth_str, font=get_font(13), fill=(100, 116, 139))

    stx = SX + 195
    d.rectangle((stx, TB_Y + 17, stx + 13, TB_Y + 30), fill=(14, 165, 233))
    d.rectangle((stx + 15, TB_Y + 17, stx + 28, TB_Y + 30), fill=(56, 189, 248))
    d.rectangle((stx, TB_Y + 32, stx + 13, TB_Y + 45), fill=(2, 132, 199))
    d.rectangle((stx + 15, TB_Y + 32, stx + 28, TB_Y + 45), fill=(14, 165, 233))

    round_rect(d, (stx + 42, TB_Y + 14, stx + 190, TB_Y + 49), 17, fill=(255, 255, 255), outline=(214, 221, 232))
    d.ellipse((stx + 56, TB_Y + 24, stx + 69, TB_Y + 37), outline=(100, 116, 139), width=2)
    d.line((stx + 67, TB_Y + 35, stx + 73, TB_Y + 41), fill=(100, 116, 139), width=2)
    d.text((stx + 82, TB_Y + 22), "搜索", font=get_font(15), fill=(100, 116, 139))

    ax0 = stx + 215
    for idx, aid in enumerate(app_list):
        ax = ax0 + idx * 62
        if aid == active_app:
            round_rect(d, (ax - 7, TB_Y + 8, ax + 43, TB_Y + 57), 8, fill=(224, 231, 242))
            d.rounded_rectangle((ax + 9, TB_Y + 52, ax + 27, TB_Y + 56), radius=2, fill=(77, 107, 254))
        if aid == "ai":
            img.paste(assets.whale[34], (ax + 1, TB_Y + 15), assets.whale[34])
        elif aid == "wechat":
            img.paste(assets.wechat_tb, (ax + 1, TB_Y + 15), assets.wechat_tb)
        elif aid in ("police", "12345"):
            img.paste(assets.police_tb, (ax + 1, TB_Y + 15), assets.police_tb)
        else:
            img.paste(assets.gps_tb, (ax + 1, TB_Y + 15), assets.gps_tb)

    d.text((SX + SW - 216, TB_Y + 22), "拼", font=get_font(16, True), fill=(38, 48, 66))
    img.paste(assets.wifi, (SX + SW - 184, TB_Y + 23), assets.wifi)
    img.paste(assets.speaker, (SX + SW - 152, TB_Y + 23), assets.speaker)
    d.text((SX + SW - 108, TB_Y + 11), clock_str, font=get_font(17, True), fill=(15, 23, 42))
    d.text((SX + SW - 120, TB_Y + 35), "2026/12/06", font=get_font(14), fill=(71, 85, 105))


def draw_v24_wechat_contacts(img, d, cx0, y, con_w, active_name, dad_prev, dad_time, prop_prev, prop_time, prop_unread, assets):
    contacts = [
        ("老爸", dad_prev, dad_time, active_name == "老爸", assets.avs["dad"], False, False),
        ("研发项目三组", "明早 10 点过方案", "昨天", False, assets.avs["grp_rd"], False, True),
        ("物业-滨江社区", prop_prev, prop_time, active_name == "物业-滨江社区", assets.avs["grp_prop"], prop_unread, False),
        ("房东李姐", "本月水电单发你了", "昨天", False, assets.avs["laozhang"], False, False),
        ("快递驿站通知", "您有 1 件包裹待取", "昨天", False, assets.parcel, False, False),
        ("文件传输助手", "[文件] 年终总结.docx", "12-03", False, assets.file_helper, False, False),
        ("大学宿舍 402", "[图片] 周末聚餐吗", "12-02", False, assets.avs["grp_dorm"], False, True),
        ("订阅号消息", "江城气象：明日阵风…", "昨天", False, assets.subscriptions, True, True),
    ]
    for idx, (nm, prev, tm, act, av_im, unread, muted) in enumerate(contacts):
        ry = y + 67 + idx * 78
        d.rectangle((cx0, ry, cx0 + con_w, ry + 77), fill=(206, 205, 203) if act else (235, 234, 232))
        img.paste(av_im, (cx0 + 11, ry + 16), av_im)
        if unread and not act:
            d.ellipse((cx0 + 49, ry + 11, cx0 + 59, ry + 21), fill=(250, 81, 81))
        d.text((cx0 + 64, ry + 16), nm, font=get_font(16, act), fill=(25, 25, 25))
        d.text((cx0 + con_w - 46, ry + 18), tm, font=get_font(12), fill=(150, 150, 150))
        d.text((cx0 + 64, ry + 42), prev[:12], font=get_font(13), fill=(120, 120, 120))
        if muted:
            mx, my_b = cx0 + con_w - 22, ry + 46
            d.arc((mx, my_b, mx + 10, my_b + 10), start=180, end=360, fill=(165, 165, 165), width=1)
            d.line((mx - 1, my_b + 10, mx + 11, my_b + 10), fill=(165, 165, 165), width=1)
            d.line((mx, my_b, mx + 10, my_b + 11), fill=(165, 165, 165), width=1)


def eval_move_click_hold(t, moves, clicks, start_pos=(880, 140)):
    cx, cy = start_pos
    for t0, t1, x0, y0, x1, y1 in moves:
        if t < t0:
            break
        elif t <= t1:
            u = smoothstep((t - t0) / max(1e-6, t1 - t0))
            cx = int(x0 + (x1 - x0) * u)
            cy = int(y0 + (y1 - y0) * u)
            break
        else:
            cx, cy = x1, y1
    click_prog = None
    for ct in clicks:
        if ct <= t <= ct + 0.30:
            click_prog = (t - ct) / 0.30
            break
    return cx, cy, click_prog


def draw_cursor_and_ripple(d, cx, cy, click_prog=None):
    if click_prog is not None and 0.0 <= click_prog <= 1.0:
        rr = int(8 + 26 * click_prog)
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(59, 130, 246), width=2)
    pts = [
        (cx, cy), (cx, cy + 28), (cx + 7, cy + 22),
        (cx + 13, cy + 33), (cx + 18, cy + 30), (cx + 12, cy + 20),
        (cx + 21, cy + 20)
    ]
    d.polygon([(px + 2, py + 2) for px, py in pts], fill=(20, 30, 48))
    d.polygon(pts, fill=(255, 255, 255), outline=(15, 23, 42))


def eval_camera(t, keyframes):
    for i in range(len(keyframes) - 1):
        t0, z0, x0, y0 = keyframes[i]
        t1, z1, x1, y1 = keyframes[i + 1]
        if t0 <= t <= t1:
            u = smoothstep((t - t0) / max(1e-6, t1 - t0))
            return z0 + (z1 - z0) * u, x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
    return 1.0, 540, 960


def apply_virtual_camera(frame_bgr, zoom, fx, fy):
    if zoom <= 1.002:
        return frame_bgr
    cw = W / zoom
    ch = H / zoom
    x0 = clamp(fx - cw / 2.0, 0.0, W - cw)
    y0 = clamp(fy - ch / 2.0, 0.0, H - ch)
    crop = frame_bgr[int(y0):int(y0 + ch), int(x0):int(x0 + cw)]
    return cv2.resize(crop, (W, H), interpolation=cv2.INTER_LINEAR)


def draw_phone_lockscreen(t, time_str, notifs, buzz_times):
    frame = Image.new("RGB", (W, H), (8, 12, 22))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for yy in range(H):
        r = int(12 + 24 * (1.0 - yy / H))
        g = int(18 + 32 * (1.0 - yy / H))
        b = int(34 + 44 * (1.0 - yy / H))
        d.line((0, yy, W, yy), fill=(r, g, b, 255))

    dx = 0
    for bt in buzz_times:
        if bt <= t <= bt + 0.42:
            dx = int(7 * math.sin(t * 98.0))
            break

    d.rounded_rectangle((W // 2 - 11 + dx, 188, W // 2 + 11 + dx, 206), radius=4, fill=(226, 232, 240, 210))
    d.arc((W // 2 - 8 + dx, 174, W // 2 + 8 + dx, 194), start=180, end=360, fill=(226, 232, 240, 210), width=3)
    dt_str = "12月6日 星期日"
    f_dt = get_font(30)
    d.text(((W - d.textlength(dt_str, font=f_dt)) / 2 + dx, 240), dt_str, font=f_dt, fill=(226, 232, 240, 230))
    f_tm = get_font(148, True)
    d.text(((W - d.textlength(time_str, font=f_tm)) / 2 + dx, 285), time_str, font=f_tm, fill=(255, 255, 255, 248))

    ny = 560
    for appear_t, app_title, body_txt in notifs:
        if t >= appear_t:
            round_rect(d, (SX + 28 + dx, ny, SX + SW - 28 + dx, ny + 148), 28, fill=(30, 41, 59, 228), outline=(71, 85, 105, 160), width=2)
            round_rect(d, (SX + 54 + dx, ny + 32, SX + 114 + dx, ny + 92), 14, fill=(7, 193, 96, 255))
            d.ellipse((SX + 65 + dx, ny + 44, SX + 90 + dx, ny + 66), fill=(255, 255, 255, 255))
            d.ellipse((SX + 80 + dx, ny + 56, SX + 102 + dx, ny + 76), fill=(230, 249, 238, 255))
            d.text((SX + 136 + dx, ny + 28), app_title, font=get_font(24, True), fill=(255, 255, 255, 255))
            d.text((SX + SW - 120 + dx, ny + 30), "现在", font=get_font(20), fill=(148, 163, 184, 220))
            d.text((SX + 136 + dx, ny + 72), body_txt, font=get_font(26), fill=(226, 232, 240, 240))
            ny += 172

    out = Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")
    return cv2.cvtColor(np.array(out), cv2.COLOR_RGB2BGR)


def add_v24_audio_polish(in_wav, out_wav, silence_s0, silence_s1, click_times=(), buzz_times=(), tame_highs_ranges=()):
    """Apply V2.4 audio upgrades: 1.5s series intro chime, mouse clicks, phone haptic buzz, and optional shrill-high taming."""
    with wave.open(in_wav, "rb") as wf:
        sr = wf.getframerate()
        n = wf.getnframes()
        raw = np.frombuffer(wf.readframes(n), dtype=np.int16).astype(np.float64) / 32768.0
        buf = raw.reshape(-1, 2).T.copy()

    rng = np.random.default_rng(20361209)

    def _band(x, lo=None, hi=None, order=3):
        if lo and hi: sos = butter(order, [lo, hi], btype="band", fs=sr, output="sos")
        elif lo: sos = butter(order, lo, btype="high", fs=sr, output="sos")
        else: sos = butter(order, hi, btype="low", fs=sr, output="sos")
        return sosfilt(sos, x)

    def _add(t_s, sig, gain=1.0):
        i0 = int(round(t_s * sr))
        m = min(len(sig), buf.shape[1] - i0)
        if m > 0 and i0 >= 0:
            buf[0, i0:i0 + m] += sig[:m] * gain
            buf[1, i0:i0 + m] += sig[:m] * gain

    # Optional gentle low-pass on old harsh-string climax segments (Ep 2 & Ep 3) without touching voice segments!
    for r0, r1 in tame_highs_ranges:
        a, b = int(r0 * sr), min(buf.shape[1], int(r1 * sr))
        if b > a:
            buf[0, a:b] = _band(buf[0, a:b], hi=1600, order=2)
            buf[1, a:b] = _band(buf[1, a:b], hi=1600, order=2)

    # 1. Series signature 1.5s warm intro chime @ 0.05s
    ti = np.arange(int(sr * 1.8)) / sr
    env = (1 - np.exp(-ti * 45.0)) * np.exp(-ti * 1.8)
    chime = (0.42 * np.sin(2 * np.pi * 293.66 * ti) + 0.30 * np.sin(2 * np.pi * 349.23 * ti) + 0.20 * np.sin(2 * np.pi * 440.00 * ti)) * env
    sub = np.sin(2 * np.pi * 73.42 * ti) * np.exp(-ti * 3.5) * (1 - np.exp(-ti * 90.0)) * 0.32
    _add(0.05, _band(chime, 160, 2000, order=2) * 0.36 + sub, gain=0.85)

    # 2. Mouse clicks
    for ct in click_times:
        tc = np.arange(int(sr * 0.025)) / sr
        hi = _band(rng.standard_normal(len(tc)), 1800, 4000, order=2) * np.exp(-tc * 260.0)
        lo = np.sin(2 * np.pi * 380.0 * tc) * np.exp(-tc * 220.0) * 0.35
        _add(ct, (hi + lo) * 0.36, gain=0.95)

    # 3. Phone haptic buzz
    for bt in buzz_times:
        tb = np.arange(int(sr * 0.65)) / sr
        b1 = ((tb >= 0.00) & (tb < 0.16)).astype(np.float64)
        b2 = ((tb >= 0.26) & (tb < 0.44)).astype(np.float64)
        buzz = (0.65 * np.sin(2 * np.pi * 162.0 * tb) + 0.30 * np.sin(2 * np.pi * 324.0 * tb)) * (b1 + b2)
        _add(bt, _band(buzz, 90, 600, order=2) * 0.30, gain=1.0)

    # 4. Preserve exact 0.700s absolute 0.000000 silence blackout
    s0, s1 = int(round(silence_s0 * sr)), int(round(silence_s1 * sr))
    buf = np.tanh(buf * 1.01) * 0.94
    buf[:, s0:s1] = 0.0

    pcm16 = (np.clip(buf.T, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())
    pk = float(np.max(np.abs(buf[:, s0:s1])))
    print(f"  V2.4 Audio polished -> {out_wav} (Silence Peak={pk:.6f})")


def draw_ai_audio_attachment(d, tx, cy, tw, filename, dur_str, playing, play_prog, transcript, wrap_cjk_fn):
    """Authentic desktop AI uploaded audio-file attachment player (.m4a) + clean native transcript (zero WeChat voice bar!)."""
    card_w = min(tw - 10, 560)
    # Top audio player card (height 78)
    round_rect(d, (tx, cy, tx + card_w, cy + 78), 12, fill=(248, 250, 252), outline=(203, 213, 225), width=1)
    # Play/Pause circle button on left
    bx, by = tx + 34, cy + 39
    d.ellipse((bx - 20, by - 20, bx + 20, by + 20), fill=(37, 99, 235) if playing else (71, 85, 105))
    if playing:
        d.rectangle((bx - 6, by - 8, bx - 2, by + 8), fill=(255, 255, 255))
        d.rectangle((bx + 2, by - 8, bx + 6, by + 8), fill=(255, 255, 255))
    else:
        d.polygon([(bx - 5, by - 8), (bx - 5, by + 8), (bx + 8, by)], fill=(255, 255, 255))

    # Filename + badge
    d.text((tx + 68, cy + 14), filename, font=get_font(16, True), fill=(15, 23, 42))
    d.text((tx + card_w - 78, cy + 15), dur_str, font=get_font(15, True), fill=(37, 99, 235) if playing else (100, 116, 139))

    # Scrubber progress bar
    bar_x0, bar_x1, bar_y = tx + 68, tx + card_w - 22, cy + 50
    d.rounded_rectangle((bar_x0, bar_y, bar_x1, bar_y + 6), radius=3, fill=(226, 232, 240))
    fill_w = int((bar_x1 - bar_x0) * clamp(play_prog, 0.0, 1.0))
    if fill_w > 4:
        d.rounded_rectangle((bar_x0, bar_y, bar_x0 + fill_w, bar_y + 6), radius=3, fill=(59, 130, 246))
        d.ellipse((bar_x0 + fill_w - 6, bar_y - 3, bar_x0 + fill_w + 6, bar_y + 9), fill=(37, 99, 235))

    cy += 88
    if transcript:
        f_tr = get_font(19)
        lines = wrap_cjk_fn(d, transcript, card_w - 36, f_tr)
        lh = (f_tr.getbbox("测试Ag")[3] - f_tr.getbbox("测试Ag")[1]) + 10
        th = 34 + len(lines) * lh + 14
        round_rect(d, (tx, cy, tx + card_w, cy + th), 10, fill=(255, 255, 255), outline=(226, 232, 240), width=1)
        d.text((tx + 18, cy + 10), "音频语音识别（自动转写）", font=get_font(13, True), fill=(148, 163, 184))
        ty = cy + 34
        for ln in lines:
            d.text((tx + 18, ty), ln, font=f_tr, fill=(30, 41, 59))
            ty += lh
        cy += th + 12
    return cy
