/*
   Triforce Lamp — Arduino Nano Matter edition

   Hardware:
   - Arduino Nano Matter on a Nano Connector Carrier
   - 3x Modulino Pixels on the Qwiic bus, one per Triforce triangle.
     Each Pixels needs its own I2C address (see README).

   Matter (Thread) endpoints, each one a colour light in your smart-home app:
   - "Triforce"         -> the whole lamp: on/off, colour and brightness of all three triangles
   - "Triforce Power"   -> top triangle   (Pixels at the highest I2C address, 0x41)
   - "Triforce Wisdom"  -> left triangle  (lowest address, 0x36)
   - "Triforce Courage" -> right triangle (middle address, 0x40)

   Animations, each one an on/off switch in your smart-home app (see animations.h):
   - "Triforce Breathing", "Carousel", "Chase", "Comets", "Spin", "Sparkles",
     "Fill", "Lightning", "Fire", "Lost Woods" and "Sunrise"
   One animation runs at a time. Switching it off brings back the normal colours.

   Serial monitor (115200 baud):
   - '1'..'9', 'a', 'b' -> start an animation, '0' -> stop it

   On-board button (works without Matter):
   - 1 click   -> lamp on / off
   - 2 clicks  -> next colour: gold, red, orange, green, purple, white
   - 3 clicks  -> next brightness: high, medium, low
   - hold 1 s  -> next animation (after the last one: plain colour)
   - hold 6 s  -> unpair from Matter and reboot. From 3 s on, the triangles turn
                  red one by one as a warning; let go to cancel
 */
#include <Matter.h>
#include <MatterLightbulb.h>
#include <MatterOnOffPluginUnit.h>
#include <Arduino_Modulino.h>
#include "animations.h"
#include "button.h"

#define NUM_TRIANGLES     3
#define LEDS_PER_PIXELS   8
#define PIXELS_PINSTRAP   0x6C           // value a Modulino Pixels answers with on a 1-byte read

static const char* TRIANGLE_NAMES[NUM_TRIANGLES] = { "Triforce Power", "Triforce Wisdom", "Triforce Courage" };

// Colours and brightness levels the on-board button steps through. The lamp
// starts with the first of each. Triforce gold is the UNO Q app's (255, 170, 0).
// No blue: the shell is printed in yellow plastic, which blocks blue light.
struct ButtonColour { const char* name; uint16_t hue; uint8_t sat; };   // hue 0-360, sat 0-254
static const ButtonColour BUTTON_COLOURS[] = {
  { "Triforce gold", 40, 254 }, { "red", 0, 254 },      { "orange", 20, 254 },
  { "green", 120, 254 },        { "purple", 280, 254 }, { "white", 0, 0 }
};
static const int NUM_BUTTON_COLOURS = sizeof(BUTTON_COLOURS) / sizeof(BUTTON_COLOURS[0]);
static const uint8_t BUTTON_LEVELS[] = { 254, 102, 30 };   // 100 %, 40 %, 12 %

MatterColorLightbulb lamp;                       // whole lamp
MatterColorLightbulb triangles[NUM_TRIANGLES];   // one per triangle
MatterOnOffPluginUnit animationSwitches[MODE_COUNT];   // one per animation

int activeAnimation = STATIC;

// Where each triangle's Pixels comes when sorted by I2C address (0 = lowest):
// top is the highest address, bottom left the lowest, bottom right the middle one
static const int ADDRESS_RANK[NUM_TRIANGLES] = { 2, 0, 1 };

ModulinoPixels pixels[NUM_TRIANGLES];   // 0 = top, 1 = bottom left, 2 = bottom right
int nPixels = 0;

// Last state seen on each endpoint, to detect changes coming from Matter
struct BulbState {
  bool on;
  uint8_t hue;
  uint8_t sat;
  uint8_t bri;
  bool identify;
};
BulbState lampLast;
BulbState triLast[NUM_TRIANGLES];

bool unpairWarning = false;   // the button is being held to unpair: triangles show the countdown


// ---------------------------------------------------------------------------
// Modulino Pixels
// ---------------------------------------------------------------------------

