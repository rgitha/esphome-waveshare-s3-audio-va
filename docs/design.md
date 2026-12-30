# Design notes

ESPHome Home Assistant voice satellite for the Waveshare ESP32-S3-AUDIO-Board.

| File | What |
|---|---|
| `package/va.yaml` | The firmware package: everything but a device's names and secrets |
| `examples/` | A device's YAML, and test YAMLs that fetch on every compile |
| `esphome-va-1.yaml` | A copy of `examples/esphome-va.yaml` under the old file name, so older links keep working |
| `releases.json` | The first supported ESPHome release, the patch sets and the fork sets |
| `scripts/`, `tests/` | The release workflow's scripts and their unit tests |
| `sounds/` | Chimes made by `make_chimes.py`, and Voice PE sounds |
| `models/` | The "Stop", "answer nabu" and "hangup nabu" wake word models |
| `components/voice_assistant/` | ESPHome's voice_assistant with the wake-word pre-roll and STT stream selection |
| `components/micro_wake_word/` | ESPHome's micro_wake_word allowing several instances (wake word on each BSS stream), with per-task esp-nn scratch buffers |
| `components/usb_audio/` | The board as a USB audio device (speaker and microphone for a PC) |
| `home-assistant/` | The Home Assistant automation for the intercom |
| `patches/` | The changes in both copies as patches against ESPHome (`BASE`), and `regen.sh` |

A device's YAML needs ESPHome 2026.12.0 or later and a `secrets.yaml` with `wifi_ssid`,
`wifi_password` and `api_key_esp32_audio_board` (ignored by git). Tunables are
at the top of the package's `substitutions`, and a device's YAML can override them.
Devices get the package and the patched components from the `release` branch (see
Releases below); the sounds and the stop model come from this repository at `repo_ref`.
To compile straight from a branch, use `examples/test/esphome-va-branch.yaml`.

**Patches.** `patches/<component>.patch` holds our changes to each copy against the
ESPHome version in `patches/BASE`. After changing a copy, run `patches/regen.sh diff`
and commit the patch with it. To move to a newer ESPHome, `patches/regen.sh apply
<version>` merges our changes onto that release (three-way; conflicts are left as
markers and listed); build and test, then set `BASE` to that version and run `diff`.
The release workflow applies the patches to each ESPHome release it builds for, so
regen is only needed when a patch no longer applies (the workflow raises an issue).
A part that upstream has taken over shows up as a conflict or an empty change: drop
it from the copy. Needs bash and git.

## Design notes

**Audio path.** [esphome-audio-stack](https://github.com/rgitha/esphome-audio-stack)
(fork of n-IA-hane/esphome-audio-stack) runs the ES7210 mics and
the ES8311 codec as 48 kHz 4-slot TDM: slot 0 right mic, 2 left mic, 1 speaker
reference. Espressif's AFE (type `sr`, `low_cost`, AGC off) does echo
cancellation and dual-mic separation (BSS). Its output (the unseparated,
echo-cancelled stream) is the default voice assistant mic; the two separated
streams (raw 0, raw 1) are exposed as microphones too. Type `sr` rather than
`fd`: `fd`'s nonlinear processing lowered STT accuracy. `afe_mic_num: "1"` builds a
single-mic front end for comparison tests.

Diagram of all audio paths: [audio.md](audio.md).

**Gain.** The "Mic" settings are for calls and USB audio; voice assist (wake words and
speech-to-text) has its own, and only "Mic Mute" covers both. ES7210 gain is fixed at
24 dB (`es7210_gain_db`). After the AFE the digital gain has two parts in HA. "Mic
Gain Voice Assist" (0 to 15 dB, default 15) is for the wake words and speech-to-text:
speech at arm's length to 2 m reaches about -27 dBFS. "Mic Gain" (18 to 36 dB, default
33) is for calls and USB audio, with peaks limited at -1 dBFS. With "Mic Gain AGC" on,
a slow leveller takes over, starting from that value: it lifts quiet talk (about 3
dB/s) and turns a raised voice down quickly (10 dB/s), towards speech at about -14
dBFS, anywhere from 18 to 36 dB. It holds its gain in pauses and while the speaker
plays (the other side of a call, replies, music), so it does not raise background
noise or echo. The diagnostic "Mic Gain Applied" (disabled by default) shows the gain
in use. "Mic Noise Suppression" (Off, Mild, Medium, Aggressive; Medium by default)
removes steady noise such as fans or hum from calls and USB audio, also under speech,
before the gain; it adds 10 ms of delay. Espressif's own AGC is not used: it did
little to lift quiet talk, and calls stuttered while it ran.

