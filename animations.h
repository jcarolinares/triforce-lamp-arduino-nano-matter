/*
   Animations for the Triforce Lamp, ported from the "Interactive Triforce Lamp"
   App Lab program (UNO Q): same maths, palettes and tempo scale.

   The sketch fills in base / baseBright from the Matter lights, calls start()
   to pick an animation and renderFrame() every FRAME_MS.
   Triangles: 0 = top, 1 = left, 2 = right.
 */
#pragma once
#include <Arduino.h>
#include <Arduino_Modulino.h>
#include <algorithm>
#include <math.h>

#define FRAME_MS          20
#define FIRE_FRAME_MS     31    // the fire advances one step per frame: higher = slower fire

enum Mode { STATIC = -1, BREATHE, CAROUSEL, CHASE, COMETS, SPIN, SPARKLE, FILL, LIGHTNING, FIRE, FOREST, SUNRISE, MODE_COUNT };

// Name of each animation's switch in the Matter app
static const char* const ANIMATION_NAMES[MODE_COUNT] = {
  "Triforce Breathing", "Triforce Carousel", "Triforce Chase", "Triforce Comets",
  "Triforce Spin", "Triforce Sparkles", "Triforce Fill", "Triforce Lightning",
  "Triforce Fire", "Triforce Lost Woods", "Triforce Sunrise"
};

// Tempo of each animation: 1 (very slow) .. 20 (fast), decimals allowed
static const float ANIMATION_SPEEDS[MODE_COUNT] = {
  6,     // Breathing
  6,     // Carousel
  2.5,   // Chase
  2.5,   // Comets
  3,     // Spin
  10,    // Sparkles
  2.6,   // Fill
  6,     // Lightning
  6,     // Fire
  6,     // Lost Woods
  6      // Sunrise
};

extern ModulinoPixels pixels[];
extern int nPixels;