// Finds every Modulino Pixels on the bus (any address) and assigns each one to
// its triangle, using ADDRESS_RANK
void discoverPixels()
{
  nPixels = 0;
  auto* wire = Module::getWire();
  if (!wire) return;
  uint8_t found[NUM_TRIANGLES];
  int nFound = 0;
  for (uint8_t addr = 0x08; addr < 0x78 && nFound < NUM_TRIANGLES; addr++) {
    wire->beginTransmission(addr);
    if (wire->endTransmission() != 0) continue;
    if (wire->requestFrom(addr, (uint8_t)1) != 1) continue;
    if (wire->read() != PIXELS_PINSTRAP) continue;
    found[nFound++] = addr;
  }
  for (int i = 0; i < nFound; i++) {
    // With a Pixels missing the ranks don't apply, so just use address order
    uint8_t addr = found[nFound == NUM_TRIANGLES ? ADDRESS_RANK[i] : i];
    pixels[nPixels] = ModulinoPixels(addr);
    if (pixels[nPixels].begin()) {
      Serial.printf("Pixels #%d (%s) found at 0x%02X\n", nPixels, TRIANGLE_NAMES[nPixels], addr);
      nPixels++;
    }
  }
  if (nPixels < NUM_TRIANGLES) {
    Serial.printf("Warning: only %d of %d Modulino Pixels found. Do they all have different addresses?\n",
                  nPixels, NUM_TRIANGLES);
  }
}

// brightness: 0-100 %
void fillTriangle(int idx, uint8_t r, uint8_t g, uint8_t b, uint8_t brightness)
{
  if (idx < 0 || idx >= nPixels) return;
  ModulinoColor color(r, g, b);
  for (int i = 0; i < LEDS_PER_PIXELS; i++) {
    pixels[idx].set(i, color, brightness);
  }
  pixels[idx].show();
}

// Brightness in %, never below the lowest step that still lights the LEDs
uint8_t visibleBrightness(MatterColorLightbulb& t)
{
  uint8_t pct = t.get_brightness_percent();
  return (pct > 0 && pct < 4) ? 4 : pct;
}

// Draws a triangle from its Matter endpoint state
void renderTriangle(int idx)
{
  if (unpairWarning) return;
  MatterColorLightbulb& t = triangles[idx];

  // Identify (e.g. "identify" in the Home app): blink white
  if (t.get_identify_in_progress()) {
    bool phase = (millis() / 400) % 2;
    fillTriangle(idx, 255, 255, 255, phase ? 100 : 0);
    return;
  }

  // A running animation draws its own frames
  if (activeAnimation != STATIC) return;

  if (!t.get_onoff()) {
    fillTriangle(idx, 0, 0, 0, 0);
    return;
  }

  // Full-value colour; brightness goes through the Pixels' own 5-bit dimmer,
  // so dim colours keep their hue
  uint8_t r, g, b;
  t.get_rgb_raw(&r, &g, &b);
  fillTriangle(idx, r, g, b, visibleBrightness(t));
}

// ---------------------------------------------------------------------------
// Animations
// ---------------------------------------------------------------------------

// Starts an animation (or stops it, with STATIC) and updates the Matter switches to match
void setAnimation(int animation)
{
  activeAnimation = animation;
  anim::start(animation);
  for (int i = 0; i < MODE_COUNT; i++) {
    bool on = (i == animation);
    if (animationSwitches[i].get_onoff() != on) animationSwitches[i].set_onoff(on);
  }
  Serial.printf("Animation: %s\n", animation == STATIC ? "none" : ANIMATION_NAMES[animation]);

  if (animation == STATIC) {
    for (int i = 0; i < NUM_TRIANGLES; i++) renderTriangle(i);
    return;
  }

  // Starting an animation while the lamp is off also switches the lamp on
  bool anyOn = false;
  for (int i = 0; i < NUM_TRIANGLES; i++) anyOn |= triangles[i].get_onoff();
  if (!anyOn) {
    for (int i = 0; i < NUM_TRIANGLES; i++) triangles[i].set_onoff(true);
    lamp.set_onoff(true);
    lampLast.on = true;
  }
}

