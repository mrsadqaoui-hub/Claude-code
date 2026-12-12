"""Videos 2-5 of Series 1. Usage: python3 videos.py <2|3|4|5> <out.mp4>"""
import math, sys
from engine import *

# ======================= VIDEO 2: What $5 a day turns into =======================
def v2_hook(img, d, t):
    s = back(prog(t, 0.2, 0.8)); cx, cy = W / 2, 1050
    if s > 0:  # coffee cup
        d.rounded_rectangle([cx - 140 * s, cy - 180 * s, cx + 140 * s, cy + 180 * s], int(40 * s), fill=WHITE)
        d.rectangle([cx - 140 * s, cy - 60 * s, cx + 140 * s, cy + 60 * s], fill=CORAL)
        d.arc([cx + 100 * s, cy - 90 * s, cx + 230 * s, cy + 60 * s], 270, 90, fill=WHITE, width=int(28 * s) + 1)
        d.rounded_rectangle([cx - 160 * s, cy - 220 * s, cx + 160 * s, cy - 170 * s], int(20 * s), fill=(110, 70, 50))
        text_c(d, cy - 40 * s, "$5", font("Black", 90 * s), WHITE)
        for k in range(3):  # steam
            yy = cy - 260 * s - (t * 60 + k * 40) % 120
            d.arc([cx - 60 + k * 50, yy, cx - 20 + k * 50, yy + 60], 90, 270, fill=SOFT, width=6)
    title_block(d, t, 0.6, ["This $5 habit", "could be worth"], 280, 100)
    pop_text(d, t, 1.4, 520, "$80,000.", 150, GOLD, "Black")
    # coins burst out of the cup
    p = prog(t, 2.6, 4.5)
    for k in range(14):
        if p <= 0: break
        a = k / 14 * 2 * math.pi; r = ease(p) * (260 + (k % 3) * 60)
        coin(d, cx + math.cos(a) * r, cy + math.sin(a) * r * 0.8, 30)
    pop_text(d, t, 3.5, 1560, "Here's the math nobody shows you.", 54, SOFT, "SemiBold")

def v2_math(img, d, t):
    pop_text(d, t, 0.1, 300, "Small doesn't stay small", 72, WHITE)
    rows = [("$5", "a day"), ("$150", "a month"), ("$1,825", "a year")]
    for i, (a, b) in enumerate(rows):
        st = 0.7 + i * 1.3; p = ease(prog(t, st, st + 0.5))
        if p <= 0: continue
        y = 600 + i * 300 + (1 - p) * 40
        d.rounded_rectangle([140, y, 940, y + 220], 40, fill=mix(BG2, [TEAL, CORAL, GOLD][i], p * 0.9))
        f = font("Black", 110); w = d.textlength(a, font=f)
        d.text((200, y + 45), a, font=f, fill=mix(BG2, NAVY, p))
        d.text((220 + w + 30, y + 80), b, font=font("Bold", 64), fill=mix(BG2, NAVY, p))
        if i < 2 and t > st + 0.8:
            d.polygon([(W / 2 - 30, y + 235), (W / 2 + 30, y + 235), (W / 2, y + 275)], fill=SOFT)
    pop_text(d, t, 4.6, 1560, "Now let's invest it instead.", 60, GOLD, "Bold")

