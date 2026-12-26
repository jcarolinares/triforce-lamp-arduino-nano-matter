/*
   Turns one push button into several commands:
   - 1, 2 or 3 quick clicks
   - a hold of about a second
   - a long hold, with a warning phase that can still be cancelled by letting go
 */
#pragma once
#include <stdint.h>

#define DEBOUNCE_MS     30
#define CLICK_GAP_MS    400     // longest pause between the clicks of a double or triple click
#define HOLD_MS         800     // hold: next animation
#define WARNING_MS      3000    // keep holding: the unpair countdown starts
#define UNPAIR_MS       6000    // still holding: unpair

enum class ButtonEvent { None, Click, DoubleClick, TripleClick, Hold, Warning, Cancelled, Unpair };

class ButtonReader {
public:
  // Call often, with the button's current state. Returns each event once.
  ButtonEvent update(bool down, uint32_t now)
  {
    if (down != lastRaw) {
      lastRaw = down;
      rawChangedAt = now;
    }
    if (down != pressed && now - rawChangedAt >= DEBOUNCE_MS) {
      pressed = down;
      if (pressed) {
        pressedAt = now;
        stage = 0;
      } else if (stage == 0) {
        clicks++;
        releasedAt = now;
      } else {
        clicks = 0;
        if (stage == 2) return ButtonEvent::Cancelled;
      }
    }

    if (pressed) {
      uint32_t held = now - pressedAt;
      if (stage == 0 && held >= HOLD_MS)    { stage = 1; return ButtonEvent::Hold; }
      if (stage == 1 && held >= WARNING_MS) { stage = 2; return ButtonEvent::Warning; }
      if (stage == 2 && held >= UNPAIR_MS)  { stage = 3; return ButtonEvent::Unpair; }
      return ButtonEvent::None;
    }

    // Wait to see whether another click follows
    if (clicks > 0 && !down && now - releasedAt >= CLICK_GAP_MS) {
      int n = clicks;
      clicks = 0;
      if (n == 1) return ButtonEvent::Click;
      if (n == 2) return ButtonEvent::DoubleClick;
      if (n == 3) return ButtonEvent::TripleClick;
    }
    return ButtonEvent::None;
  }

  uint32_t heldFor(uint32_t now) const { return pressed ? now - pressedAt : 0; }

private:
  bool pressed = false;       // debounced state
  bool lastRaw = false;
  uint32_t rawChangedAt = 0;
  uint32_t pressedAt = 0;
  uint32_t releasedAt = 0;
  int clicks = 0;
  int stage = 0;              // 0 = click so far, 1 = hold, 2 = warning, 3 = unpaired
};
