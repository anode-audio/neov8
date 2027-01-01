# egui-baseview (NeoV8 copy)

A copy of egui-baseview at commit ec70c3fe6b2f070dcacbc22924431edbe24bd1c0 (MIT licence, `LICENSE`), the
version nih-plug's `nih_plug_egui` uses. Changes, in `src/window.rs`
unless noted:

* `on_frame`, `IdleCheck`: upstream runs a full egui pass on every screen refresh (about 60 per second) even when
  it does not repaint. When the application stores an `IdleCheck` in the egui context (temp data under
  `idle_check_id()`), a frame with no input, no due or requested repaint and no change reported by the check skips
  the pass. The NeoV8 panel (`crates/v8-plugin/src/editor.rs`) checks a hash of its displays, LEDs and parameters.
* `DesignWidth`: an application that stores the width it lays its interface out for gets the whole interface scaled
  to the window, sharp at any size: the zoom is part of the pixel density egui sees, and pointer positions are
  converted. `WindowScale` tells the two parts apart.
* `ViewportInfo::monitor_size` holds the usable size of the screen in window points (macOS only).
* Modifiers: pointer events took Ctrl for the command key on macOS too, and so cancelled a held Cmd. They and key
  events now take the whole state from the event.
* `src/translate.rs`: the keys `+`, `-` and `=`.