def v2_growth(img, d, t):
    pop_text(d, t, 0.1, 230, "Invested at 7% a year*", 76, WHITE)
    data = [(10, 18250, 26300), (20, 36500, 79200), (30, 54750, 185000)]
    base, maxv, scale_h = 1450, 185000, 900
    for i, (yrs, put, tot) in enumerate(data):
        st = 0.8 + i * 2.4; p = ease(prog(t, st, st + 1.6))
        if p <= 0: continue
        x0 = 150 + i * 280; bw = 220
        tot_now = put + (tot - put) * p
        h_put = put / maxv * scale_h; h_tot = tot_now / maxv * scale_h
        d.rounded_rectangle([x0, base - h_tot, x0 + bw, base], 20, fill=GOLD)
        d.rectangle([x0, base - h_put, x0 + bw, base], fill=TEAL)
        txt = money(tot_now); f = font("Black", 62); w = d.textlength(txt, font=f)
        d.text((x0 + (bw - w) / 2, base - h_tot - 90), txt, font=f, fill=WHITE)
        lab = f"{yrs} years"; f2 = font("Bold", 46); w2 = d.textlength(lab, font=f2)
        d.text((x0 + (bw - w2) / 2, base + 25), lab, font=f2, fill=SOFT)
    a = ease(prog(t, 1.0, 1.5))
    if a > 0:
        d.rectangle([180, 1580, 220, 1620], fill=mix(BG2, TEAL, a)); d.text((240, 1575), "You put in", font=font("Bold", 44), fill=mix(BG2, WHITE, a))
        d.rectangle([600, 1580, 640, 1620], fill=mix(BG2, GOLD, a)); d.text((660, 1575), "Growth", font=font("Bold", 44), fill=mix(BG2, WHITE, a))
    pop_text(d, t, 8.6, 1700, "By year 30, growth does most of the work.", 46, GOLD, "SemiBold")
    a2 = ease(prog(t, 1.0, 1.6))
    text_c(d, 1840, "*Historical average. Not guaranteed. Some years go down.", font("Medium", 30), SOFT, a2)

def v2_time(img, d, t):
    title_block(d, t, 0.1, ["The secret ingredient", "isn't money."], 330, 84)
    clock(d, W / 2, 1000, 230 * back(prog(t, 1.2, 1.8)), t * 3, GOLD)
    pop_text(d, t, 2.2, 1330, "It's TIME.", 150, GOLD, "Black")
    pop_text(d, t, 3.5, 1580, "Best time to start: years ago.", 54, SOFT, "SemiBold")
    pop_text(d, t, 4.3, 1660, "Second best: today.", 64, WHITE, "Bold")

def v2_end(img, d, t):
    title_block(d, t, 0.1, ["Your move:"], 330, 90, color=GOLD)
    title_block(d, t, 0.6, ["Pick one expense", "you don't care about.", "Automate it into", "savings every month."], 520, 76, gap=26)
    person(d, W / 2, 1600, 0.9 * back(prog(t, 1.8, 2.4)))
    follow_card(d, t, 3.0, 1680)

V2 = [(5.5, v2_hook), (6.5, v2_math), (11.0, v2_growth), (6.0, v2_time), (6.0, v2_end)]

# ======================= VIDEO 3: What decides your pay =======================
def v3_hook(img, d, t):
    title_block(d, t, 0.1, ["Why does one person", "earn 10× more?"], 300, 86, hl=GOLD)
    for i, (x, tag, col) in enumerate([(320, "$20/hr", SOFT), (760, "$200/hr", GOLD)]):
        s = back(prog(t, 0.8 + i * 0.5, 1.4 + i * 0.5))
        person(d, x, 1350, s)
        if s > 0:
            f = font("Black", 64 * s); w = d.textlength(tag, font=f)
            d.rounded_rectangle([x - w / 2 - 30, 1420, x + w / 2 + 30, 1520], 30, fill=col)
            d.text((x - w / 2, 1432), tag, font=f, fill=NAVY)
    pop_text(d, t, 2.6, 1640, "It's not luck. It's 3 factors.", 62, WHITE, "Bold")

def factor(n, color, title, sub, draw_icon):
    def fn(img, d, t):
        badge(d, W / 2, 260, n, back(prog(t, 0, 0.5)), color)
        title_block(d, t, 0.3, title, 400, 90)
        draw_icon(d, t)
        for i, ln in enumerate(sub):
            pop_text(d, t, 2.2 + i * 0.5, 1520 + i * 80, ln, 52, SOFT if i < len(sub) - 1 else color, "SemiBold")
    return fn