// Draws the next frame of the running animation
void drawAnimation()
{
  static uint32_t lastFrame = 0;
  if (activeAnimation == STATIC || lampLast.identify || unpairWarning) return;
  uint32_t frameMs = activeAnimation == FIRE ? FIRE_FRAME_MS : FRAME_MS;
  if (millis() - lastFrame < frameMs) return;
  lastFrame = millis();

  for (int i = 0; i < NUM_TRIANGLES; i++) {
    uint8_t r, g, b;
    triangles[i].get_rgb_raw(&r, &g, &b);
    anim::base[i] = { r, g, b };
    anim::baseBright[i] = triangles[i].get_onoff() ? visibleBrightness(triangles[i]) : 0;
    anim::hold[i] = triangles[i].get_identify_in_progress();   // blinking white
  }
  anim::renderFrame();
}

// Follows the animation switches in the Matter app
void handleAnimations()
{
  int requested = STATIC;
  for (int i = 0; i < MODE_COUNT; i++) {
    if (i != activeAnimation && animationSwitches[i].get_onoff()) requested = i;
  }
  if (requested != STATIC) {
    setAnimation(requested);
  } else if (activeAnimation != STATIC && !animationSwitches[activeAnimation].get_onoff()) {
    setAnimation(STATIC);
  }
  drawAnimation();
}

void handleSerial()
{
  while (Serial.available()) {
    int c = Serial.read();
    if (c == '0') setAnimation(STATIC);
    else if (c >= '1' && c <= '9') setAnimation(c - '1');
    else if (c == 'a' || c == 'b') setAnimation(c - 'a' + 9);
  }
}

// ---------------------------------------------------------------------------
// Matter state tracking
// ---------------------------------------------------------------------------

BulbState readState(MatterColorLightbulb& bulb)
{
  return { bulb.get_onoff(), bulb.get_hue(), bulb.get_saturation(), bulb.get_brightness(),
           bulb.get_identify_in_progress() };
}

// Changes made to the whole-lamp endpoint are copied to the three triangles.
// Only what changed is copied, so dimming the lamp keeps each triangle's colour.
void handleLamp()
{
  BulbState now = readState(lamp);

  if (now.on != lampLast.on) {
    Serial.printf("Lamp %s\n", now.on ? "ON" : "OFF");
    for (int i = 0; i < NUM_TRIANGLES; i++) triangles[i].set_onoff(now.on);
  }
  if (now.hue != lampLast.hue || now.sat != lampLast.sat) {
    Serial.printf("Lamp colour hue %u sat %u\n", now.hue, now.sat);
    for (int i = 0; i < NUM_TRIANGLES; i++) {
      triangles[i].set_hue(now.hue);
      triangles[i].set_saturation(now.sat);
    }
  }
  if (now.bri != lampLast.bri) {
    Serial.printf("Lamp brightness %u%%\n", lamp.get_brightness_percent());
    for (int i = 0; i < NUM_TRIANGLES; i++) triangles[i].set_brightness(now.bri);
  }
  // Identify on the whole lamp: blink every triangle, then restore them
  bool identifyEnded = lampLast.identify && !now.identify;
  lampLast = now;
  if (identifyEnded) {
    for (int i = 0; i < nPixels; i++) renderTriangle(i);
  }
  if (now.identify) {
    bool phase = (millis() / 400) % 2;
    for (int i = 0; i < nPixels; i++) fillTriangle(i, 255, 255, 255, phase ? 100 : 0);
  }
}

void handleTriangles()
{
  bool anyOn = false;
  bool newColour = false;
  for (int i = 0; i < NUM_TRIANGLES; i++) {
    BulbState now = readState(triangles[i]);
    bool changed = memcmp(&now, &triLast[i], sizeof(BulbState)) != 0;
    if (changed || now.identify) {
      if (changed) {
        Serial.printf("%s: %s hue %u sat %u bri %u%%\n", TRIANGLE_NAMES[i], now.on ? "ON" : "OFF",
                      now.hue, now.sat, triangles[i].get_brightness_percent());
      }
      newColour |= now.hue != triLast[i].hue || now.sat != triLast[i].sat;
      if (!lampLast.identify) renderTriangle(i);
      triLast[i] = now;
    }
    anyOn |= now.on;
  }

  // Keep the whole-lamp endpoint "on" while any triangle is on, without
  // copying that back to the triangles
  if (lamp.get_onoff() != anyOn) {
    lamp.set_onoff(anyOn);
    lampLast.on = anyOn;
  }

  // Switching the lamp off ends the running animation. So does picking a colour
  // if the animation has its own colours; the others carry on in the new colour.
  if (activeAnimation != STATIC && (!anyOn || (newColour && anim::hasOwnColours(activeAnimation)))) {
    setAnimation(STATIC);
  }
}