**Direction of arrival.** A test on branch `doa-probe` estimates the talker's
direction from the two mics (about ±5° ahead, 10-15° to the sides); left there, as 7
LEDs are too coarse to show it well.

**Wake words.** okay_nabu, hey_jarvis, hey_mycroft and kenobi, plus "stop" (cutoff 0.75; 0.50
false-triggered on residual TTS echo). One micro_wake_word instance on each
separated stream (raw 0 on core 0, raw 1 on core 1, 500 ms audio buffer); with a
talker or TV in the room, one of them usually keeps the voice when the
unseparated output does not. The two instances run their models at the same time:
by default esp-nn keeps its scratch buffers in globals, so micro_wake_word uses
esp-nn with `CONFIG_NN_PER_TASK_SCRATCH` (per-task scratch buffers, merged upstream
in espressif/esp-nn PR 83) and needs no inference lock; the build stops without it. Their
inference tasks run at priority 1 (upstream 3), level with the main loop, so they
leave room for the reply decoder. The Sendspin buffer is 600 KB (about 5 s of FLAC)
so its burst at stream start does not starve them. The first detection acts, and STT gets the stream
that fired, with that stream's pre-roll; continued conversation keeps the last
stream, a start without a wake word uses the output. Fixed test parameters (AFE mode,
echo filter length, AFE VAD, which instances run) are at the end of the
substitutions. "Stop" is on from the end of a command
until its reply has played, and while a timer rings. Saying it while a reply
is pending cancels the reply.

**Pre-roll.** micro_wake_word fires a few hundred ms after the wake word ends,
so a command said straight after it lost its first syllable. The patched
voice_assistant (`components/`, from ESPHome 2026.12.2) keeps the last second of
mic audio and, on a wake-word start, sends `wake_word_preroll` (150 ms) of it
ahead of the live audio. The log gives the level profile of that second per run.
Too long and STT hears the end of the wake word.

**Replies.** Replies play through the media player (`speaker_source`), which
also takes HTTP media and Sendspin. Music is ducked during a voice run. ESPHome
ends a run if playback has not started within 2 s; `on_end` waits for the real
end of playback, so LEDs, ducking and adaptive volume follow the audio.

