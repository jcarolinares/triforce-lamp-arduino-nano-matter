#!/usr/bin/env python3
"""Builds the booklet: one PDF to read and one to print on A4 (needs Google Chrome and qrencode)."""
import pathlib
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
import art
from art import FRAMES, GOLD, solid, tile

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "Triforce_Lamp_Instruction_Booklet.pdf"
OUT_A4 = HERE / "Triforce_Lamp_Booklet_A4_Print.pdf"
CODE = "34970112332"                      # manual pairing code printed by the lamp
QR = "MT:6FCJ142C00KA0648G00"             # same code, as a Matter QR code

CREDIT = "Julián Caro Linares, CC-BY-NC-SA 4.0"

CSS = """
@page { size: 380pt 290pt; margin: 0 }
* { box-sizing: border-box }
body { margin: 0; -webkit-print-color-adjust: exact; print-color-adjust: exact }
.page { position: relative; width: 380pt; height: 290pt; overflow: hidden; background: #fff; page-break-after: always;
        font: 7.5pt/10.8pt 'Noto Sans'; letter-spacing: .022em; color: #1E1611; text-wrap: pretty }
.page:last-child { page-break-after: auto }
.a { position: absolute }
.j { text-align: justify; hyphens: auto }
.band { left: 0; top: 0; width: 380pt; height: 68pt; background: #D9D9D6; border-bottom: 7.5pt solid #D7202B }
.band b { position: absolute; left: 21pt; bottom: 0; font: 26pt/26pt Impact; color: #D7202B; transform: scaleX(.8); transform-origin: 0 100%; white-space: nowrap; letter-spacing: -.01em }
.blue { font: italic bold 10.6pt/13pt 'Noto Sans'; color: #1F62AE; letter-spacing: -.015em; white-space: nowrap }
.lead { font-weight: bold; color: #234F86; font-size: 7.4pt; line-height: 10.6pt }
.pur { font: bold 15pt/17pt C059; color: #5B3A96; transform: scaleX(.86); transform-origin: 0 0; white-space: nowrap; letter-spacing: -.03em }
.red { font-weight: bold; color: #D8321F }
.it { font: 6.9pt/9.2pt 'Noto Sans'; letter-spacing: .02em }
.it .red { font-size: 7pt; display: block }
.cap { font: italic 8.6pt/11pt C059; letter-spacing: 0 }
.lab { font-weight: bold; font-size: 6.6pt; line-height: 8.6pt; letter-spacing: 0 }
.strip { height: 23pt; bottom: 0; background: #EA9F8B; font: 6.6pt/8.6pt 'Noto Sans'; letter-spacing: .03em; padding: 0 8pt 0 6pt; display: flex; align-items: center }
.num { font: 8.2pt/10pt 'Noto Sans'; letter-spacing: 0 }
.note { padding: 5pt 8pt; font-size: 6.8pt; line-height: 9pt }
.pink { background: #EBC0D6 } .rose { background: #E25C75; color: #fff; font-weight: bold } .yel { background: #FBE9AC }
.lil { background: #B9A6D9; border: 1.2pt solid #1E1611 } .org { background: #F0AB35; border: 1.4pt solid #1E1611; border-right-width: 2.6pt; border-bottom-width: 2.6pt; font-weight: bold }
.box { border: 1.3pt solid #1E1611; background: #fff }
"""

pages = []


def at(x, y, w, html, cls="", style=""):
    width = f"width:{w}pt;" if w else ""
    return f'<div class="a {cls}" style="left:{x}pt;top:{y}pt;{width}{style}">{html}</div>'


def page(n, body, hint=None, bg="#fff"):
    """n: printed page number. Odd pages are on the left, as in the original booklet."""
    out = [body]
    if n:
        left = n % 2 == 1
        if hint:
            pos = "left:21pt;right:0" if left else "left:0;right:27pt"
            pad = "" if left else ";padding-left:21pt"
            out.append(f'<div class="a strip" style="{pos}{pad}">{hint}</div>')
        out.append(f'<div class="a num" style="{"color:#FFF1BF;" if n in (3, 4) else ""}bottom:{4 if n in (3, 4) else 7}pt;{"left:8pt" if left else "right:9pt"}">{n}</div>')
    pages.append(f'<div class="page" style="background:{bg}">{"".join(out)}</div>')


def band(title):
    return f'<div class="a band"><b>{title}</b></div>'


def items(x, y, names, texts, step):
    """The original's three columns: drawings, black tiles in a frame, and red-titled text."""
    h = step * len(names) + 4
    out = [at(x + 58, y, 74, "", "box", f"height:{h}pt")]
    for k, name in enumerate(names):
        yy = y + k * step + 3
        out.append(at(x, yy + (step - 45) / 2, 46, art.doodle(name, 46)))
        for i in (0, 1):
            out.append(at(x + 64 + i * 32.5, yy + (step - 30) / 2, 30, tile(FRAMES[name][i], 30)))
        out.append(at(x + 142, yy + 1, 193, f'<span class="red">{name}</span>{texts[k]}', "it j"))
    return "".join(out)


# ---- Cover ----------------------------------------------------------------
page(0, at(0, 20, 356, "ARDUINO-NANO-MATTER-1 ★", "", "text-align:right;font:6.6pt 'Nimbus Sans'")
     + at(0, 74, 380, "The Magical Lamp of", "", "text-align:center;font:33pt/40pt Z003;letter-spacing:0;transform:rotate(-2deg)")
     + at(52, 122, 276, "", "", "border-top:1.2pt solid #1E1611")
     + at(0, 122, 380, '<span style="display:inline-block;transform:scale(1.06,1.22)">TRIFORCE</span>', "",
          "text-align:center;font:bold 50pt/68pt Caladea;color:#EA2430;letter-spacing:-.035em")
     + at(52, 194, 276, "", "", "border-top:1.2pt solid #1E1611")
     + at(0, 198, 380, "INSTRUCTION BOOKLET", "", "text-align:center;font:italic bold 12.5pt/18pt 'Nimbus Sans';letter-spacing:0"),
     bg="#B99B75")