// ---------------------------------------------------------------------------
// On-board button
// ---------------------------------------------------------------------------

bool buttonDown()
{
  return digitalRead(BTN_BUILTIN) == LOW;
}

void switchOnIfOff()
{
  if (!lamp.get_onoff()) lamp.set_onoff(true);   // copied to the triangles by handleLamp()
}

// Switches the lamp on or off. Switching it back on resumes the animation that
// was running when the button switched it off.
void buttonToggle()
{
  static int resumeAnimation = STATIC;
  if (lamp.get_onoff()) {
    resumeAnimation = activeAnimation;
    lamp.set_onoff(false);
  } else if (resumeAnimation != STATIC) {
    setAnimation(resumeAnimation);   // also switches the lamp on
    resumeAnimation = STATIC;
  } else {
    lamp.set_onoff(true);
  }
}

// Next colour in the list, or gold if the lamp shows a colour picked in an app
void buttonNextColour()
{
  int next = 0;
  for (int i = 0; i < NUM_BUTTON_COLOURS; i++) {
    const ButtonColour& c = BUTTON_COLOURS[i];
    bool same = lamp.get_saturation() == c.sat &&
                (c.sat == 0 || lamp.get_hue() == map(c.hue, 0, 360, 0, 254));
    if (same) next = (i + 1) % NUM_BUTTON_COLOURS;
  }
  const ButtonColour& c = BUTTON_COLOURS[next];
  Serial.printf("Button: colour %s\n", c.name);
  lamp.set_true_hue(c.hue);
  lamp.set_saturation(c.sat);
  for (int i = 0; i < NUM_TRIANGLES; i++) {   // also triangles given their own colour in an app
    triangles[i].set_true_hue(c.hue);
    triangles[i].set_saturation(c.sat);
  }
  switchOnIfOff();
}

// Next lower brightness level, then back to the highest
void buttonNextBrightness()
{
  uint8_t next = BUTTON_LEVELS[0];
  for (uint8_t level : BUTTON_LEVELS) {
    if (level < lamp.get_brightness()) {
      next = level;
      break;
    }
  }
  Serial.printf("Button: brightness %u%%\n", (next * 100 + 127) / 254);
  lamp.set_brightness(next);
  for (int i = 0; i < NUM_TRIANGLES; i++) triangles[i].set_brightness(next);
  switchOnIfOff();
}

// Next animation; after the last one, back to the plain colour
void buttonNextAnimation()
{
  int next = activeAnimation + 1;
  setAnimation(next < MODE_COUNT ? next : STATIC);
}

// Unpair countdown: one more triangle turns red every second
void drawUnpairWarning(uint32_t heldMs)
{
  int lit = 1 + (heldMs - WARNING_MS) / 1000;
  for (int n = 0; n < NUM_TRIANGLES; n++) {
    fillTriangle(anim::RING[n], 255, 0, 0, n < lit ? 50 : 0);
  }
}

void handleButton()
{
  static ButtonReader button;
  uint32_t now = millis();

  switch (button.update(buttonDown(), now)) {
    case ButtonEvent::Click:       buttonToggle(); break;
    case ButtonEvent::DoubleClick: buttonNextColour(); break;
    case ButtonEvent::TripleClick: buttonNextBrightness(); break;
    case ButtonEvent::Hold:        buttonNextAnimation(); break;
    case ButtonEvent::Warning:
      Serial.println("Button: keep holding to unpair, let go to cancel");
      unpairWarning = true;
      break;
    case ButtonEvent::Cancelled:
      Serial.println("Button: unpair cancelled");
      unpairWarning = false;
      for (int i = 0; i < NUM_TRIANGLES; i++) renderTriangle(i);
      break;
    case ButtonEvent::Unpair:
      Serial.println("Unpairing...");
      Matter.decommission();   // erases Matter data and reboots
      break;
    case ButtonEvent::None: break;
  }

  static uint32_t lastDrawn = 0;
  if (unpairWarning && now - lastDrawn >= 100) {
    lastDrawn = now;
    drawUnpairWarning(button.heldFor(now));
  }
}

