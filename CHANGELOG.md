# Changelog

Firmware versions (`fw_version`, year.month.day.build), newest first.

## 2026.12.3

- **.1** voip_stack fork at 87ad439: its microphone callback uses ESPHome 2026.11's
  interface (taken from n-IA-hane's dev branch), so the build has no deprecation warning
  and keeps working after ESPHome 2027.5.0. No change in behaviour.

## 2026.12.2

- **.6** (TEST, branch esphome-2026.11) Built with ESPHome 2026.11 (needed from now
  on: update the ESPHome add-on first). voice_assistant and micro_wake_word copies moved
  to 2026.11.2: a slow TTS start no longer ends the run (`tts_playback_start_timeout`,
  15 s); the mic stays shut while the device's own reply is still playing, so continued
  conversation no longer records it; "stop" during mic shutdown cancels a queued reply.
  micro_wake_word's `ring_buffer_duration` is now upstream's (same name). Audio stack
  fork at dccef26 (2026.11 microphone API).
- **.5** voip_stack from our fork rgitha/esphome-voip-stack, same commit (7722bcf,
  v2026.11.0): no change in behaviour, the build no longer depends on the original
  repository.
- **.4** "Mic Noise Suppression" defaults to Medium (was Off); a level set in HA is kept
  across restarts.
- **.3** (TEST, branch mic-agc) Announcement boost removed: no "Announcement boost"
  setting and no urgent_announcement action; HA announcements play at the reply level.
  Only the music boost remains (music, PC audio).
  "Gain Factor Ch0" / "Gain Factor Ch1" removed (single-mic leftovers: gain on one wake
  word instance / on button-started speech-to-text only); "Mic Gain Voice Assist" is
  the one gain for voice assist.
- **.2** (TEST, branch mic-agc) Renamed: "Mic Gain Audio" -> "Mic Gain", "Mic Gain Audio
  AGC" -> "Mic Gain AGC", "Mic Gain Audio Applied" -> "Mic Gain Applied", "Mic Noise
  Suppression Audio" -> "Mic Noise Suppression", "Mic Gain Assistant" -> "Mic Gain Voice
  Assist", "Microphone Mute" -> "Mic Mute" (each starts at its default after the
  update). "Mic" settings are for calls and USB audio; voice assist has its own ("Mic
  Gain Voice Assist"); "Mic Mute" covers both. USB audio: the "PC playback
  started/ended" log lines removed.
- **.1** (TEST, branch mic-agc) "Mic Noise Suppression Audio" (Off / Mild / Medium /
  Aggressive, off by default): ESP-SR's WebRTC noise suppressor on calls and USB audio,
  before the gain stage (10 ms extra delay while on; the RAM it takes is logged when it
  starts). Audio stack fork bcfb418: output_noise_suppression select.

## 2026.12.1

- **.1** (TEST, branch mic-agc) Mic gain in two parts: "Mic Gain Assistant" (was "Mic
  Gain (post-AFE trim)", 0-15 dB, wake words and speech-to-text) and "Mic Gain Audio"
  (18-36 dB, default 33, calls and USB audio; replaces the trim + gain_factor 8 for
  calls and 4 for USB, so USB is 6 dB louder by default). Peaks limited at -1 dBFS.
  "Mic Gain Audio AGC" (off by default): our own slow leveller over 18-36 dB, starting
  from "Mic Gain Audio"; "Mic Gain Audio Applied" diagnostic (disabled by default). Both gains
  start at their defaults after the update (renamed). Audio stack fork b7182c7: main output
  gain stage, AGC, switch and sensor; the unused "AGC gain" sensor of esp_afe removed.

## 2026.11.30

- **.5** USB audio: PC playback counts as ended only after 2 s of silence (was 0.5 s;
  short gaps between sounds flipped it every few seconds, re-running the music boost and
  adaptive volume's check), and its start/end lines are at debug level. Branches intercom
  and usb-audio merged into main with this version.
- **.4** (TEST, branch merge-test) PC audio over USB in a call: 20 dB down while placing
  or ringing, silent once connected (back after the call). Internal RAM with USB: the
  mixer's task stack in PSRAM (the mixer runs all the time while a PC is connected: 4 KB),
  and at most 16 Wi-Fi receive buffers (was 32; a reply's download drained DMA-capable
  RAM to 112 bytes with USB connected).
- **.3** Branches intercom and usb-audio merged into main: the intercom (calls between
  satellites, Home Assistant automation in home-assistant/) and USB audio are in the
  production firmware. During a call (ringing included) PC audio over USB is 20 dB down
  and the PC's microphone gets silence; no music boost for PC audio in a call. The unused
  Tater wake word models are removed. "TEST" markers removed from the YAML.
- **.2** (TEST, branch intercom) The "RAM in call" log every 10 s is removed (calls now
  keep about 15 KB of DMA-capable RAM free); the RAM line at each call stage and the
  allocation-failure warning stay.
- **.1** (TEST, branch intercom) "hangup nabu" is our own model (trained with
  rgitha/microwakeword-trainer): 60 KB at stride 3, the size of "Okay Nabu" (Tater's was
  138 KB at stride 2, about 3x the CPU). Cutoff 0.78: no false accepts in its test
  (about 5 h of dinner-party audio), 14.5% missed on synthetic voices.

## 2026.11.29

- **.5** (TEST, branch intercom) AGC removed (switch "Mic AGC" gone): it levelled little
  (23-27 dB at any talking level) and the calls stuttered with core 0 near 90 %. The
  main output gets the Mic Gain trim (+15 dB) again; the call adds +18 dB (gain_factor
  8): 33 dB in all, 6 dB more than before the AGC test.
- **.4** (TEST, branch intercom) Diagnostic "AGC gain" removed (it showed 23-27 dB at
  any talking level: the AGC barely levels). README: note on the AGC.
- **.3** (TEST, branch intercom) AGC target 0 dBFS (was -6; also the limit of the fixed
  gain with the AGC off). Diagnostic "AGC gain": the gain the stage applies, to the
  nearest dB, every 2 s when it changes. "Intercom auto answer" is kept across restarts
  and on after a new flash (it started off). Audio stack fork 37f344d (AGC gain sensor).
- **.2** (TEST, branch intercom) The assistant started without a wake word (button, HA)
  listens on the unseparated stream before the AGC stage (raw channel 2, with the Mic
  Gain trim), like a wake word start: the AGC only affects the call (and USB).
- **.1** (TEST, branch intercom) AGC on the AFE main output (call; also USB and the
  assistant started without a wake word): switch "Mic AGC", on by default, up to 30 dB
  towards -6 dBFS; off = fixed +27 dB limited at -6 dBFS. The main output no longer gets
  the Mic Gain trim, which stays on the separated streams (wake words, commands).
  Adaptive volume measures room noise before the stage. The call uses the main output
  again (afe_call_mic removed: with call mode no command runs during a call); the call's
  +12 dB is now part of the fixed gain. Audio stack fork rgitha/esphome-audio-stack
  12edfb7 (post-AFE fixed gain, trim and room-noise capture before the stage).

## 2026.11.28

- **.1** (TEST, branch usb-audio) USB microphone +12 dB (gain_factor 4 on the USB stream
  only; the PC's level slider applies on top).
- **.1** (TEST, branch intercom) Call microphone +12 dB (gain_factor 4 on the call's
  stream only; wake words and the assistant unchanged).

## 2026.11.27

- **.4** (TEST, branch intercom) Wi-Fi send queue capped at 8 buffers (16): in a Wi-Fi
  stall (weak signal, roam scans) the waiting call packets can take at most ~6.6 KB of
  DMA-capable RAM; beyond that a packet is dropped.
- **.3** (TEST, branch intercom) Diagnostic "Wi-Fi signal" (dBm, every 60 s). "hangup
  nabu" only on the two separated-stream instances (the third does not run in a call),
  saving its copy in flash and PSRAM and part of the internal RAM.
- **.2** (TEST, branch intercom) In a connected call only "hangup nabu" listens, and it
  hangs up; Home Assistant's wake words ("Okay Nabu", ...) are suspended for the call
  (nothing saved to flash, so a restart mid-call brings them back). Models "hangup nabu",
  "nabu hangup", "ok nabu hangup" from Tater-Wake-Words (MIT) in models/.
- **.1** (TEST, branch intercom) The release of the announcement pipeline at call start
  (from 2026.11.26.8) stays; its two test RAM log lines are removed.

## 2026.11.26

- **.8** (TEST, branch intercom) At the start of a call the announcement playback
  pipeline is released (a media player stop), which otherwise stays allocated after a
  spoken reply (about 7.5 KB internal RAM, 260 KB PSRAM). RAM logged before and 1 s
  after.
- **.7** (TEST, branch intercom) A call by voice is dialled after the spoken reply
  ("Calling VA2.") has finished, instead of during it: the reply's download and
  playback no longer overlap the call setup, which ran the RAM low enough to lose a SIP
  message. Needs the updated intercom automation (action intercom_call).
- **.6** (TEST, branch intercom) Wi-Fi uses less DMA-capable internal RAM, which a call
  ran low: static receive buffers 10 → 6 (about 6.4 KB more free), receive aggregation
  window 16 → 6 to match, send queue capped at 16 buffers (32). Peak download speed is
  lower (OTA a little slower).
- **.5** (TEST, branch intercom) Calling out, only "Stop" cancels the call; "Okay
  Nabu" is ignored until the call connects (then it hangs up).
- **.4** (TEST, branch intercom) Call mode, from ringing or calling until the call
  is over: no voice assistant. A wake word answers a ringing call, cancels an outgoing
  one and hangs up a connected one ("Stop" still declines or cancels). Announcements
  from Home Assistant are held (up to 3, the oldest dropped) and a timer that finishes
  waits; one beep, then a beep every 10 s, and the pilot warm white (alternating with
  amber when muted). After the call: the timer rings until dismissed, then the held
  announcements play, then paused music resumes (music pauses for the call).
  Diagnostic: failed allocations show the function, RAM lines the DMA-capable RAM.
- **.3** (TEST, branch intercom) An unanswered call ends after 30 s on the caller
  (which tells the other side), and the called board stops ringing by itself after
  35 s; the ring stops at once when the caller cancels. "Hang up" / "end the call" with
  no call: "No ongoing call." During a voice command in a call the other side is
  silent from the wake word on (it already did not hear the command), and there is no
  wake sound in a call. The microphone mute now mutes the call too; in a call it shows
  as the pilot amber at the ring brightness. The other side muted shows as a slow cyan
  comet (sent through the intercom automation, event esphome.intercom_mute). Diagnostic:
  failed heap allocations are logged (size, internal or PSRAM), and the RAM lines show
  the lowest free internal RAM since boot.
- **.2** (TEST, branch intercom) A connected call that is lost (the other side silent
  for 15 s, e.g. switched off) is announced on both satellites: "Lost the call with
  VA2" (was "The call to Voice Assistant 2 Intercom didn't go through", on the caller
  only). The automation maps the other board's HA name back to its contact name.
- **.1** (TEST, branch intercom) Phonebook from Home Assistant: no contacts or IPs in
  the YAML. Each board reports contact|node|IP in a diagnostic "Intercom endpoint"
  entity and sends esphome.intercom_online when HA connects; the intercom automation
  then sends every board the list of the others (also at HA start). Names: contact from
  device_name (esphome-va-2 → VA2), extra spoken names in the optional text helper
  "Intercom names". Fixes: the ring stops at once when a call is declined or the caller
  hangs up; "Stop" cancels an outgoing call before it connects; call LEDs are cyan
  (ringing breathes, calling spins, in a call solid, with a bright flash on connect) so
  they no longer look like the assistant or OTA; while a voice command runs in a call,
  the other side does not hear it (call microphone muted).

## 2026.11.25

- **.5** (TEST, branch intercom) Resampler task stacks (announcement, media, call; 3 KB
  each while running) in PSRAM. Diagnostic: internal RAM logged at each call stage
  (ringing, calling, connected, every 10 s in a call, idle, idle + 10 s).
- **.4** (TEST, branch intercom) Intercom on top of .3 (urgent-only announcement boost:
  a failed-call message now plays at reply level). The intercom changes are now in
  esphome-va-1.yaml on the branch (the test file handed out is a copy with friendly
  "Voice Assistant 1 Intercom"). HA automation: flexible names ("VA2", "v-a two",
  "number 2", "2 v-a", aliases Alpha and Bravo) and a board no longer calls itself
  ("You're talking to VA1").
- **.3** Announcement boost only for urgent announcements: an HA announcement plays at
  the reply level unless the urgent_announcement action was called within 10 s before
  it; then it gets the "Announcement boost" (now 0..12 dB, default +12; was −6..+6 for
  every announcement, plus urgent_boost_db 6 for urgent ones; urgent_boost_db removed).
  Music boost unchanged.
- **.2** (TEST, branch intercom) A call that does not connect is explained on the
  calling satellite: the board sends esphome.intercom_call_failed (contact, reason) and
  the intercom automation announces it ("VA2 didn't answer", "is busy", "declined the
  call"). Home Assistant entities trimmed to Intercom state, last reason and destination
  (diagnostic) and the auto answer and do-not-disturb switches (configuration); the
  other VoIP entities are internal.
- **.1** (TEST, branch intercom) Intercom between the satellites with n-IA-hane's VoIP
  Stack (voip_stack v2026.11.0): SIP calls and 16 kHz PCM audio board to board, static
  contacts VA1 and VA2. Calls start and end by voice through Home Assistant
  (home-assistant/intercom-automation.yaml); a ringing call is answered with the wake word and
  declined with "Stop"; Key2 hangs up. Call audio on its own mixer input (ducked like
  music by replies, announcements and timers); music 20 dB down during a call. Green
  LEDs for calls. Auto answer and do-not-disturb switches. Adaptive volume treats a call
  as sound.

## 2026.11.23

- **.6** (TEST, branch usb-audio) PC clock measured from the USB frame number (one per PC
  millisecond) against the board's time, summed since the PC connected: lost packets no
  longer bias it, and playback starts and stops no longer restart it. Stats: lost
  packets, and a second line with the PC's volume and mute requests (and unsupported
  ones, with the last one's details) and the current speaker and microphone levels.
- **.5** (TEST, branch usb-audio) Microphone level and mute from the PC (-20..+12 dB,
  0 dB at start): Windows' slider is applied on the board instead of Windows' own steep
  software volume. PC clock estimate restarts after gaps in playback. Board -> PC clock
  following on the buffer's 1 s average (fewer, rarer fixes; the clicks). Adaptive
  volume: PC audio playing counts as sound (room estimate holds, a reply over it is not
  counted). (.4: production, branch main.)
- **.4** Decoder task stacks of the audio_file and audio_http media sources in PSRAM
  (internal RAM: on the USB test branch a reply failed to start without it). On-board
  clock chip (PCF85063) in use: it sets the device's time at boot, before Wi-Fi and Home
  Assistant are up, and is written from Home Assistant's time at every sync (time zone:
  still Home Assistant's, the build machine's as the default). Log cleanup: wake word
  comparison lines, the CPU per-task table and LED debug lines removed (CPU load sensors
  kept); stack fork rgitha-prod d71691d (one "Output gain" line) and adaptive_volume
  v0.4.5 faa22f4 (one line per reply, details at VERBOSE). (.1-.3: USB audio test
  builds, branch usb-audio.)
- **.3** (TEST, branch usb-audio) As .2, build fix: the device layer folder is now
  components/usb_audio/usb_uac1 (ESP-IDF could not resolve the component by name).
- **.2** (TEST, branch usb-audio) USB audio as UAC 1.0 (driver built in on Windows 7 and
  later, Linux, macOS): Espressif's usb_device_uac (UAC 2.0 only) replaced by our own
  device layer on espressif/tinyusb 0.21.0~6 (components/usb_audio/usb_uac1). One USB task
  (stack in PSRAM, priority 18) reads TinyUSB's 8 ms FIFOs, instead of a 1 ms buffer
  overwritten when a task is late. PC clock followed by dropping or repeating one frame
  now and then (both directions). Board follows the PC volume slider (-40..0 dB) and
  mute. Logs connect, disconnect, stream open/close and PC volume.
- **.1** (TEST, branch usb-audio) Decoder task stacks of the audio_file and audio_http
  media sources in PSRAM (the TTS reply failed to start: out of internal RAM). USB input
  ducked with the media input (voice commands, announcements, timer ringing). USB audio
  tasks at priority 15 (was 5).

## 2026.11.22

- **.2** (TEST, branch usb-audio) As .1, with the component log cleanups: stack fork
  rgitha-prod d71691d (one "Output gain" line) and adaptive_volume v0.4.5 faa22f4 (one
  line per reply; details at VERBOSE).
- **.1** (TEST, branch usb-audio) USB audio: the board as a USB Audio Class device,
  both directions (component usb_audio on Espressif usb_device_uac): PC -> board 48 kHz
  stereo mixed to mono into a new mixer input (music boost while it plays); board -> PC
  the AFE output as a 48 kHz mono microphone. Starts 10 s after boot only with 16 KB of
  internal RAM free; logs the RAM it took. Serial logging off (the USB port is the audio
  device). Log cleanup: wake word comparison lines, CPU per-task table and LED debug
  lines removed (CPU load sensors kept).

## 2026.11.20

- **.12** AFE VAD off and the "Voice Detected" sensor removed (it fed nothing else and
  reacted only to long, loud speech; wake word and STT use micro_wake_word's VAD). OTA
  progress: filled LEDs at 70 % (was 100 %). (.1-.11: DOA probe test builds, branch
  doa-probe.)

## 2026.11.19

- **.2** Dual wake word in production (branch dual-mww merged into main): one
  micro_wake_word instance on each separated BSS stream (raw 0 on core 0, raw 1 on
  core 1, 500 ms buffer, one inference lock), STT on the stream that fired, AFE
  low_cost. The test YAML became esphome-va-1.yaml with the .19.1 boosts. Former HA
  test controls (AFE mode, Echo filter length, AFE VAD, Wake word on raw 0 / raw 1 /
  output) are now fixed test parameters at the end of the substitutions; the
  output instance stays off. Comparison line and CPU statistics log at debug
  level. Diagnostics trimmed for production: CPU load, Loop time, Speaker path
  gain (both), Reset reason disabled by default; Speaker level (last reply) removed
  (old method). Enabled: Adaptive reduction level, Room noise, Echo reduction,
  Battery voltage. Stack fork branch rgitha-v2026.11.0 at merge
  commit b92e0a5 (output boost + result tap + esp_afe microphone platform).
- **.1** Output boosts: "Announcement boost" and "Music boost" in HA (−6..+6 dB,
  3 dB steps, default +6), added in the audio stack's output gain (stack fork
  `set_output_boost_db()`): total = media player volume + adaptive reduction +
  boost, capped at 0 dBFS. Independent of adaptive volume (the announcement offset
  used to lower the adaptive reduction, so it did nothing with adaptive volume off
  or at 0). adaptive_volume v0.4.4 (announcement offset removed). Action
  `set_announcement_offset` renamed `urgent_announcement`. Renamed: switch
  "Adaptive volume reduction" (was "Adaptive volume"), number "Adaptive volume
  trim" (was "offset"), sensor "Adaptive reduction level" (was "Adaptive volume
  reduction"). Loudness constant 29 dB (was 26). Mic Gain max +15 dB (was +18).
  Pilot light level as a percentage, 35 % (was 90 of 255).

## 2026.11.18

- **.11** (TEST, branch dual-mww) The wake word instance switches are remembered
  across reboots (the output instance starts off), and the automatic starts (Home
  Assistant connected, OTA error) only start instances whose switch is on.
- **.10** (TEST, branch dual-mww) AFE mode low_cost at start (echo cancellation
  as effective, less CPU during playback, less internal RAM); micro_wake_word audio
  buffer 500 ms (new ring_buffer_duration option in the local copy); CPU statistics:
  a task rebuilt during an interval no longer shows a wrapped value.
- **.9** (TEST, branch dual-mww) STT gets the stream whose wake word fired (raw 0,
  raw 1 or output), with the pre-roll from that stream (voice_assistant copy:
  stream_microphones, select_stream()). Continued conversation keeps the last
  stream; the start_va action uses the output. A selected stream that delivers
  nothing for 500 ms falls back to the output.
- **.8** (TEST, branch dual-mww; now esphome-va-1-test.yaml, friendly name
  "Voice Assistant 1 Test") Wake word tasks pinned to a core (new task_core option
  in the micro_wake_word copy): raw 0 and output on core 0, raw 1 on core 1. Until
  now each task stayed on whichever core it first used, often both separated
  streams on core 1 with the AFE feed, which overflowed during replies.
- **.7** (TEST, branch dual-mww) Runtime controls to measure CPU against quality:
  AFE mode (sr_high_perf / sr_low_cost), echo filter length (2-4), AFE VAD on/off,
  and each wake word instance (raw 0, raw 1, output) on/off.
- **.6** (TEST, branch dual-mww) .5 crashed (StoreProhibited in esp-nn's
  convolution): esp-nn keeps one convolution scratch buffer for all callers, and
  two wake word instances ran models at the same time on both cores. Model
  inference now takes one lock shared by all instances.
- **.5** (TEST, branch dual-mww) Wake word on both separated (BSS) streams: one
  micro_wake_word instance on raw 0 and one on raw 1 (patched copy allowing two
  instances; raw streams from the audio stack fork's dual-mww branch), each with
  Okay Nabu, Hey Jarvis, stop and the VAD model, plus (test only) a third on the
  unseparated output for comparison. The first detection acts, the others are
  logged; every detection or VAD veto gives one comparison line with each stream's
  peak probability. The voice assistant still streams the unseparated output. CPU
  statistics per task and core every 60 s (temporary).
- **.4** adaptive_volume v0.4.3: room noise is the median of 0.5 s block averages
  over 8 s (was the 3rd-largest block peak, capped by a 4.5 s hold), so short sounds
  and occasional talk no longer raise it; sustained sound still does. Smoothing
  unchanged.
- **.3** Thinking: a comet over the whole ring (full head, tail fading in linear
  light), once round in 2 x `led_transition_ms` (250). From the pulse it sweeps in
  gathering it; into the reply pulse its head sweeps once round filling the ring; to
  idle it runs into the pilot and its tail shrinks into the head. Fills from and into
  the pilot and crossfades take 1 x.
- **.2** Thinking: one spoke jumping a LED at a time on a dimmer ring (half the
  pilot level), instead of two gliding spokes. All motion (spin, fills, emptying
  into the pilot) goes one LED per step, a full circle in twice `led_transition_ms`,
  now 250. From the pulse, the spoke sweeps round the ring gathering it; into the
  reply pulse, the ring fills from the spoke; to idle, the spoke runs into the pilot.
- **.1** LED motion: one "Scene" effect draws every LED state and moves between
  them (no effect switching). Woken: the ring fills clockwise from the pilot while
  turning blue. Thinking: two single-LED spokes, in step, on a dim warm ring; from
  the violet pulse they sweep in clockwise, gathering it. Reply coming: the spokes
  fill their gaps clockwise into the pulse. Replying: the pulse speeds up in phase.
  Back to idle: the ring empties clockwise into the pilot; from the spin, both spokes
  run into the pilot and merge. Other changes crossfade. Colours blend in linear
  light. One timing, `led_transition_ms` (300): spin step = 1/3 of it, fills from and
  into the pilot twice as fast.

## 2026.11.17

- **.11** OTA update on the LEDs in green (used for nothing else): dim green ring,
  bright green fill clockwise as the update progresses; red for 3 s on failure. The
  wake word, voice assistant and media player stop when the update begins.
- **.10** Mute/unmute flash at the ring brightness (was 100 %). The flash and all
  steady states (woken blue, red errors) use a new "Ring" effect, so they switch in
  at once: leaving an effect with effect None faded from a full ring in the old
  colour (amber before the white flash, white before the woken blue). Turning the
  ring off has no fade either.
- **.9** (test build only, not kept) adaptive_volume v0.4.3 (noise-median). The
  firmware stays on v0.4.2.
- **.8** Wake-word pre-roll 150 ms (was 200).
- **.7** The patched voice_assistant is loaded from this repository at `repo_ref`
  (now 8cd3ca6) instead of a local folder.
- **.6** adaptive_volume v0.4.2 from main (merged from coherent-s), pinned by commit.
- **.5** adaptive_volume v0.4.2 (coherent-s): the path analysis runs in the main
  loop after each reply (the audio core only copies samples), against the wake word
  buffer overruns during replies; single-lag diagnostic removed; P saved on a 1 dB
  change and restored as 3 entries; assumed speaker output 46 dB below full scale
  (measured).
- **.4** adaptive_volume v0.4.1 (coherent-s): path gain from the cross-spectrum
  (per frequency, fixed nominal weighting) instead of a single correlation lag,
  which read about 2 dB low on a darker voice. P restarts from -9 dB.
- **.3** adaptive_volume v0.4.0 (coherent-s): S = speaker-to-mic path gain
  (cross-correlation of the speaker reference and the mic) + the analogue gain.
  C stays 26 (loudness above the room) and assumes the speaker output 45 dB below
  full scale at the reference (a constant in the component, for any sound); S no
  longer follows the loudness of what is played. Sensors:
  Speaker path gain and its per-reply value; Speaker level removed.
- **.2** "LED gamma compensation" switch removed (compensation always on).
  Heap free, Heap max block, PSRAM free and ESP temperature disabled by default.
- **.1** adaptive_volume coherent-s: cross-correlation lag window 0-2 ms (the peak
  sat at the edge of 0-0.5 ms); a coarse lag profile is logged per reply.

## 2026.11.16

- **.15** adaptive_volume v0.3.3: diagnostic "Speaker level coherent (last reply)",
  the reply level from the mic power coherent with the speaker reference (talking
  and room noise excluded), next to "Speaker level (last reply)" (now enabled).
  S is unchanged.
- **.14** adaptive_volume v0.3.2: room noise and
  echo reduction measured on the AFE output before the Mic Gain trim. With the
  trim at +18 dB, room noise read 18 dB high (less attenuation, louder replies
  in a quiet room) and echo reduction 18 dB low.
- **.13** Mic level: speech was about -50 dBFS at normal distances (STT got very
  quiet audio). ES7210 gain 24 dB (was 21) and Mic Gain trim default +15 dB (was
  0): speech about -27 dBFS at arm's length to 2 m, loud close speech peaks about
  -2 dBFS.
- **.12** (test) Wake-word pre-roll: a patched voice_assistant (`components/`,
  from ESPHome 2026.10.2) keeps the last second of mic audio and, on a wake-word
  start, sends `wake_word_preroll` (200 ms) of it ahead of the live audio, so a
  command said straight after the wake word is not cut. Logs the level profile
  of that second for tuning.
- **.11** Thinking spin at full level (was 70 %); warm white warmer, about
  3000 K: (1.0, 0.70, 0.35).
- **.10** Diagnostic switch "LED gamma compensation" (on by default) for the
  explicit gamma compensation in the thinking spin's cross-fade.
- **.9** Long replies: on_end waited at most 30 s in total, so the LEDs (and the
  stop word, and adaptive volume's measurement) ended early on replies that
  started late or ran long; it now waits up to 30 s for the reply to start, then
  as long as it plays. Pulses: own breathing effects (smooth, 50-100 % of the
  ring brightness, so they follow it and night mode): reply coming 2.4 s,
  replying and voice heard 1.2 s, timer ringing 1.2 s, provisioning 2.4 s.
  Warmer white (1.0, 0.75, 0.45); more violet (0.55, 0, 1).
  Thinking spin: position from a whole-number time remainder (a float of the
  raw uptime lost precision after hours and would make the motion jerky).
- **.8** LED scheme closer to the commercial assistants, with a privacy rule:
  blue/violet only while the mic streams to HA. Woken: steady blue; HA hears
  your voice: violet pulse; thinking: warm white slow spin; reply coming: warm
  white slow pulse; replying: warm white faster pulse. Volume: white, number of
  LEDs = level. Timers: white countdown and white pulse. Mute: amber flash and
  amber pilot; unmute: white flash and white pilot. Errors, not ready and HA
  disconnected: steady red. Provisioning: white slow pulse.
- **.7** Rotation: two opposite spokes gliding smoothly clockwise (cross-fade
  between LEDs, gamma-compensated), so the direction is obvious.
- **.6** Rotation pattern: alternate LEDs on and off, like a wheel's spokes.
- **.5** Rotation clockwise (seen from the speaker side); slow rotation at 70 %.
- **.4** Rotation: 4 LEDs on, 3 off, rotating (instead of the comet). Pulse
  Medium (voice detected, HA disconnected, provisioning) ramps without holds.
- **.3** Reply pending and replying: a rotating amber comet (slow, then fast)
  instead of the wipes.
- **.2** Voice LED colours reworked: listening steady blue, voice detected pink
  pulse, thinking amber pulse, reply pending amber slow wipe, replying amber fast
  wipe (full level). Red is now only for problems.
- **.1** Pulse effects dip to 50 % instead of 30 % (30 % looked almost off).

## 2026.11.15

- **.13** Temporary CPU diagnostics removed (per-component loop time, per-task
  CPU time and core load sensors, and their FreeRTOS options). Final task layout:
  AFE feed on core 1; audio stack, wake word and AFE fetch on core 0.
- **.12** Wake word VAD cutoff 0.1 (was 0.2): it rejected a real "Okay Nabu"
  said over music.
- **.11** Audio stack task moved to core 0 (with the wake word): with it and the
  AFE feed on core 1, the main loop got too few turns under music + voice.
- **.10** CPU and memory under music + voice:
  - AFE feed task (echo cancellation, BSS) moved to core 1, fetch to core 0:
    with feed and wake word both on core 0 it ran at ~90 % and the wake word
    dropped audio when a reply started during music.
  - Sendspin task stacks in PSRAM (largest free internal block fell to ~15 KB).
  - Adaptive volume does not calibrate on replies played over music.
- **.9** Temporary diagnostics: main-loop time per component (runtime_stats)
  and CPU time per task with core load sensors, logged every 60 s.
- **.8** Diagnostics: free heap, largest free block, free PSRAM, loop time, ESP
  temperature and reset reason (debug component).
- **.7** adaptive_volume v0.3.1: "Echo reduction" diagnostic, reported after
  each stretch of playback (the log line also gives the mic peak).
- **.6** adaptive_volume v0.3.0 now also skips the first 1 s of idle after boot
  in the room-noise estimators (a start-up transient made the first replies
  too loud for about 5 s); the interim build of .5 folded into v0.3.0.
- **.5** (interim adaptive_volume build with the start-up skip, folded into
  v0.3.0 in .6.)
- **.4** YAML header shortened; history moved here, design notes to README.md;
  obsolete experiment notes dropped.
- **.3** Substitutions regrouped: tunables first, then files, then fixed
  hardware and code values. `master_volume_min_db` and `media_volume_min` are
  now shared by the audio stack, media player and adaptive volume.
- **.2** Loudness constant C 26 dB (was 20).
- **.1** Audio stack from the backup fork rgitha/esphome-audio-stack
  (v2026.11.0, with Espressif GMF AI Audio 1.1.2 from the component registry
  instead of the n-IA-hane/esp-gmf fork). adaptive_volume v0.3.0: speaker
  level is the median of the last 3 replies.

## 2026.11.12

- **.17** Reply LEDs and stop word:
  - New "reply pending" phase (steady red) from hand-over to TTS until the
    audio starts, then the red wipe.
  - on_end waits for the real end of playback. ESPHome ends the run when
    playback has not started within 2 s, which sent the LEDs to idle and undid
    ducking and adaptive volume while the reply was still to come.
  - "Stop" is on from the end of the command until the reply has played, so a
    reply can be stopped while thinking or pending. "Stop" while a reply is
    pending cancels it instead of starting a new run.
- **.16** Timer countdown on the ring (teal, whole LEDs, interpolated between
  ticks); timer ringing teal too. Replying LEDs start when the reply audio
  starts, not when HA announces it.
- **.15** Reply Wipe effect in the reply colour (it showed random colours).
- **.14** All external files pinned: Voice PE sounds and the stop model copied
  into this repository at a fixed commit (`repo_ref`); hey_jarvis and VAD from
  a fixed commit of micro-wake-word-models; audio stack by commit.
- **.13** Sendspin (synchronized multi-room audio, as on Voice PE). Media player
  is `speaker_source` with audio file, HTTP and Sendspin sources; sounds in
  `audio_file`; `play_sound` takes the file id. Sendspin delay adjustable from
  the server.
- **.12** Listening colour and mute flash on the full ring again (they were
  drawn through the Pilot effect on one LED).
- **.11** Boot, mute and unmute chimes from this repository (`sounds/`).
- **.10** Boot sound once per boot when HA first connects; skipped in night mode.
- **.9** Stop word for streamed replies waits until the reply plays (Voice PE
  fix #512). Pilot LED moved to index 0.
- **.8** Night mode controls the LEDs only; "Night volume" removed (it stacked
  with adaptive volume and disturbed its calibration).
- **.7** Pilot light: when idle, one LED shows dim white (ready) or dim red
  (microphone muted).
- **.6** Mute flash red when muting, green when unmuting.
- **.5** UI tidy-up: Microphone Mute and Alarm on under controls; Gain Factor
  Ch0/Ch1, Mic Gain, Amplifier and Speaker level (last reply) hidden by default.
- **.4** adaptive_volume v0.2.0: reply level from speech frames only,
  A-weighted; S saved to flash on a 1 dB change; nominal S −30.
- **.3** Adaptive volume moved into the external component
  rgitha/esphome-adaptive-volume (every audio sample measured through the
  audio stack's capture interface).
- **.2** Battery median uses an insertion sort (GCC 14 false warning on std::sort).

## 2026.11.11

- Adaptive volume self-calibration: the device measures its own speech level at
  the microphones (S) on its replies. Attenuation A = clamp(S − room noise − C,
  0, max), C = 20 dB plus the "Adaptive volume offset" (−6..+6). Works on short
  replies (about 1 s and longer). Sensors: Room noise, Speaker level, Current
  volume.
- Firmware version shown in HA device info and the ESPHome dashboard.

## Before versioning (October–November 2026)

- Dual-mic AFE: audio path moved to esphome-audio-stack (both mics and the
  speaker reference into Espressif's AFE: echo cancellation and dual-mic BSS,
  one clean 16 kHz mic for wake word and voice assistant). Enables "stop" and
  the wake word during playback.
- Adaptive volume: in a quiet room all sound is turned down via the codec master
  volume; the HA slider is the level for a loud room and never moves. Robust
  room-noise estimator on the A-weighted processed stream.
- HA announcement offsets over the adapted volume (+6 dB, +6 more when urgent).
- Battery monitoring on GPIO6 (hardware mod: R78 bridged pad 1 → pad 3).
- Stop word cutoff 0.75 (0.50 false-triggered on residual TTS echo).
- Mic mute via `microphone.mute`; Play/Pause stops a ringing timer or alarm;
  mute/unmute sounds switch.
- Pulse LED effects fixed (update interval longer than the transition);
  `channel_colors` instead of the deprecated `rgb_order`.
- OTA uses the API encryption key instead of a password.
- Removed: debug component, device-time sensor, time-zone action (HA's time
  zone is used).
