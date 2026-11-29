`stop.json` and `stop.tflite`: the "Stop" wake word model (beta 20241017.5) from
[microWakeWord](https://github.com/kahrendt/microWakeWord) by Kevin Ahrendt,
Apache License 2.0 (`LICENSE-microWakeWord`).

`hangup_nabu` (`.json` and `.tflite`): the "hangup nabu" wake word model (phrase "hang up
nabu"), trained with [microwakeword-trainer](https://github.com/rgitha/microwakeword-trainer)
(MIT License) on microWakeWord (Apache License 2.0), commit 39e8c17, run 46319886807;
probability cutoff set to 0.78 (no false accepts in its test). The audio datasets used in
training have mixed licences: the model is for non-commercial, personal use.

`nabu_hangup` and `ok_nabu_hangup` (`.json` and `.tflite`): the "nabu hangup" and "ok nabu
hangup" wake word models (V9) from
[Tater-Wake-Words](https://github.com/TaterTotterson/Tater-Wake-Words) by Tater
Totterson, commit af4f03b7075d090d72a66fff4c60712e23a192bb, MIT License
(`LICENSE-TaterWakeWords`). The `.json` files are the upstream `.esphome.json`
manifests, renamed. (The Tater "hangup nabu" model was here until fw 2026.11.30.1.)