# ---- 1: seal page ---------------------------------------------------------
page(1, at(26, 20, 330, "", "box", "height:222pt;border-width:.8pt")
     + at(31, 25, 320, "", "box", "height:212pt;border-width:1.8pt")
     + at(37, 31, 308, "", "box", "height:200pt;border-width:.8pt")
     + at(47, 41, 288, "This seal is your assurance that the Triforce Lamp was made by hand, wired by hand and "
          "tested until every light glowed just right. Keep this booklet close when the night "
          "is dark, and you will always know", "", "font:italic 14.2pt/19.4pt C059;letter-spacing:0")
     + at(47, 138, 160, "which button to press. (There is only one, so it is hard to get wrong.)", "", "font:italic 14.2pt/19.4pt C059;letter-spacing:0")
     + at(47, 206, 176, f"Created by {CREDIT}".replace(", ", "<br>"), "", "font:bold 8.6pt/11pt 'Nimbus Sans';letter-spacing:.01em")
     + at(229, 131, 0, art.seal(106))
     + at(26, 248, 330, "This is an unofficial, fan-made project inspired by The Legend of Zelda. It is not made, sponsored "
          "or approved by Nintendo.", "box", "border-width:.8pt;padding:3pt 7pt;font:bold 6.2pt/8pt 'Nimbus Sans';letter-spacing:.02em"))

# ---- 2: contents ----------------------------------------------------------
toc = [("Meet the Lamp", 5), ("Basic Wisdom", 7), ("The Magic", 11), ("The Smart Home", 15), ("The Lamp ABCs", 19), ("Map of the Eleven Lights", 21)]
rows = "".join(f'<div style="display:flex;font-weight:bold;font-size:7.6pt;line-height:13.6pt"><span>{t}</span>'
               f'<span style="flex:1;overflow:hidden;white-space:nowrap;letter-spacing:.16em;padding:0 4pt;direction:rtl">{"." * 90}</span><span style="width:14pt;text-align:right">{n}</span></div>' for t, n in toc)
page(2, at(24, 24, 330, "<b>Thank you for choosing the Triforce Lamp, Arduino Nano Matter edition.</b>", "", "font-size:8.2pt")
     + at(24, 42, 330, "Please read this booklet before you light the lamp for the first time, and then keep it for future reference.",
          "box", "padding:4pt 7pt;font-weight:bold;font-size:6.9pt;line-height:9.4pt;border-right-width:2.6pt;border-bottom-width:2.6pt")
     + at(24, 80, 200, "CONTENTS", "", "font:15pt/18pt 'Nimbus Sans';color:#1F62AE;letter-spacing:-.03em")
     + at(40, 100, 314, rows)
     + at(40, 193, 314, "<b>PRECAUTIONS</b><br>1) Keep the lamp dry. Do not immerse it in water.<br>2) Do not stare into the lights from close up at full brightness."
          "<br>3) Unplug the lamp before you open it.<br>4) Some animations flash. If flashing lights affect you, do not use Lightning.",
          "", "font-size:6.9pt;line-height:9.8pt"))

# ---- 3-4: the story -------------------------------------------------------
story = "font:italic bold 7.7pt/10.9pt 'Liberation Serif';letter-spacing:.012em;text-align:justify;color:#17120F"
veil = "background:rgba(255,255,255,.42);padding:5pt 8pt;border-radius:3pt;"
big = "font:22pt/25pt 'Liberation Serif';letter-spacing:-.05em;white-space:nowrap;color:#FFF1BF"
page(3, at(0, 0, 380, art.landscape_page(False))
     + at(22, 9, 0, "A long, dark night ago", "", big) + at(212, 34, 0, "the Room was in", "", big)
     + at(24, 64, 332, '<span style="float:left;font:italic bold 34pt/27pt \'Liberation Serif\';padding-right:4pt">I</span>n the midst of this '
          "gloom, in a quiet corner of the house, a legend was handed down from Maker to Maker: the legend of the Triforce "
          "Lamp, three golden triangles possessing mystical light.<br>"
          "&emsp;The first triangle held Power. The second held Wisdom. The third held Courage. Apart, each one was only a small "
          "glow in the dark. But a brave Maker joined them with a single thread, gave them one tiny brain and "
          "one button, and whispered the old words: <i>“It is dangerous to be in the dark, please take this.”</i>", "", story + ";" + veil), bg="#27433A")
page(4, at(0, 0, 380, art.landscape_page(True))
     + at(12, 34, 0, "an age of Gloom.", "", big)
     + at(24, 142, 332, "The triangles woke. Gold light poured over the shelves and the shadows fled under the sofa. "
          "Inside the lamp lived a little light named Glim, who knew eleven kinds of magic: fire and lightning, "
          "sparkles and sunrise, and the green glow of a forest where everyone gets lost.<br>"
          "&emsp;Now the lamp is yours. Can you master its single button? Can you find all eleven lights, "
          "and link the lamp to the kingdom of your Smart Home?<br>&emsp;Only your thumb can answer that question. "
          "Good luck. Use the Triforce wisely.", "", story + ";" + veil), bg="#27433A")

