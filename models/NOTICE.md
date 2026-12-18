`stop.json` and `stop.tflite`: the "Stop" wake word model (beta 20241017.5) from
[microWakeWord](https://github.com/kahrendt/microWakeWord) by Kevin Ahrendt,
Apache License 2.0 (`LICENSE-microWakeWord`).

`hangup_nabu` (`.json` and `.tflite`): the "hangup nabu" wake word model (phrase "hang up
nabu"), trained with [microwakeword-trainer](https://github.com/rgitha/microwakeword-trainer)
(MIT License) on microWakeWord (Apache License 2.0), commit 39e8c17, run 46319886807;
probability cutoff set to 0.78 (no false accepts in its test). The audio datasets used in
training have mixed licences: the model is for non-commercial, personal use.

`answer_nabu` (`.json` and `.tflite`): the "answer nabu" wake word model, trained with
[microwakeword-trainer](https://github.com/rgitha/microwakeword-trainer) (MIT License) on
microWakeWord (Apache License 2.0), commit 15423cd, run 50300066664; probability cutoff
0.88 (0.375 false accepts per hour in its test). The audio datasets used in training have
mixed licences: the model is for non-commercial, personal use.