def gauge(d, cx, cy, R, val, col):
    d.arc([cx - R, cy - R, cx + R, cy + R], 180, 360, fill=(40, 60, 100), width=50)
    d.arc([cx - R, cy - R, cx + R, cy + R], 180, 180 + 180 * val, fill=col, width=50)
    a = math.pi + math.pi * val
    d.line([cx, cy, cx + math.cos(a) * R * 0.8, cy + math.sin(a) * R * 0.8], fill=WHITE, width=14)
    d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=WHITE)

def icon_need(d, t):
    gauge(d, W / 2, 1250, 300, ease(prog(t, 0.8, 2.2)) * 0.92, TEAL)
    pop_text(d, t, 1.0, 1290, "NEED", 60, TEAL, "Black")

def icon_skill(d, t):
    p = ease(prog(t, 0.8, 2.4)); n = int(lerp(15, 3, p))
    for k in range(15):
        row, col = divmod(k, 5)
        x = 230 + col * 155; y = 1300 + row * 0
        if k < n: person(d, x, 860 + row * 230 + 230, 0.45, col=SOFT if k else GOLD)

def icon_rare(d, t):
    p = ease(prog(t, 0.8, 2.2))
    # two puzzle pieces sliding into one
    for i, (col, lab) in enumerate([(TEAL, "Skill A"), (CORAL, "Skill B")]):
        x = lerp(200 if i == 0 else 600, 300 if i == 0 else 540, p); y = 900
        d.rounded_rectangle([x, y, x + 240, y + 300], 30, fill=col)
        f = font("Bold", 48); w = d.textlength(lab, font=f)
        d.text((x + (240 - w) / 2, y + 120), lab, font=f, fill=NAVY)
    if p > 0.95:
        a = ease(prog(t, 2.2, 2.7))
        text_c(d, 1260, "= RARE", font("Black", 100), GOLD, a)

def v3_formula(img, d, t):
    pop_text(d, t, 0.1, 330, "The formula", 90, WHITE)
    items = [("High need", TEAL), ("+ High skill", CORAL), ("+ Hard to replace", GOLD)]
    for i, (s, c) in enumerate(items):
        pop_text(d, t, 0.7 + i * 0.6, 650 + i * 170, s, 92, c, "Black")
    pop_text(d, t, 2.8, 1180, "= where the money is", 76, WHITE, "ExtraBold")
    for k in range(8):
        p = prog(t, 3.0 + k * 0.1, 4.0 + k * 0.1)
        if p > 0: coin(d, 160 + k * 110, lerp(1280, 1420, ease(p)), 40)
    pop_text(d, t, 3.8, 1560, "Chase the skill. The money follows.", 56, SOFT, "SemiBold")

def v3_end(img, d, t):
    title_block(d, t, 0.1, ["Your move:"], 330, 90, color=GOLD)
    title_block(d, t, 0.6, ["Rate yourself 1–10", "on all three.", "Your lowest score", "is your next move."], 520, 80, gap=26)
    person(d, W / 2, 1600, 0.9 * back(prog(t, 1.8, 2.4)))
    follow_card(d, t, 3.0, 1680)

V3 = [(5.0, v3_hook),
      (5.5, factor(1, TEAL, ["How much people", "NEED it"], ["Bigger problem solved", "= bigger paycheck."], icon_need)),
      (5.5, factor(2, CORAL, ["How GOOD", "you are"], ["Average puts you in a crowd.", "Excellent puts you in a short line."], icon_skill)),
      (5.5, factor(3, GOLD, ["How hard you are", "to REPLACE"], ["Combine skills to", "become rare."], icon_rare)),
      (6.0, v3_formula), (6.0, v3_end)]