**Adaptive volume.** [esphome-adaptive-volume](https://github.com/rgitha/esphome-adaptive-volume):
the HA volume slider is the level for a loud room; in a quieter room all sound
is turned down through the codec master volume, so the slider never moves.
Attenuation A = clamp(S − room noise − C, 0, max). S is the speaker-to-mic path
gain plus the analogue gain: during each reply the speaker reference (the ES8311
output looped back into the ES7210, −24 dB divider and a ~3 kHz low-pass on the
board) and mic 1 are compared per frequency (cross-spectrum), so S does not
depend on what is played or which TTS voice, and talking during a reply does not
bias it (median of the last 5, stored in flash). C is how far above the room
replies should be: the loudness constant (29 dB) plus the "Adaptive volume
trim" (−6..+6), for sound assumed 46 dB below full scale at the reference
(typical speech). Room noise is measured on the AFE output before any digital
gain. Switch "Adaptive volume reduction", sensor "Adaptive reduction level".
Diagnostics: Room noise and Echo reduction (enabled); Speaker path gain (and per
reply) disabled by default.

**Boost.** Music and PC audio over USB play louder than replies by the "Music boost"
(HA, −6..+6 dB in 3 dB steps, default +6). Replies, HA announcements, chimes and
timers play at the same level, with no boost. The boost is added in the audio stack's
output gain after the mixer (stack fork, `set_output_boost_db()`): total = media
player volume + adaptive reduction + boost, capped at 0 dBFS, so near full volume a
boost has less effect. Independent of adaptive volume.

**Intercom.** Calls between satellites, board to board, with
[esphome-voip-stack](https://github.com/n-IA-hane/esphome-voip-stack) (our fork
[rgitha/esphome-voip-stack](https://github.com/rgitha/esphome-voip-stack); SIP and RTP,
16 kHz). Paste `home-assistant/intercom-automation.yaml` into a Home Assistant
automation (its header explains the setup), then say "Okay Nabu, call VA2" (also
"ring", "phone"; the names come from the device names, more in the "Intercom names"
helper). The called board rings; it answers with "Answer Nabu", or at once with
"Intercom auto answer" (on by default), and "Stop" declines. While it rings only
"Answer Nabu" and "Stop" listen. "Hang up nabu" or Key2
ends a call. During a call there is no assistant: announcements wait (up to 3), a
finished timer rings after the call, music pauses, and only "hang up nabu" listens.
A call that does not connect or is lost is announced by Home Assistant.

**USB audio.** The USB-C port makes the board a USB speaker and microphone for a PC
(USB Audio Class 1.0, no driver). PC sound plays through the board's speaker with the
same echo cancellation as replies and music, following the PC's volume and mute; the
PC gets the board's echo-cancelled microphone. During an intercom call the PC sound is
20 dB quieter while the call is placed or rings and silent once connected, and the PC's
microphone gets silence. The port is no longer a serial
console: logs and updates go over Wi-Fi (to recover a board, hold BOOT while plugging
it in).

**Sendspin.** Synchronized multi-room audio as on Voice PE. The ES8311 output
delay is unknown, so the Sendspin static delay is adjustable from the server.

**LEDs** (7, index 0 almost opposite the USB port, then anticlockwise seen
from the speaker side):

Blue or violet means the microphone is streaming to HA; nothing else uses blue.

| State | Ring |
|---|---|
| Idle | Pilot LED dim white; dim amber when the mic is muted |
| Woken / HA hears your voice | Steady blue / violet pulse |
| Thinking | Warm white comet spinning clockwise: full head, tail fading round the ring |
| Reply coming / replying | Warm white slow pulse / faster pulse |
| Timer running / ringing | White countdown / white pulse |
| Volume change | White, number of LEDs = volume level |
| Mute / unmute | Amber flash / white flash |
| Error, not ready, HA disconnected | Steady red |
| Booting | Rainbow |
| Firmware update | Green: dim ring, bright fill growing clockwise; red on failure |

States flow into each other with clockwise motion (fills, the spin, emptying into
the pilot) and colour blends in linear light; `led_transition_ms` sets the pace.
Night mode caps the LED brightness only.

**Pinned sources.** All external code and files are pinned to commits or published
versions: the audio stack fork, adaptive volume and the voip stack fork by commit
(the newest fork set in `releases.json`, which `package/va.yaml` must match),
sounds and the stop, answer nabu and hangup nabu models from this repository at
`repo_ref`, kenobi from a commit of formatBCE/Respeaker-Lite-ESPHome-integration, the
other wake word models from a commit of esphome/micro-wake-word-models. ESP-IDF is
not pinned: each ESPHome release builds with the ESP-IDF version it recommends.
esp-nn comes from espressif/esp-nn master by commit (the merge of PR 83, until a
release includes it), and micro_wake_word turns `CONFIG_NN_PER_TASK_SCRATCH` on. Its
`__init__.py` adds an `overrides` entry to the generated `src/idf_component.yml` so
that esp-tflite-micro gets the same esp-nn. The release workflow checks both on every
build.

**Releases.** A device's YAML ([examples/esphome-va.yaml](../examples/esphome-va.yaml))
holds only its names, secrets and a package line that points at `va.yaml` on the
`release` branch. The release workflow ([sync.yml](../.github/workflows/sync.yml))
builds that branch from the latest `v*` tag, daily and on every new tag. For each
ESPHome release range (a section) it takes voice_assistant and micro_wake_word from
that ESPHome release with `patches/` applied, and the forks from that range's fork set
in `releases.json`. Files that differ between sections are combined: C and C++ files
get one block per section behind `ESPHOME_VERSION_CODE`, and Python files run the
section's copy. Each new ESPHome release is compiled against the candidate branch
first. One that builds moves its section up, and one that fails goes on the
known-broken list with an issue, and the firmware then refuses it with a clear
message. A push to main is tested the same way, but publishes nothing.
`release.json` on that branch holds the state. To make a release, tag main
(`vX.Y.Z`); the workflow sets `fw_version` and `repo_ref` from the tag. For a new ESPHome release that breaks the
patches, add `patches/<set>/` and a `patch_sets` entry in `releases.json`; for new
fork commits, a `fork_sets` entry. Local commands are in the scripts' headers, and
`python -m pytest tests` runs the unit tests.

**Battery.** Read on GPIO6, which needs a hardware change: R78 bridged from pad
1 to pad 3, so the R2/R11 divider reaches GPIO6 (the camera keeps GPIO1).
Reported every 5 min as the median of 10 readings.

## License

MIT, except the C++ files of `components/voice_assistant` and
`components/micro_wake_word`: they are copies of ESPHome's components with local
changes and stay under GPLv3, as in ESPHome. See [LICENSE](../LICENSE).