# ---- 5-6: meet the lamp ---------------------------------------------------
page(5, band("Meet the Lamp")
     + at(21, 82, 338, "Three triangles, one lamp. Each triangle has a name of its own, and you will see these names again in your smart-home app.", "lead j")
     + at(112, 104, 0, art.lamp(158, ("#FFC52E", "#FFC52E", "#FFC52E")))
     + at(254, 124, 110, '<span class="red">Triforce of Power</span><br>The top triangle.', "lab")
     + at(21, 186, 100, '<span class="red">Triforce of Wisdom</span><br>The bottom-left triangle.', "lab")
     + at(273, 186, 100, '<span class="red">Triforce of Courage</span><br>The bottom-right triangle.', "lab")
     + at(0, 0, 380, art.svg(380, 290, '<g fill="none" stroke="#1E1611" stroke-width=".9"><path d="M200 137 H251"/><path d="M104 196 H146"/><path d="M238 196 H270"/></g>'))
     + at(21, 247, 338, "", "")
     , "Eight lights hide inside every triangle. That makes twenty-four in all. Go on, count them!")
page(6, at(21, 20, 0, "What is hiding inside?", "blue")
     + at(21, 36, 332, "Open the yellow 3D-printed shell and you will find one small board and three light bars, joined in a chain. You never need to touch them to use the lamp.", "lead j")
     + at(24, 66, 0, art.svg(332, 78,
          '<g fill="#fff" stroke="#1E1611" stroke-width="1.6"><rect x="1" y="22" width="78" height="34" rx="3"/>'
          + "".join(f'<rect x="{x}" y="24" width="62" height="30" rx="3"/>' for x in (106, 187, 268)) + "</g>"
          + '<g stroke="#D8321F" stroke-width="2.4"><path d="M79 39 H106 M168 39 H187 M249 39 H268"/></g>'
          + "".join(f'<circle cx="{x + 7 + i * 6.8:.1f}" cy="39" r="2.6" fill="#FFC52E" stroke="#1E1611" stroke-width=".9"/>' for x in (106, 187, 268) for i in range(8))
          + '<g font-family="Noto Sans" font-weight="bold" font-size="6.6" fill="#1E1611" text-anchor="middle"><text x="40" y="33">Arduino</text><text x="40" y="42">Nano Matter</text><text x="40" y="51">on its carrier</text>'
          '<text x="137" y="16">1st: bottom left</text><text x="218" y="16">2nd: top</text><text x="299" y="16">3rd: bottom right</text>'
          '<text x="137" y="66" fill="#D8321F">Wisdom</text><text x="218" y="66" fill="#D8321F">Power</text><text x="299" y="66" fill="#D8321F">Courage</text></g>'))
     + at(21, 146, 238, '<span class="red">Arduino Nano Matter</span>The brain of the lamp. It keeps the button, the magic and the wireless link to your smart home.', "it j")
     + at(21, 176, 238, '<span class="red">Nano Connector Carrier</span>The board the brain sits on. The chain of lights plugs in here.', "it j")
     + at(21, 206, 238, '<span class="red">Three Modulino Pixels</span>Light bars with eight coloured lights each, one per triangle. '
          "Each one has its own secret number, so the brain knows who is who.", "it j")
     + at(275, 158, 0, art.fairy(82, "wand")),
     "The lamp works on its own from the moment you plug it in. No app and no internet needed!")

# ---- 7-10: basic wisdom ---------------------------------------------------
page(7, band("Basic Wisdom")
     + at(21, 78, 0, "Let’s light the lamp!", "blue")
     + at(21, 94, 338, "Plug the lamp into USB power with a USB-C cable. After a few seconds it glows in Triforce gold at full brightness. That is all there is to it.", "lead j")
     + at(21, 121, 0, "How to use the button", "cap")
     + at(24, 152, 0, art.board(200))
     + at(0, 0, 380, art.svg(380, 290, '<g fill="none" stroke="#1E1611" stroke-width=".9"><path d="M126.5 193 V142 H233"/><path d="M80 201 V250 H100"/><path d="M27 206 V262 H100"/></g>'))
     + at(236, 137, 80, "<b>The button</b><br>The middle one. Everything in this booklet is done with it.", "lab", "font-weight:normal")
     + at(103, 245.6, 200, "Restart button (RST). Only restarts the lamp.", "lab")
     + at(103, 257.6, 200, "USB-C power", "lab")
     + at(292, 182, 0, art.fairy(76, "press")))
page(8, at(21, 18, 0, "One button, five commands", "blue")
     + at(21, 34, 332, "Click it quickly, or hold it down. The lamp counts your clicks before it answers.", "lead j")
     + "".join(at(21, 62 + k * 30.5, 82, art.svg(82, 25, '<rect x=".8" y=".8" width="80.4" height="23.4" rx="2" fill="#0a0808"/>' + sym), "") +
               at(114, 60 + k * 30.5, 238, f'<span class="red">{t}</span>{d}', "it j")
               for k, (sym, t, d) in enumerate((
                   ('<circle cx="41" cy="12.5" r="5.4" fill="#FFC52E"/>', "1 click: on or off",
                    "If an animation was running when you switched off, the next click brings it back."),
                   ('<circle cx="31" cy="12.5" r="5.4" fill="#F58A1F"/><circle cx="51" cy="12.5" r="5.4" fill="#F58A1F"/>', "2 clicks: next colour",
                    "Gold, red, orange, green, purple and white. See page 9."),
                   ('<circle cx="21" cy="12.5" r="5.4" fill="#7BE07B"/><circle cx="41" cy="12.5" r="5.4" fill="#7BE07B"/><circle cx="61" cy="12.5" r="5.4" fill="#7BE07B"/>', "3 clicks: next brightness",
                    "High, medium and low. See page 10."),
                   ('<rect x="24" y="7.6" width="34" height="9.8" rx="4.9" fill="#FF8FC4"/>', "Hold for 1 second: next animation",
                    "Let go as soon as the magic changes. See page 11."),
                   ('<rect x="8" y="7.6" width="66" height="9.8" rx="4.9" fill="#F0483A"/>', "Hold for 6 seconds: unpair",
                    "The lamp forgets your smart home. See page 18 first!"))))
     + at(21, 216, 332, "The lamp waits a short moment after a single click, in case you want to click again. It is not asleep, only polite.", "note pink"),
     "Clicks too slow? Keep the pause between them short, or the lamp thinks you are done.")

