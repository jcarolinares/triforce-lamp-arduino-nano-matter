# 🔺 Triforce Lamp — Arduino Nano Matter

A Zelda Triforce lamp controlled from any Matter smart-home app (Apple Home, Google Home, Alexa, Home Assistant, SmartThings…) over Thread.

**User guide:** [Triforce Lamp Instruction Booklet](booklet/Triforce_Lamp_Instruction_Booklet.pdf) (24 pages).

**Print it yourself:** [A4 print version](booklet/Triforce_Lamp_Booklet_A4_Print.pdf), 6 sheets. Print double-sided at 100% size, flipping on the short edge. Cut along the marks, fold, put the sheets inside each other (sheet 1 outside) and staple the fold.

`python3 booklet/make_booklet.py` rebuilds both PDFs.

## Hardware

- Arduino Nano Matter
- Nano Connector Carrier
- 3× Modulino Pixels, daisy-chained on Qwiic, one inside each triangle

Each Modulino Pixels **must have its own I2C address** (use the *Modulino Pixels Address Setup* sketch first). The sketch finds them automatically at any address and assigns them by address (`ADDRESS_RANK` in the sketch):

| Pixels address | Triangle | Matter device name |
| --- | --- | --- |
| highest (0x41) | top | Triforce Power |
| lowest (0x36) | bottom left | Triforce Wisdom |
| middle (0x40) | bottom right | Triforce Courage |

## Matter devices

The board shows up as four colour lights:

- **Triforce**: the whole lamp. On/off, colour and brightness are copied to all three triangles. Only what you change is copied, so dimming the whole lamp keeps each triangle's own colour.
- **Triforce Power / Wisdom / Courage**: one per triangle.

The **Triforce** light stays "on" while any triangle is on. The lamp always starts in Triforce gold.

## Animations

The animations come from the *Interactive Triforce Lamp* App Lab program (UNO Q). Each one shows up as an extra on/off switch in your Matter app:

| Key | Switch | Animation | Colours |
| --- | --- | --- | --- |
| `1` | Triforce Breathing | all LEDs slowly fade between dark and full | yours |
| `2` | Triforce Carousel | crossfade through seven colours (no blue: the yellow shell blocks it) | own |
| `3` | Triforce Chase | a comet runs through each triangle in turn | yours |
| `4` | Triforce Comets | two comets, half a loop apart | yours |
| `5` | Triforce Spin | the light passes from triangle to triangle | yours |
| `6` | Triforce Sparkles | fairy sparkles over a dim glow | yours |
| `7` | Triforce Fill | the triangles fill up LED by LED, then empty | yours |
| `8` | Triforce Lightning | dark glow with flashes and flickers | yours |
| `9` | Triforce Fire | the bottom triangles burn, flames rise into the top one | own |
| `a` | Triforce Lost Woods | leaves swaying in greens, with sunbeams | own |
| `b` | Triforce Sunrise | one slow fade from darkness to gold, then stays gold | own |

- One animation runs at a time: starting one switches the others off, and switches the lamp on if it was off.
- Brightness and on/off still work on the whole lamp and on each triangle.
- "Yours" animations use the triangles' colours and follow colour changes. Picking a colour stops an animation that has its own colours.
- Switching off the animation or the lamp ends it. The running animation isn't remembered after a power cut.
- The keys start an animation from the Serial Monitor; `0` stops it.
- Speed: `ANIMATION_SPEEDS` in `animations.h` has one value per animation, on the app's Tempo scale from 1 (very slow) to 20 (fast). Sparkles, Lightning and Fire have been retuned for this lamp.

Matter has no standard light-effects feature, which is why they are switches.

## Build & flash

Clone into a folder named like the sketch (Arduino requires it):

```bash
git clone https://github.com/jcarolinares/triforce-lamp-arduino-nano-matter.git triforce_lamp_nano_matter
```

1. Install the **Silicon Labs** core (5.0.0+) and the **Arduino_Modulino** library (0.10.0+).
2. Board: **Arduino Nano Matter**, *Tools → Protocol stack → Matter*.
3. Upload, open the Serial Monitor at 115200 baud, and pair with the manual pairing code or QR code URL it prints.

```bash
arduino-cli compile -u -p /dev/ttyACM0 -b SiliconLabs:silabs:nano_matter:protocol_stack=matter .
```

## On-board controls

The lamp works fully without Matter, using only the button on the board:

| Button | What it does |
| --- | --- |
| 1 click | lamp on / off (switching on resumes the last animation) |
| 2 clicks | next colour: Triforce gold, red, orange, green, purple, white |
| 3 clicks | next brightness: high, medium, low |
| hold 1 s | next animation; after the last one, back to the plain colour |
| hold 6 s | unpair from Matter and reboot, ready to pair again |

From 3 s on, the triangles turn red one by one as an unpair warning. Let go before the 6 s to cancel. Holding also moves to the next animation on the way.

The lamp always starts in Triforce gold at full brightness after a power cut.

- **Built-in LED**: on if a paired lamp loses its Thread connection; off when the lamp is used without Matter.
- **Identify** from your Matter app: the triangle (or the whole lamp) blinks white.

## License

Created by Julián Caro Linares. The code and the booklet are licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) (Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International); see [LICENSE](LICENSE).

This is an unofficial, fan-made project inspired by The Legend of Zelda. It is not made, sponsored or approved by Nintendo, and the license does not cover Nintendo's names and trademarks.