// ---------------------------------------------------------------------------

void setup()
{
  Serial.begin(115200);
  delay(500);
  Serial.println("Triforce Lamp - Nano Matter");

  pinMode(BTN_BUILTIN, INPUT_PULLUP);
  pinMode(LED_BUILTIN, OUTPUT);
  digitalWrite(LED_BUILTIN, LED_BUILTIN_INACTIVE);

  Modulino.begin();
  // A Pixels can miss the first scan if the board was reset while sending it a
  // frame, so try for up to about 3 s until all of them answer
  discoverPixels();
  for (int i = 0; i < 10 && nPixels < NUM_TRIANGLES; i++) {
    delay(300);
    discoverPixels();
  }

  Matter.begin();

  // Names must be set after begin(): the endpoint only exists from then on.
  // Each endpoint gets its own name, product name and serial number so hubs
  // like Home Assistant list them as separate, clearly named devices.
  String uid = getDeviceUniqueIdStr();

  lamp.begin();
  lamp.set_device_name("Triforce");
  lamp.set_vendor_name("Arduino");
  lamp.set_product_name("Triforce");
  lamp.set_serial_number((uid + "-all").c_str());

  for (int i = 0; i < NUM_TRIANGLES; i++) {
    triangles[i].begin();
    triangles[i].set_device_name(TRIANGLE_NAMES[i]);
    triangles[i].set_vendor_name("Arduino");
    triangles[i].set_product_name(TRIANGLE_NAMES[i]);
    triangles[i].set_serial_number((uid + "-" + String(i)).c_str());
  }

  // Added after the lights, so the lights keep their Matter endpoint numbers
  for (int i = 0; i < MODE_COUNT; i++) {
    if (!animationSwitches[i].begin()) {
      Serial.printf("Could not create the %s switch\n", ANIMATION_NAMES[i]);
      continue;
    }
    animationSwitches[i].set_device_name(ANIMATION_NAMES[i]);
    animationSwitches[i].set_vendor_name("Arduino");
    animationSwitches[i].set_product_name(ANIMATION_NAMES[i]);
    animationSwitches[i].set_serial_number((uid + "-anim" + String(i)).c_str());
  }

  // The Matter library stores no colour, so the lamp starts in Triforce gold, fully on
  if (lamp.get_hue() == 0 && lamp.get_saturation() == 0) {
    lamp.set_true_hue(BUTTON_COLOURS[0].hue);
    lamp.set_saturation(BUTTON_COLOURS[0].sat);
    lamp.set_brightness(BUTTON_LEVELS[0]);
    lamp.set_onoff(true);
    for (int i = 0; i < NUM_TRIANGLES; i++) {
      triangles[i].set_true_hue(BUTTON_COLOURS[0].hue);
      triangles[i].set_saturation(BUTTON_COLOURS[0].sat);
      triangles[i].set_brightness(BUTTON_LEVELS[0]);
      triangles[i].set_onoff(true);
    }
  }

  // Light up right away, before Matter is even connected
  lampLast = readState(lamp);
  for (int i = 0; i < NUM_TRIANGLES; i++) {
    triLast[i] = readState(triangles[i]);
    renderTriangle(i);
  }

  if (!Matter.isDeviceCommissioned()) {
    Serial.println("Matter device is not commissioned");
    Serial.println("Commission it to your Matter hub with the manual pairing code or QR code");
    Serial.printf("Manual pairing code: %s\n", Matter.getManualPairingCode().c_str());
    Serial.printf("QR code URL: %s\n", Matter.getOnboardingQRCodeUrl().c_str());
  }
}

void loop()
{
  // Status LED: on while not yet connected to Thread
  static bool wasConnected = false;
  bool connected = Matter.isDeviceCommissioned() && Matter.isDeviceThreadConnected();
  if (connected != wasConnected) {
    wasConnected = connected;
    digitalWrite(LED_BUILTIN, connected ? LED_BUILTIN_INACTIVE : LED_BUILTIN_ACTIVE);
    Serial.println(connected ? "Connected to Thread network" : "Waiting for Thread network...");
  }

  handleButton();
  handleLamp();
  handleTriangles();
  handleSerial();
  handleAnimations();
  delay(2);
}