# ======================= VIDEO 4: On track for your age =======================
def v4_hook(img, d, t):
    title_block(d, t, 0.1, ["How much should", "you have saved by"], 320, 90)
    for i, age in enumerate(["30?", "40?", "50?"]):
        s = back(prog(t, 1.0 + i * 0.5, 1.5 + i * 0.5))
        badge(d, 250 + i * 290, 900, age, s, [TEAL, CORAL, GOLD][i], 120)
    pop_text(d, t, 3.0, 1250, "Don't panic.", 90, WHITE, "Black")
    pop_text(d, t, 3.6, 1380, "Watch till the end.", 64, SOFT, "SemiBold")

def v4_stairs(img, d, t):
    pop_text(d, t, 0.1, 240, "Savings goal by age", 80, WHITE)
    pop_text(d, t, 0.4, 350, "(times your yearly salary)", 46, SOFT, "SemiBold")
    steps = [("30", "1×"), ("40", "3×"), ("50", "6×"), ("60", "8×"), ("67", "10×")]
    cols = [TEAL, CORAL, GOLD, GREEN, (180, 140, 255)]
    for i, (age, mult) in enumerate(steps):
        st = 0.8 + i * 0.8; p = ease(prog(t, st, st + 0.5))
        if p <= 0: continue
        x0 = 110 + i * 175; top = 1450 - (i + 1) * 150
        d.rounded_rectangle([x0, lerp(1450, top, p), x0 + 160, 1450], 18, fill=cols[i])
        f = font("Black", 60); w = d.textlength(mult, font=f)
        d.text((x0 + (160 - w) / 2, lerp(1450, top, p) + 20), mult, font=f, fill=NAVY)
        f2 = font("Bold", 50); w2 = d.textlength(age, font=f2)
        d.text((x0 + (160 - w2) / 2, 1475), age, font=f2, fill=WHITE)
    # character climbing
    k = clamp((t - 1.0) / 4.0) * 4.999; i = int(k)
    person(d, 110 + i * 175 + 80, 1450 - (i + 1) * 150, 0.38)
    pop_text(d, t, 5.0, 1600, "Earn $50K? Aim for $50K saved by 30,", 44, WHITE, "SemiBold")
    pop_text(d, t, 5.3, 1665, "$150K by 40.", 44, WHITE, "SemiBold")
    a = ease(prog(t, 0.8, 1.4))
    text_c(d, 1820, "Source: Fidelity savings guideline.", font("Medium", 32), SOFT, a)

def v4_ok(img, d, t):
    title_block(d, t, 0.1, ["Behind?", "Most people are."], 400, 110, hl=CORAL)
    pop_text(d, t, 1.4, 800, "These are goals,", 90, WHITE, "ExtraBold")
    pop_text(d, t, 1.8, 920, "not grades.", 90, GOLD, "Black")
    gauge(d, W / 2, 1450, 260, ease(prog(t, 2.4, 4.4)) * 0.85, GREEN)
    a = ease(prog(t, 2.4, 2.8))
    d.text((200, 1490), "behind", font=font("Bold", 44), fill=mix(BG2, CORAL, a))
    d.text((720, 1490), "on track", font=font("Bold", 44), fill=mix(BG2, GREEN, a))
    pop_text(d, t, 3.8, 1640, "Direction matters more than position.", 50, SOFT, "SemiBold")

def v4_plan(img, d, t):
    pop_text(d, t, 0.1, 260, "If you're behind:", 90, WHITE)
    items = [("Emergency fund", "3–6 months of expenses"), ("Take free money", "employer match, if offered"),
             ("Automate it", "save before you can spend"), ("Grow your income", "not just your savings")]
    for i, (a, b) in enumerate(items):
        st = 0.8 + i * 1.1; p = ease(prog(t, st, st + 0.5))
        if p <= 0: continue
        y = 520 + i * 290 + (1 - p) * 30
        d.rounded_rectangle([110, y, 970, y + 240], 36, fill=mix(BG2, (30, 52, 96), p))
        c = back(prog(t, st + 0.4, st + 0.8))
        if c > 0:
            d.ellipse([150, y + 70, 150 + 100 * c, y + 70 + 100 * c], fill=GREEN)
            if c > 0.8: d.line([(175, y + 122), (195, y + 145), (230, y + 100)], fill=NAVY, width=12)
        d.text((290, y + 50), a, font=font("ExtraBold", 66), fill=mix(BG2, WHITE, p))
        d.text((290, y + 140), b, font=font("SemiBold", 44), fill=mix(BG2, SOFT, p))