gems = [("Triforce gold", (255, 170, 0), "#F5A800", "#FFE07A", "#B87400"), ("Red", (255, 0, 0), "#E3262B", "#FF9A90", "#94120F"),
        ("Orange", (255, 85, 0), "#F2701D", "#FFBF8A", "#A03F06"), ("Green", (0, 255, 0), "#2FA83F", "#A6EB9A", "#146B22"),
        ("Purple", (170, 0, 255), "#8A3FC0", "#D9ACF5", "#54207C"), ("White", (255, 255, 255), "#EEF1F5", "#FFFFFF", "#B8C0CC")]
page(9, at(21, 18, 0, "Pick your colour!", "blue")
     + at(21, 34, 338, "Two quick clicks and the whole lamp changes colour. After white, you are back at gold.", "lead j")
     + at(21, 104, 338, "", "box", "height:42pt")
     + "".join(at(33 + k * 55, 56, 0, art.gem(26, m, l, d)) + at(33.5 + k * 55, 110, 0, tile(solid(c), 30))
               + at(18 + k * 55, 149, 60, n, "lab", "text-align:center;color:#D8321F") for k, (n, c, m, l, d) in enumerate(gems))
     + at(21, 166, 338, "Triforce gold is the lamp’s own colour. It always comes back to gold after it has been unplugged, "
          "no matter which colour you left it in.", "j")
     + at(21, 193, 338, '<span class="red">What if an animation is running?</span><br>Breathing, Chase, Comets, Spin, Sparkles, Fill and Lightning simply carry on in the new colour. '
          "Carousel, Fire, Lost Woods and Sunrise bring their own colours, so picking a colour ends them.", "j", "font-size:7.2pt;line-height:10.2pt")
     + at(21, 239, 338, "Where is blue? The lamp’s yellow shell does not let blue light through.", "note yel", "padding:4pt 8pt"),
     "The six colours always come in the same order. Overshot? Keep clicking and you will come round again.")
page(10, at(21, 18, 0, "Bright, brighter, brightest", "blue")
     + at(21, 34, 332, "Three quick clicks change the brightness. It works with plain colours and with every animation.", "lead j")
     + "".join(at(x, 146 - h, 0, art.candle(h, f)) + at(x + h * .36 - 15, 156, 0, tile(solid(GOLD, lv), 32)) + at(x + h * .36 - 34, 192, 70, f"<span class='red'>{n}</span><br>{p}", "lab", "text-align:center")
               for x, h, f, lv, n, p in ((44, 84, 1.05, 1, "High", "for reading maps"), (158, 72, .85, .35, "Medium", "for quiet evenings"), (270, 60, .6, .1, "Low", "for guarding sleep")))
     + at(21, 220, 332, "After Low comes High again. The lamp always starts at High when you plug it in.", "note lil"),
     "Low is a fine night light. Try it with Fire or Breathing.")

# ---- 11-14: the magic -----------------------------------------------------
page(11, band("The Magic")
     + at(21, 82, 338, "Glim knows eleven kinds of magic. Hold the button for one second and the next one begins!", "lead j")
     + at(21, 108, 226, "Hold the button until the lamp changes, then let go. Hold it again for the next animation. After the last one, "
          "Sunrise, the lamp goes back to its plain colour, and then the round starts again.", "j")
     + at(21, 160, 226, '<span class="red">Leaving the magic</span><br>Keep holding, one second at a time, until you reach the plain colour. Or click once to switch the lamp off.', "j")
     + at(21, 203, 226, "In your smart-home app you can jump straight to any animation. See page 17.", "note yel")
     + at(262, 108, 98, "", "box", "height:122pt")
     + at(262, 112, 98, "Whose colours?", "cap", "text-align:center")
     + at(270, 127, 84, '<span class="red">Yours:</span> Breathing, Chase, Comets, Spin, Sparkles, Fill, Lightning', "", "font-size:6.7pt;line-height:9.2pt")
     + at(270, 172, 84, '<span class="red">Their own:</span> Carousel, Fire, Lost Woods, Sunrise', "", "font-size:6.7pt;line-height:9.2pt")
     + at(283, 199, 0, tile(FRAMES["Comets"][0], 26)) + at(313, 199, 0, tile(FRAMES["Carousel"][1], 26))
     , "Holding for too long? If the triangles start turning red, let go! Page 18 tells you why.")
page(12, items(21, 20, ["Breathing", "Carousel", "Chase", "Comets"], [
     "The whole lamp breathes slowly in and out, from full light down to darkness. One breath takes about fourteen seconds. Try breathing along.",
     "The lamp drifts through seven colours: gold, orange, red, purple, pink, lime and green. A full ride takes just under a minute.",
     "A comet with a glowing tail races clockwise through the three triangles. One lap takes about twelve seconds.",
     "Two comets, half a lap apart, chase each other for ever. Nobody has ever seen one catch the other."], 58),
     "Comets and Chase look best in a dark room. Try them in green.")