namespace anim {

#define MAX_TRIANGLES     3
#define LEDS_PER_TRIANGLE 8
#define MAX_SPEED         20
#define SLOW_FACTOR       4.0f  // speed 1 is this many times slower than each animation's "slow" value
#define FIRE_DELAY        40    // fire: frames for heat to rise from the base to the top

struct Rgb { int r, g, b; };

static Rgb base[MAX_TRIANGLES];          // colour of each triangle
static int baseBright[MAX_TRIANGLES];    // brightness in %, 0 = off
static bool hold[MAX_TRIANGLES];         // true: leave this triangle alone (identify)

// No blue: the shell is printed in yellow plastic, which blocks blue light.
// The order also keeps the fades between neighbours away from blue.
static const Rgb CAROUSEL_COLOURS[] = {
  {255, 170, 0}, {255, 90, 0}, {220, 0, 0}, {150, 0, 255}, {255, 40, 120},
  {180, 255, 0}, {0, 220, 80}
};
static const Rgb FIRE_COLOURS[] = {      // embers .. yellow-white core
  {20, 0, 0}, {140, 0, 0}, {230, 30, 0}, {255, 90, 0}, {255, 160, 0}, {255, 220, 60}
};
static const Rgb FOREST_COLOURS[] = {    // deep shade .. sunbeam
  {0, 40, 5}, {0, 120, 15}, {0, 255, 0}, {90, 255, 40}, {190, 255, 120}
};
static const Rgb SUNRISE_COLOURS[] = {   // night .. gold
  {40, 0, 0}, {150, 5, 0}, {230, 40, 0}, {255, 110, 0}, {255, 170, 0}
};
static const Rgb* palette = nullptr;
static int paletteSize = 0;

static int mode = STATIC;
static float speed = 6;
static unsigned long animStart = 0;
static float sparkle[MAX_TRIANGLES][LEDS_PER_TRIANGLE];
static float flash = 0;                  // lightning: current flash level
static float flashTri[MAX_TRIANGLES];
static unsigned long flickerAt = 0;      // lightning: time of a follow-up flicker
static float heat[MAX_TRIANGLES][LEDS_PER_TRIANGLE];
static float heatTarget[MAX_TRIANGLES][LEDS_PER_TRIANGLE];  // fire: heat each LED is drifting towards
static float rising[FIRE_DELAY];         // fire: base heat on its way up
static int risingIdx = 0;
#define LEAP_MS 2160                     // fire: how long a taller flame lasts
static unsigned long leapAt = 0;         // fire: start of the next taller flame
static unsigned long strikeAt = 0;       // lightning: time of the next strike

// Random number from 0 to n - 1. Don't use random(n) here: in the Silicon Labs
// core 5.0.0 it returns negative numbers half of the time. random(0, n) is fine.
static long rnd(long n) {
  return random(0, n);
}

// Random number from -(n - 1) to n - 1. The fire was tuned with these.
static long rndSigned(long n) {
  return rnd(2) ? rnd(n) : -rnd(n);
}

// Chase and spin go around the Triforce clockwise: top, right, left
static const int RING[MAX_TRIANGLES] = {0, 2, 1};
// Triangles whose LEDs run in reverse. LED 0 is on the left in all three, and the
// light goes clockwise: left to right along the top, right to left along the bottom.
// Order: top, bottom left, bottom right.
static const bool REVERSED[MAX_TRIANGLES] = {false, true, true};

// Physical LED for the i-th step along a triangle's path
static int pathLed(int tri, int i) {
  return REVERSED[tri] ? LEDS_PER_TRIANGLE - 1 - i : i;
}

// Speed as 0 (slowest) .. 1 (fastest)
static float tempo() {
  return (speed - 1) / (float)(MAX_SPEED - 1);
}

// Period of one animation cycle, from SLOW_FACTOR x slowMs at speed 1 down to
// fastMs at the top speed. Geometric, so each Tempo step feels like the same
// change, at the slow end as much as at the fast end.
static unsigned long period(unsigned long slowMs, unsigned long fastMs) {
  float slowest = slowMs * SLOW_FACTOR;
  return (unsigned long)(slowest * powf(fastMs / slowest, tempo()));
}

// The Pixels only have 32 hardware brightness steps, too coarse for smooth
// fades. Use the smallest hardware step that reaches the level, then scale
// the 8-bit colour for the rest, giving thousands of usable levels.
static void setLed(int tri, int led, Rgb c, float level) {
  level = constrain(level, 0.0f, 1.0f);
  int hw = (int)ceilf(level * 31);
  if (hw == 0) {
    pixels[tri].set(led, ModulinoColor(0, 0, 0), 0);
    return;
  }
  float scale = level * 31 / hw;
  ModulinoColor col((int)(c.r * scale + 0.5f), (int)(c.g * scale + 0.5f), (int)(c.b * scale + 0.5f));
  // set() maps 0-100 to 0-31 rounding down; this percentage lands exactly on hw
  pixels[tri].set(led, col, (hw * 100 + 30) / 31);
}

static Rgb lerp(Rgb a, Rgb b, float f) {
  return {(int)(a.r + (b.r - a.r) * f), (int)(a.g + (b.g - a.g) * f), (int)(a.b + (b.b - a.b) * f)};
}

static float smooth(float f) {
  return f * f * (3 - 2 * f);
}

static void renderStatic() {
  for (int t = 0; t < nPixels; t++)
    for (int i = 0; i < LEDS_PER_TRIANGLE; i++) setLed(t, i, base[t], baseBright[t] / 100.0f);
}

// All LEDs fade gently between dim and full
static void renderBreathe(unsigned long now) {
  float phase = (now % period(8000, 1500)) / (float)period(8000, 1500);
  float wave = 0.5f - 0.5f * cosf(phase * 2 * PI);
  wave *= wave;  // gamma: our eyes see brightness changes logarithmically
  for (int t = 0; t < nPixels; t++)
    for (int i = 0; i < LEDS_PER_TRIANGLE; i++)
      setLed(t, i, base[t], baseBright[t] / 100.0f * wave);  // all the way down to dark
}

// All LEDs crossfade through the palette together
static void renderCarousel(unsigned long now) {
  if (paletteSize < 2) { renderStatic(); return; }
  unsigned long step = period(5000, 600);
  float pos = (now % (step * paletteSize)) / (float)step;
  int k = (int)pos;
  Rgb c = lerp(palette[k % paletteSize], palette[(k + 1) % paletteSize], smooth(pos - k));
  for (int t = 0; t < nPixels; t++)
    for (int i = 0; i < LEDS_PER_TRIANGLE; i++) setLed(t, i, c, baseBright[t] / 100.0f);
}

// Comets with fading tails run along the path through the triangles, evenly
// spaced: one for the chase, two for the comets. With two comets 12 LEDs
// apart, one changes triangle while the other is half-way through one.
static void renderChase(unsigned long now, int comets) {
  int total = nPixels * LEDS_PER_TRIANGLE;
  float spacing = total / (float)comets;
  unsigned long stepMs = period(160, 25);
  float head = fmodf(now / (float)stepMs, total);
  const float tail = 5.0f;
  for (int n = 0; n < nPixels; n++) {
    int t = RING[n] < nPixels ? RING[n] : n;
    for (int i = 0; i < LEDS_PER_TRIANGLE; i++) {
      // Distance behind the nearest comet ahead; wraps from the last triangle to the first
      float d = fmodf(head - (n * LEDS_PER_TRIANGLE + i), spacing);
      if (d < 0) d += spacing;
      float level = d < tail ? 1.0f - d / tail : 0.0f;
      setLed(t, pathLed(t, i), base[t], baseBright[t] / 100.0f * level * level);
    }
  }
}

// The light passes from triangle to triangle, crossfading
static void renderSpin(unsigned long now) {
  float pos = (now % period(6000, 900)) / (float)period(6000, 900) * nPixels;
  for (int n = 0; n < nPixels; n++) {
    int t = RING[n] < nPixels ? RING[n] : n;
    float d = fabsf(pos - n);
    d = fminf(d, nPixels - d);  // circular distance
    float level = fmaxf(0.0f, 1.0f - d);
    level = level * level * (3 - 2 * level);
    for (int i = 0; i < LEDS_PER_TRIANGLE; i++)
      setLed(t, i, base[t], baseBright[t] / 100.0f * level);  // fully dark between passes
  }
}

// Random LEDs flash and slowly fade, like fairy sparkles over a dim glow
static void renderSparkle() {
  float decay = 0.992f - 0.027f * tempo();  // each sparkle takes seconds to fade
  int chance = 10 + (int)(60 * tempo());    // per 10000, per LED, per frame
  for (int t = 0; t < nPixels; t++)
    for (int i = 0; i < LEDS_PER_TRIANGLE; i++) {
      sparkle[t][i] *= decay;
      if (rnd(10000) < chance) sparkle[t][i] = 1.0f;
      setLed(t, i, base[t], baseBright[t] / 100.0f * (0.25f + 0.75f * sparkle[t][i]));
    }
}

// The triangles fill up LED by LED, then empty in the same direction
static void renderFill(unsigned long now) {
  int total = nPixels * LEDS_PER_TRIANGLE;
  unsigned long stepMs = period(250, 35);
  float pos = (now % (stepMs * total * 2)) / (float)stepMs;
  bool filling = pos < total;
  if (!filling) pos -= total;
  for (int n = 0; n < nPixels; n++) {
    int t = RING[n] < nPixels ? RING[n] : n;
    for (int i = 0; i < LEDS_PER_TRIANGLE; i++) {
      float edge = constrain(pos - (n * LEDS_PER_TRIANGLE + i), 0.0f, 1.0f);  // soft leading edge
      float level = filling ? edge : 1.0f - edge;
      setLed(t, pathLed(t, i), base[t], baseBright[t] / 100.0f * smooth(level));
    }
  }
}

// A dark storm glow. Now and then lightning strikes one triangle, faintly
// lighting up the others, and fades away; most strikes flicker once more.
static void renderLightning(unsigned long now) {
  flash *= 0.97f - 0.06f * tempo();
  if (now >= strikeAt) {
    flash = 1.0f;
    int hit = rnd(MAX_TRIANGLES);
    for (int t = 0; t < MAX_TRIANGLES; t++) flashTri[t] = t == hit ? 1.0f : 0.15f + rnd(20) / 100.0f;
    if (rnd(10) < 6) flickerAt = now + 350 + rnd(350);
    unsigned long gap = period(5000, 800);
    strikeAt = now + gap / 2 + rnd(gap);
  } else if (flickerAt && now >= flickerAt) {
    flash = 0.6f + rnd(40) / 100.0f;
    flickerAt = 0;
  }
  for (int t = 0; t < nPixels; t++) {
    float level = 0.05f + 0.95f * flash * flashTri[t];
    for (int i = 0; i < LEDS_PER_TRIANGLE; i++) setLed(t, i, base[t], baseBright[t] / 100.0f * level);
  }
}

// One slow sunrise through the palette (dark red .. gold), then hold its last colour
static void renderSunrise(unsigned long now) {
  if (paletteSize < 2) { renderStatic(); return; }
  float p = fminf(1.0f, now / (float)period(20000, 3000));
  float pos = p * (paletteSize - 1);
  int k = std::min<int>((int)pos, paletteSize - 2);
  Rgb c = lerp(palette[k], palette[k + 1], smooth(pos - k));
  float level = smooth(fminf(1.0f, p * 2.5f));  // rise from darkness
  for (int t = 0; t < nPixels; t++)
    for (int i = 0; i < LEDS_PER_TRIANGLE; i++) setLed(t, i, c, baseBright[t] / 100.0f * level);
}

// Fire: the bottom triangles are the burning base, flickering hot; flare-ups
// rise and reach the top triangle a moment later, cooler and more broken up,
// like flame tips. Heat (0..1) is coloured through the palette (dark .. red ..
// orange .. yellow).
static Rgb heatColour(float h) {
  if (paletteSize < 2) return {(int)(255 * h), (int)(120 * h * h), 0};
  float pos = constrain(h, 0.0f, 1.0f) * (paletteSize - 1);
  int k = std::min<int>((int)pos, paletteSize - 2);
  return lerp(palette[k], palette[k + 1], pos - k);
}

static void renderFire(unsigned long now) {
  const int top = 0;  // the top triangle; the others are the base
  float response = 0.07f + 0.16f * tempo();  // how quickly LEDs drift to their new heat
  int change = 70 + (int)(200 * tempo());    // per mille, per LED, per frame: picks a new heat
  float baseSum = 0;
  int baseCount = 0;
  for (int t = 0; t < nPixels; t++) {
    if (t == top && nPixels > 1) continue;
    for (int i = 0; i < LEDS_PER_TRIANGLE; i++) {
      if (rndSigned(1000) < change) {
        float target = 0.30f + rndSigned(70) / 100.0f;        // flickering burn
        int event = rndSigned(100);
        if (event < 8) target *= 0.35f;                    // an LED dips to embers
        else if (event < 20) target = 1.0f;                // flare-up
        heatTarget[t][i] = target;
      }
      heat[t][i] += (heatTarget[t][i] - heat[t][i]) * response;
      baseSum += heat[t][i];
      baseCount++;
    }
  }
  // Base heat climbs to the top through a short delay line, cooling on the way
  float baseAvg = baseCount ? baseSum / baseCount : 0;
  float risen = rising[risingIdx];
  rising[risingIdx] = baseAvg;
  risingIdx = (risingIdx + 1) % FIRE_DELAY;
  if (nPixels > 1) {
    // Now and then the flames leap higher into the top triangle for a moment
    if (now >= leapAt + LEAP_MS) leapAt = now + 2400 + rnd(5400);
    float leap = now > leapAt ? sinf(PI * (now - leapAt) / LEAP_MS) : 0.0f;
    float height = 1.0f + 0.6f * leap;
    for (int i = 0; i < LEDS_PER_TRIANGLE; i++) {
      if (rndSigned(1000) < change) {
        float tip = 0.35f + rndSigned(55) / 100.0f;          // tips flicker and break up
        if (rndSigned(100) < 8) tip *= 0.3f;                 // a tip briefly goes out
        heatTarget[top][i] = tip;
      }
      heat[top][i] += (risen * heatTarget[top][i] * height + 0.15f * leap - heat[top][i]) * response * 1.5f;
    }
  }
  for (int t = 0; t < nPixels; t++)
    for (int i = 0; i < LEDS_PER_TRIANGLE; i++) {
      float h = constrain(heat[t][i], 0.0f, 1.0f);
      setLed(t, i, heatColour(h), baseBright[t] / 100.0f * (0.10f + 0.90f * h * h));  // squared: stronger contrast
    }
}

// Lost Woods: leaves sway in a slow breeze that rolls around the Triforce,
// mixing deep and bright greens, while sunbeams glint through the canopy.
// The palette runs from dark forest green to a pale sunlit green.
static Rgb paletteAt(float f) {
  if (paletteSize < 2) return {0, (int)(255 * f), 0};
  float pos = constrain(f, 0.0f, 1.0f) * (paletteSize - 1);
  int k = std::min<int>((int)pos, paletteSize - 2);
  return lerp(palette[k], palette[k + 1], pos - k);
}

static void renderForest(unsigned long now) {
  int total = nPixels * LEDS_PER_TRIANGLE;
  float t = now / (float)period(6000, 800);  // breeze cycles
  float decay = 0.96f - 0.08f * tempo();
  int chance = 2 + (int)(8 * tempo());  // per mille, per LED, per frame
  for (int n = 0; n < nPixels; n++) {
    int tri = RING[n] < nPixels ? RING[n] : n;
    for (int i = 0; i < LEDS_PER_TRIANGLE; i++) {
      int p = n * LEDS_PER_TRIANGLE + i;
      // Two slow waves: the breeze rolling around, and each leaf's own sway
      float breeze = 0.5f + 0.5f * sinf(2 * PI * (t - p / (float)total));
      float sway = 0.5f + 0.5f * sinf(2 * PI * t * 1.7f + p * 2.3f);
      float leaf = 0.15f + 0.6f * (0.6f * breeze + 0.4f * sway);
      // Sunbeams: a leaf briefly lights up pale green and fades back
      sparkle[tri][i] *= decay;
      if (rnd(1000) < chance) sparkle[tri][i] = 1.0f;
      float glint = sparkle[tri][i];
      float shade = leaf + (1.0f - leaf) * glint;
      Rgb c = paletteAt(shade);
      setLed(tri, i, c, baseBright[tri] / 100.0f * (0.35f + 0.65f * shade));
    }
  }
}
template <size_t N> static void usePalette(const Rgb (&colours)[N]) {
  palette = colours;
  paletteSize = N;
}

// True for animations with their own colours, false for those using the lamp's
static bool hasOwnColours(int m) {
  return m == CAROUSEL || m == FIRE || m == FOREST || m == SUNRISE;
}

static void start(int newMode) {
  mode = newMode;
  if (mode != STATIC) speed = ANIMATION_SPEEDS[mode];
  paletteSize = 0;
  if (mode == CAROUSEL) usePalette(CAROUSEL_COLOURS);
  if (mode == FIRE)     usePalette(FIRE_COLOURS);
  if (mode == FOREST)   usePalette(FOREST_COLOURS);
  if (mode == SUNRISE)  usePalette(SUNRISE_COLOURS);
  animStart = millis();
  flash = 0;
  flickerAt = 0;
  strikeAt = 1000;
  leapAt = 2000;
  for (int t = 0; t < MAX_TRIANGLES; t++)
    for (int i = 0; i < LEDS_PER_TRIANGLE; i++) sparkle[t][i] = heat[t][i] = heatTarget[t][i] = 0;
  for (int i = 0; i < FIRE_DELAY; i++) rising[i] = 0;
}

static void renderFrame() {
  if (nPixels == 0) return;
  unsigned long now = millis() - animStart;
  switch (mode) {
    case BREATHE:   renderBreathe(now); break;
    case CAROUSEL:  renderCarousel(now); break;
    case CHASE:     renderChase(now, 1); break;
    case COMETS:    renderChase(now, 2); break;
    case FIRE:      renderFire(now); break;
    case FOREST:    renderForest(now); break;
    case SPIN:      renderSpin(now); break;
    case SPARKLE:   renderSparkle(); break;
    case FILL:      renderFill(now); break;
    case LIGHTNING: renderLightning(now); break;
    case SUNRISE:   renderSunrise(now); break;
    default:        renderStatic(); break;
  }
  for (int t = 0; t < nPixels; t++)
    if (!hold[t]) pixels[t].show();
}

}  // namespace anim