def v4_end(img, d, t):
    title_block(d, t, 0.1, ["Your move:"], 330, 90, color=GOLD)
    title_block(d, t, 0.6, ["Find your number.", "Then set up ONE", "automatic transfer", "this week."], 520, 80, gap=26)
    person(d, W / 2, 1600, 0.9 * back(prog(t, 1.8, 2.4)))
    follow_card(d, t, 3.0, 1680)

V4 = [(5.0, v4_hook), (8.0, v4_stairs), (6.0, v4_ok), (6.5, v4_plan), (6.0, v4_end)]

# ======================= VIDEO 5: Side hustle math =======================
def v5_hook(img, d, t):
    pop_text(d, t, 0.1, 300, "\"My side hustle makes", 76, WHITE)
    pop_text(d, t, 0.4, 400, "$1,000 a month!\"", 100, GOLD, "Black")
    person(d, W / 2, 1350, back(prog(t, 0.8, 1.4)))
    for k in range(6):
        p = prog(t, 1.2 + k * 0.15, 2.0 + k * 0.15)
        if p > 0: coin(d, 200 + k * 140, 700 + math.sin(t * 4 + k) * 20, 38)
    pop_text(d, t, 2.4, 1520, "Here's what it might", 70, WHITE, "ExtraBold")
    pop_text(d, t, 2.7, 1620, "REALLY pay you.", 80, CORAL, "Black")

def v5_cuts(img, d, t):
    pop_text(d, t, 0.1, 260, "Revenue isn't income.", 80, WHITE)
    v = 1000 - 300 * ease(prog(t, 1.6, 2.6)) - 200 * ease(prog(t, 3.6, 4.6))
    f = font("Black", 230); s = f"${v:,.0f}"; w = d.textlength(s, font=f)
    col = GOLD if v > 990 else (CORAL if v < 510 else WHITE)
    d.text(((W - w) / 2, 620), s, font=f, fill=col)
    for i, (lab, st) in enumerate([("− $300 costs (tools, ads, fees)", 1.4), ("− ~$200 taxes (varies by country)", 3.4)]):
        p = ease(prog(t, st, st + 0.5))
        if p <= 0: continue
        y = 1050 + i * 160
        d.rounded_rectangle([110, y, 970, y + 120], 30, fill=mix(BG2, CORAL, p * 0.85))
        text_c(d, y + 32, lab, font("Bold", 50), NAVY, p)
    pop_text(d, t, 5.0, 1500, "And we haven't counted", 60, SOFT, "SemiBold")
    pop_text(d, t, 5.3, 1590, "your TIME yet.", 76, GOLD, "Black")

def v5_time(img, d, t):
    pop_text(d, t, 0.1, 260, "Same $500. Different deal.", 70, WHITE)
    for i, (hrs, rate, col) in enumerate([("100 hours", "$5/hr", CORAL), ("20 hours", "$25/hr", GREEN)]):
        st = 0.8 + i * 1.4; s = back(prog(t, st, st + 0.6))
        x = 300 + i * 480
        clock(d, x, 800, 160 * s, t * (6 if i == 0 else 2), col)
        pop_text(d, t, st + 0.4, 1020, "", 10)
        if s > 0.3:
            f = font("Bold", 52); w = d.textlength(hrs, font=f); d.text((x - w / 2, 1010), hrs, font=f, fill=WHITE)
            f2 = font("Black", 110 * min(1, s)); w2 = d.textlength(rate, font=f2); d.text((x - w2 / 2, 1100), rate, font=f2, fill=col)
    pop_text(d, t, 3.6, 1450, "Always calculate your", 64, WHITE, "ExtraBold")
    pop_text(d, t, 3.9, 1550, "real hourly rate.", 76, GOLD, "Black")