page(13, items(21, 20, ["Spin", "Sparkles", "Fill", "Lightning"], [
     "The light is handed from triangle to triangle: Power, Courage, Wisdom, and round again.",
     "Fairy dust! Little lights flash up here and there and slowly fade over a soft glow.",
     "The triangles fill up drop by drop, all twenty-four of them. Then the light drains away in the same direction.",
     "A dark storm glow, and then a bolt strikes one triangle! It comes when you least expect it, a few seconds apart, and often flickers once more."], 58),
     "For a proper thunderstorm, switch the lamp to white before you call the lightning.")
page(14, items(21, 16, ["Fire", "Lost Woods", "Sunrise"], [
     "The two bottom triangles burn like a camp fire, and the flames lick up into the top one. Every few seconds a tall flame leaps higher.",
     "Leaves sway in a slow breeze, in deep and bright greens. Now and then a sunbeam glints through the branches.",
     "From darkness through red and orange to gold, in about half a minute. Then the lamp stays gold, like the morning."], 58)
     + at(21, 203, 268, "Sunrise plays only once. To see it again, switch the lamp off and on: the lamp remembers the animation and starts it from the beginning.", "note pink")
     + at(298, 190, 0, art.fairy(62, "wave")),
     "Fire never burns the same way twice. Watch the top triangle.")

# ---- 15-18: smart home ----------------------------------------------------
page(15, band("The Smart Home")
     + at(21, 82, 338, "Your lamp can also join the kingdom of your Smart Home. Then you can command it from your phone or with your voice.", "lead j")
     + at(21, 109, 214, "The lamp speaks <b>Matter</b>, a language that smart-home apps from different brands understand. It travels over "
          "<b>Thread</b>, a wireless network for small devices.", "j")
     + at(21, 156, 214, '<span class="red">What you need</span><br>1) A smart-home app that supports Matter, such as Apple Home, Google Home, Alexa, SmartThings or Home Assistant.'
          "<br>2) A hub at home that is a <b>Thread border router</b>. Many smart speakers and displays are, but not all. Check yours.", "j", "font-size:7.2pt;line-height:10.2pt")
     + at(248, 109, 0, art.svg(112, 118,
          '<g fill="none" stroke="#1F62AE" stroke-width="1.6" stroke-dasharray="3 3"><path d="M34 30 L58 56 M58 74 L58 88 M76 58 L91 35"/></g>'
          + art.O("M44 56 q0 -6 14 -6 q14 0 14 6 v12 q0 6 -14 6 q-14 0 -14 -6 Z", "#DDE3EA", 1.8) + '<ellipse cx="58" cy="56" rx="14" ry="5" fill="#8FD3F5" stroke="#1E1611" stroke-width="1.6"/>'
          + art.O("M12 4 h20 q3 0 3 3 v34 q0 3 -3 3 h-20 q-3 0 -3 -3 v-34 q0 -3 3 -3 Z", "#2B2A33", 1.8) + '<rect x="12" y="9" width="20" height="27" fill="#BFE0F2"/><polygon points="22,14 15,26 29,26" fill="#FFC52E" stroke="#1E1611" stroke-width="1"/>'
          + '<path d="M88 14 q8 -10 16 0 M91 19 q5 -6 10 0" fill="none" stroke="#1E1611" stroke-width="1.8" stroke-linecap="round"/>' + art.O("M96 22 a3 3 0 1 1 -.1 0", "#E3262B", 1.4)
          + '<g fill="#FFC52E" stroke="#1E1611" stroke-width="1.5" stroke-linejoin="round"><polygon points="58,88 50,101 66,101"/><polygon points="50,101 42,114 58,114"/><polygon points="66,101 58,114 74,114"/></g>'
          + '<g font-family="Noto Sans" font-weight="bold" font-size="6.2" fill="#1E1611"><text x="4" y="54">Your app</text><text x="78" y="68">Hub</text><text x="96" y="8" text-anchor="middle">Thread</text><text x="78" y="106">Lamp</text></g>')),
     "No smart home? No problem! Everything up to page 14 works without one.")
qr = subprocess.run(["qrencode", "-t", "SVG", "-m", "2", "-l", "M", "-o", "-", QR], capture_output=True, text=True, check=True).stdout
qr = re.sub(r"^.*?(<svg)", r"\1", qr, flags=re.S)
qr = re.sub(r'(<svg[^>]*?)width="[^"]*" height="[^"]*"', r'\1width="96pt" height="96pt"', qr, count=1)
page(16, at(21, 18, 0, "Joining the lamp to your app", "blue")
     + at(21, 36, 214, "".join(f'<div style="display:flex;margin-bottom:4.4pt"><b style="color:#D8321F;width:13pt;flex:none">{k}.</b><div class="j">{t}</div></div>' for k, t in enumerate((
         "Plug in the lamp and place it near your hub.",
         "In your app, choose to add a new device and pick <b>Matter</b>.",
         "Scan the code on this page, or type in the number below it.",
         "Your app will probably say that the lamp is <b>not certified</b>. That is normal for a handmade lamp. Choose to add it anyway.",
         "Wait while the app makes friends with the lamp. This can take a minute or two.",
         "Give the lights names and rooms, and you are done!"), 1)))
     + at(250, 24, 104, "", "box", "height:130pt") + at(254, 27, 96, qr)
     + at(250, 124, 104, "Pairing code", "cap", "text-align:center")
     + at(250, 135, 104, f"{CODE[:4]}-{CODE[4:7]}-{CODE[7:]}", "", "text-align:center;font:bold 9.6pt/13pt 'Nimbus Sans';letter-spacing:.02em")
     + at(21, 196, 214, "Some apps only accept handmade Matter devices after extra steps. If yours refuses, look up “uncertified” or “test” Matter devices in its help pages.", "note org", "font-size:6.4pt;line-height:8.6pt")
     + at(262, 172, 0, art.fairy(80, "wand")),
     "The button still works when the lamp is in your app. Use whichever is closer!")
