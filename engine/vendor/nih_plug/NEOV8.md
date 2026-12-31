# nih_plug (NeoV8 copy)

A copy of the `nih_plug` and `nih_plug_derive` crates from nih-plug at commit
de421011f41a6d10fc8c7a6084e4f4dee0143683 (ISC licence, `LICENSE`). `Cargo.toml` drops the upstream workspace and
profile sections. Changes:

* `src/wrapper/standalone/backend/cpal.rs`: upstream only opens an output device that offers exactly the plugin's
  channel count. Multichannel interfaces (a Universal Audio Apollo on CoreAudio shows up as one 10-channel device)
  were refused and the app quit at start. This copy takes the closest configuration with at least that many
  channels, plays on the first ones and keeps the others silent.
* Same file: all MIDI events waiting in the queue are read in every block. Upstream reads one per block, so the
  notes of a chord came out one block apart. Blocks larger than the configured size are split up instead of
  ending in a panic.