def v5_questions(img, d, t):
    pop_text(d, t, 0.1, 260, "Ask 3 questions first:", 76, WHITE)
    qs = ["What's left after costs & taxes?", "How many hours does it take?", "Does it grow without my time?"]
    for i, q in enumerate(qs):
        st = 0.7 + i * 1.1
        badge(d, 180, 640 + i * 300, i + 1, back(prog(t, st, st + 0.5)), [TEAL, CORAL, GOLD][i], 60)
        p = ease(prog(t, st + 0.2, st + 0.7))
        words = q.split(" "); half = (len(words) + 1) // 2
        for j, ln in enumerate([" ".join(words[:half]), " ".join(words[half:])]):
            d.text((280, 580 + i * 300 + j * 70), ln, font=font("Bold" if i < 2 else "ExtraBold", 54), fill=mix(BG2, GOLD if i == 2 else WHITE, p))
    pop_text(d, t, 4.4, 1580, "#3 is the big one.", 70, GOLD, "Black")

def v5_paths(img, d, t):
    for i, (x, title, sub, col) in enumerate([(290, "Trading time", "stops when you stop", CORAL), (790, "Income stream", "grows without your time", GREEN)]):
        st = 0.3 + i * 1.2; s = back(prog(t, st, st + 0.6))
        if s <= 0: continue
        cy = 800
        if i == 0:  # hamster wheel
            R = 200 * s
            d.ellipse([x - R, cy - R, x + R, cy + R], outline=col, width=16)
            for k in range(8):
                a = k * math.pi / 4 + t * 4
                d.line([x, cy, x + math.cos(a) * R, cy + math.sin(a) * R], fill=col, width=6)
            person(d, x, cy + R * 0.95, 0.4 * s)
        else:  # coin tree
            d.rounded_rectangle([x - 18, cy - 40, x + 18, cy + 200], 10, fill=(150, 100, 60))
            for k, (dx, dy) in enumerate([(-110, -80), (110, -80), (0, -180), (-60, -10), (60, -10)]):
                lp = back(prog(t, st + 0.3 + k * 0.15, st + 0.7 + k * 0.15))
                if lp > 0:
                    d.ellipse([x + dx - 80 * lp, cy + dy - 70 * lp, x + dx + 80 * lp, cy + dy + 70 * lp], fill=TEAL); coin(d, x + dx, cy + dy, 30 * lp)
        f = font("ExtraBold", 54); w = d.textlength(title, font=f); d.text((x - w / 2, 1080), title, font=f, fill=col)
        f2 = font("SemiBold", 36); w2 = d.textlength(sub, font=f2); d.text((x - w2 / 2, 1160), sub, font=f2, fill=SOFT)
    pop_text(d, t, 3.0, 1400, "Smart move:", 70, WHITE, "ExtraBold")
    pop_text(d, t, 3.4, 1500, "use the first", 76, CORAL, "Black")
    pop_text(d, t, 3.7, 1600, "to fund the second.", 76, GREEN, "Black")

def v5_end(img, d, t):
    title_block(d, t, 0.1, ["Your move:"], 330, 90, color=GOLD)
    title_block(d, t, 0.6, ["Pick a side hustle.", "Do the real math", "BEFORE you start."], 520, 82, gap=26)
    person(d, W / 2, 1600, 0.9 * back(prog(t, 1.8, 2.4)))
    follow_card(d, t, 3.0, 1680)

V5 = [(5.0, v5_hook), (7.0, v5_cuts), (6.0, v5_time), (6.5, v5_questions), (6.0, v5_paths), (6.0, v5_end)]

if __name__ == "__main__":
    which = {"2": V2, "3": V3, "4": V4, "5": V5}[sys.argv[1]]
    print(render(which, sys.argv[2]))