page(17, at(21, 18, 0, "What you find in your app", "blue")
     + at(21, 34, 338, "One lamp, but fifteen things to control: four lights and eleven switches.", "lead j")
     + at(21, 50, 78, "", "box", "height:133pt")
     + at(43, 55, 0, tile(solid(GOLD), 34)) + at(43, 97, 0, tile([[(255, 60, 40)] * 8, [(255, 170, 0)] * 8, [(60, 220, 90)] * 8], 34)) + at(43, 143, 0, tile(FRAMES["Fire"][1], 34))
     + at(108, 52, 251, '<span class="red">Triforce</span>The whole lamp. Switch it on or off, choose any colour and set any brightness. All three triangles follow.', "it j")
     + at(108, 91, 251, '<span class="red">Triforce Power, Triforce Wisdom, Triforce Courage</span>One light for each triangle. Give each its own colour and brightness, '
          "or switch just one of them off. This is something only your app can do!", "it j")
     + at(108, 140, 251, '<span class="red">Eleven animation switches</span>Triforce Breathing, Triforce Carousel, and so on. Switch one on and the animation starts. '
          "Switch it off and the plain colour returns.", "it j")
     + at(21, 190, 338, "Only one animation runs at a time, so starting one switches off the others. If the lamp was off, it switches on too. "
          "Because they are ordinary switches, you can use them in scenes and timers: Sunrise in the morning, Fire in the evening.", "j", "font-size:7.2pt;line-height:10.2pt")
     + at(21, 235, 338, "Pick any colour you like, except blue: it can’t shine through the yellow shell.", "note lil", "padding:4pt 8pt"),
     "A colour picked with the button changes all three triangles, even ones coloured in the app.")
red = lambda n: [[seen] * 8 for seen in ((255, 40, 30) if t in order[:n] else (26, 18, 18) for t in range(3))]
order = (0, 2, 1)
page(18, at(21, 18, 0, "Saying goodbye to your smart home", "blue")
     + at(21, 34, 332, "Moving house, changing app or giving the lamp away? Unpair it first.", "lead j")
     + at(21, 50, 332, "Hold the button and keep holding. After three seconds the triangles turn red one by one. When six seconds have passed, the "
          "lamp forgets your smart home and restarts, ready to be paired again.", "j")
     + at(21, 90, 332, "", "box", "height:66pt")
     + "".join(at(43 + k * 84, 97, 0, tile(f, 38)) + at(27 + k * 84, 138, 70, t, "lab", "text-align:center") for k, (f, t) in enumerate((
         (red(1), "3 seconds"), (red(2), "4 seconds"), (red(3), "5 seconds"), (solid(GOLD), "6: it restarts"))))
     + "".join(at(96.5 + k * 84, 109, 0, art.svg(16, 14, '<path d="M1 5 h7 V1 l7 6 l-7 6 V9 h-7 Z" fill="#5FB4E8"/>')) for k in range(3))
     + at(21, 163, 332, "Changed your mind? Let go before the six seconds are over and nothing is forgotten.", "note rose")
     + at(21, 189, 258, '<span class="red">Don’t forget</span><br>Remove the old lamp from your app as well. The lamp can’t do that for you.', "j")
     + at(21, 225, 258, "On the way, the lamp also moves on to its next animation. That is harmless.", "j", "font-size:7pt;line-height:9.6pt")
     + at(288, 182, 0, art.fairy(66, "oops")),
     "Pressing RST or pulling the plug does not unpair the lamp. Only the long hold does.")

# ---- 19-20: ABCs ----------------------------------------------------------
def qa(x, y, w, rows):
    return at(x, y, w, "".join(f'<div style="margin-bottom:4.2pt"><span class="red">{q}</span>{a}</div>' for q, a in rows), "it j")


page(19, band("The Lamp ABCs")
     + at(21, 79, 0, "When the magic goes wrong", "blue")
     + qa(21, 95, 164, (("The lamp stays dark", "Click once: it may simply be off. Then check the cable and the power supply."),
                        ("One triangle stays dark", "Unplug the lamp, wait a few seconds and plug it in again. If you use an app, check that this triangle is not switched off there."),
                        ("My clicks do something else", "Click faster for two or three clicks, and wait a moment between commands."),
                        ("It always starts in gold", "That is how it is meant to be. Colour, brightness and animation are not kept without power.")))
     + qa(196, 95, 163, (("The app can’t find the lamp", "Unpair it (page 18), remove it from the app and add it again, close to the hub."),
                         ("“No response” after a power cut", "Give it a minute. The lamp needs a little time to find its Thread network again."),
                         ("A small light glows on the board", "A paired lamp has lost its Thread network. Check that your hub is switched on.")))
     + at(268, 199, 0, art.fairy(70, "oops")),
     "When all else fails, unplug the lamp and count to ten. It is the oldest spell there is.")
keys = [("1", "Breathing"), ("2", "Carousel"), ("3", "Chase"), ("4", "Comets"), ("5", "Spin"), ("6", "Sparkles"), ("7", "Fill"), ("8", "Lightning"), ("9", "Fire"), ("a", "Lost Woods"), ("b", "Sunrise"), ("0", "Stop")]
page(20, at(21, 18, 0, "Secrets for tinkerers", "blue")
     + at(21, 34, 332, "Are you a Maker too? The lamp runs an Arduino sketch, and you can change all of it.", "lead j")
     + at(21, 59, 332, '<span class="red">Magic words by cable</span>Connect the lamp to a computer and open the Serial Monitor at 115200 baud. Send one of these keys to start an animation. '
          "When the lamp is not paired, it also shows its pairing code here each time it starts.", "it j")
     + at(21, 100, 332, "".join(f'<div style="width:16.6%;display:flex;align-items:center;gap:3pt;height:16pt;font-size:6.3pt;letter-spacing:0;font-weight:bold"><span style="background:#0a0808;color:#FFC52E;width:11pt;height:11pt;text-align:center;font:bold 7.4pt/11pt \'Liberation Mono\'">{k}</span>{n}</div>' for k, n in keys),
          "box", "display:flex;flex-wrap:wrap;padding:3pt 5pt")
     + at(21, 146, 238, '<span class="red">animations.h</span>The speed of every animation is in the list ANIMATION_SPEEDS: 1 is very slow, 20 is fast. Fire has its own setting, FIRE_FRAME_MS, where a higher number is slower.', "it j")
     + at(21, 186, 238, '<span class="red">button.h</span>How long a hold is, and how much time you get between clicks.', "it j")
     + at(21, 208, 238, '<span class="red">triforce_lamp_nano_matter.ino</span>The six colours, the three brightness levels, and which light bar belongs to which triangle.', "it j")
     + at(21, 240, 332, "Upload with the board “Arduino Nano Matter” and the protocol stack “Matter”.", "note org", "padding:3.4pt 8pt;font-size:6.5pt")
     + at(276, 150, 0, art.fairy(78, "wand")))

# ---- 21-22: map -----------------------------------------------------------
page(21, at(0, 0, 380, art.world_map(False))
     + at(21, 24, 0, "Map of the<br>Eleven Lights", "pur")
     + at(21, 66, 180, "Every time you hold the button for one second, you take one step along this trail. It starts at the plain colour, "
          "leads past all eleven animations and ends back where it began.", "j", "font-size:7.8pt;line-height:11.4pt")
     + at(21, 128, 180, "Mind your step in the Lost Woods, and don’t look straight into the Sunrise!", "j", "font-size:7.8pt;line-height:11.4pt")
     + at(36, 186, 0, art.fairy(84, "wave")), bg="#DCD3EE")
page(22, at(0, 0, 380, art.world_map(True)), bg="#DCD3EE")

# ---- Back cover -----------------------------------------------------------
page(0, at(0, 58, 380, "The button at a glance", "", "text-align:center;font:italic bold 11pt/14pt 'Nimbus Sans';letter-spacing:0")
     + at(82, 80, 216, "".join(f'<div style="display:flex;border-top:.8pt solid #1E1611;padding:3.4pt 2pt"><b style="width:92pt">{a}</b><span>{b}</span></div>' for a, b in (
         ("1 click", "On / off"), ("2 clicks", "Next colour"), ("3 clicks", "Next brightness"), ("Hold 1 second", "Next animation"), ("Hold 6 seconds", "Unpair")))
         + '<div style="border-top:.8pt solid #1E1611"></div>', "", "font-size:7.8pt")
     + at(174, 192, 0, art.svg(32, 28, '<g fill="#EA2430"><polygon points="16,0 8,14 24,14"/><polygon points="8,14 0,28 16,28"/><polygon points="24,14 16,28 32,28"/></g>'))
     + at(0, 226, 380, f"<b>Made by {CREDIT}</b><br>Triforce Lamp, Arduino Nano Matter edition<br>An unofficial fan-made project. Not affiliated with Nintendo.", "", "text-align:center;font:6.6pt/9pt 'Nimbus Sans';letter-spacing:.02em"),
     bg="#B99B75")



def print_pdf(body, out, css=""):
    html = f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Triforce Lamp Instruction Booklet</title><style>{CSS}{css}</style></head><body>{body}</body></html>'
    with tempfile.TemporaryDirectory() as tmp:
        src = pathlib.Path(tmp) / "booklet.html"
        src.write_text(html, encoding="utf-8")
        subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", f"--user-data-dir={tmp}/profile", "--no-pdf-header-footer",
                        f"--print-to-pdf={out}", src.as_uri()], check=True, capture_output=True, timeout=100)


# ---- A4 version to print, cut, fold and staple ----------------------------
# One double page (at original size) per side of a landscape A4 sheet.
W, H = 380, 290                                   # one booklet page, pt
A4W, A4H = 297 * 72 / 25.4, 210 * 72 / 25.4
X0, Y0 = 40.75, 152.25                            # double page centred on the sheet; fold on a whole pixel, so no gap
BLEED = 3 * 72 / 25.4                             # colour printed past the cut, so no white edge shows
PRINT_CSS = f"""
@page {{ size: 297mm 210mm; margin: 0 }}
.sheet {{ position: relative; width: {A4W:.3f}pt; height: {A4H - .5:.3f}pt; overflow: hidden; contain: strict; break-after: page }}
.sheet:last-child {{ break-after: auto }}
.sheet .page {{ position: absolute; break-after: auto; page-break-after: auto }}
.half {{ position: absolute; overflow: hidden; contain: strict }}      /* strict: or Chrome shrinks the sheet to fit the hidden parts */
.waste {{ position: absolute; font: 8pt/11.5pt 'Noto Sans'; color: #555; text-align: center; left: 60pt; right: 60pt }}
"""


def put(n, right):
    """Booklet page n (1 = cover) on the left or right half, plus mirrored copies outside the cut that make the bleed."""
    x, b = X0 + (W if right else 0), BLEED
    plain = re.sub(r'<div class="a num".*?</div>', "", pages[n - 1])
    plain = re.sub(r'(<div class="a strip"[^>]*>).*?</div>', r"\1</div>", plain)

    def mirrored(cx, cy, w, h, px, py, sx, sy):          # clip box, page position, flips
        copy = plain.replace('class="page" style="', f'class="page" style="left:{px - cx:.3f}pt;top:{py - cy:.3f}pt;transform:scale({sx},{sy});', 1)
        return f'<div class="half" style="left:{cx:.3f}pt;top:{cy:.3f}pt;width:{w:.3f}pt;height:{h:.3f}pt">{copy}</div>'
    o = .75                                              # tuck the copies under the page, so no hairline shows
    side, side_page = (x + W - o, x + W - o) if right else (x - b, x - W + o)
    under = []
    for y, py in ((Y0 - b, Y0 - H + o), (Y0 + H - o, Y0 + H - o)):
        under.append(mirrored(side, y, b + o, b + o, side_page, py, -1, -1))
        under.append(mirrored(x, y, W, b + o, x, py, 1, -1))
    under.append(mirrored(side, Y0, b + o, H, side_page, Y0, -1, 1))
    over = pages[n - 1].replace('class="page" style="', f'class="page" style="left:{x:.3f}pt;top:{Y0:.3f}pt;', 1)
    return "".join(under), over


def marks():
    gap, length = BLEED + 2, 13
    x1, y1 = X0 + 2 * W, Y0 + H
    d = "".join(f"M{x:.2f} {y0:.2f} V{y2:.2f} " for x in (X0, x1) for y0, y2 in ((Y0 - gap, Y0 - gap - length), (y1 + gap, y1 + gap + length)))
    d += "".join(f"M{x0:.2f} {y:.2f} H{x2:.2f} " for y in (Y0, y1) for x0, x2 in ((X0 - gap, X0 - gap - length), (x1 + gap, x1 + gap + length)))
    f = X0 + W
    fold = f"M{f:.2f} {Y0 - gap:.2f} V{Y0 - gap - 22:.2f} M{f:.2f} {y1 + gap:.2f} V{y1 + gap + 22:.2f}"
    return (f'<svg style="position:absolute;left:0;top:0" width="{A4W:.2f}pt" height="{A4H - 1:.2f}pt" viewBox="0 0 {A4W:.2f} {A4H - 1:.2f}" fill="none" stroke="#000">'
            f'<path d="{d}" stroke-width=".5"/><path d="{fold}" stroke-width=".8" stroke-dasharray="3 2.4"/></svg>')


def sheets():
    n, out = len(pages), []
    assert n % 4 == 0
    count = n // 4
    for i in range(count):
        for back in (False, True):
            left, right = (2 + 2 * i, n - 1 - 2 * i) if back else (n - 2 * i, 1 + 2 * i)
            (u1, o1), (u2, o2) = put(left, False), put(right, True)
            where = "outside of the booklet" if i == 0 else "middle of the booklet" if i == count - 1 else ""
            head = f"Sheet {i + 1} of {count}, {'back' if back else 'front'}" + (f" ({where})" if where and back == (i == count - 1) else "")
            top = f'<div class="waste" style="top:{Y0 - 62:.1f}pt"><b>{head}</b></div>'
            foot = ""
            if not back:
                mm100 = 100 * 72 / 25.4
                foot = (f'<div class="waste" style="top:{Y0 + H + 38:.1f}pt">Cut along the solid marks. Fold on the dashed marks, with this side facing out.<br>'
                        f'<span style="display:inline-block;width:{mm100:.3f}pt;height:5pt;border:.6pt solid #555;border-top:0;margin-top:9pt"></span><br>This line must measure 100 mm. If it doesn’t, print again at 100% (actual size).</div>')
            out.append(f'<div class="sheet">{u1}{u2}{o1}{o2}{"" if back else marks()}{top}{foot}</div>')
    return "".join(out)


def printer_hints(path):
    """Ask PDF viewers for actual size and flipping on the short edge (viewers may ignore it)."""
    data = path.read_bytes()
    root = int(re.findall(rb"/Root (\d+) 0 R", data)[-1])
    size = int(re.findall(rb"/Size (\d+)", data)[-1])
    prev = int(re.findall(rb"startxref\s+(\d+)", data)[-1])
    info = re.findall(rb"/Info \d+ 0 R", data)
    obj = re.search(rb"(?:^|\n)%d 0 obj\s*(<<.*?>>)\s*endobj" % root, data, re.S).group(1)
    hints = b"/PrintScaling /None /Duplex /DuplexFlipShortEdge"
    if re.search(rb"/ViewerPreferences\s*<<", obj):
        obj = re.sub(rb"/ViewerPreferences\s*<<", b"/ViewerPreferences <<" + hints + b" ", obj, count=1)
    else:
        obj = obj[:-2] + b" /ViewerPreferences <<" + hints + b">>>>"
    data += b"" if data.endswith(b"\n") else b"\n"
    at_obj = len(data)
    data += b"%d 0 obj\n%s\nendobj\n" % (root, obj)
    at_xref = len(data)
    data += b"xref\n%d 1\n%010d 00000 n \ntrailer\n<</Size %d /Root %d 0 R %s /Prev %d>>\nstartxref\n%d\n%%%%EOF\n" % (
        root, at_obj, size, root, info[-1] if info else b"", prev, at_xref)
    path.write_bytes(data)


if __name__ == "__main__":
    print_pdf("".join(pages), OUT)
    print(OUT, len(pages), "pages")
    print_pdf(sheets(), OUT_A4, PRINT_CSS)
    printer_hints(OUT_A4)
    print(OUT_A4, len(pages) // 4, "A4 sheets, double-sided")
