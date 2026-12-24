# Voice assistant for the Waveshare ESP32-S3-AUDIO-Board

<p align="center">
  <img src="docs/images/esp32-s3-audio-board.jpg" alt="Waveshare ESP32-S3-AUDIO-Board" width="400"><br>
  <a href="https://www.waveshare.com/esp32-S3-audio-board.htm">Waveshare ESP32-S3-AUDIO-Board</a><br><br>
</p>


This **ESPHome firmware** for the **Waveshare ESP32-S3-AUDIO-Board** has several features that aim to make it the **best voice assistant for Home Assistant**.

## Features

- **Echo cancellation** lets it hear your voice even during music playback, replies and timers.
- **Dual-mic beamforming** will separate your voice from a noise source in the room such as a TV. With a noise source, the default voice assistant missed the wake word 3 times out of 4, but this caught it all 4 times.
- **Adaptive volume:** automatically adjusts its output volume depending on room noise conditions once you set the required level. You never have to touch the volume slider again from the quietest night to the busiest day - it adjusts to a comfortable level automatically.
- **Noise suppression and AGC :** noise suppression removes steady noise such as fans or hum while you talk, and mic AGC evens out voice level - works for intercom calls and PC audio.
- **Sendspin media player:** supports Sendspin multi-room audio so you can play and control media from Music Assistant.
- **PC audio:** you can hook the device up to a PC to use it as a PC speaker and mic - you get all the benefits of the echo cancellation, beamforming and adaptive volume control for your PC. It even continues working as a voice assistant.
- **Intercom:** with two or more of these units, you can directly make an intercom call from one to the other using just your voice to initiate. “Call Kitchen” will directly connect audio to the Kitchen device. Auto answer feature available too. Echo cancellation, beamforming and adaptive volume apply to intercom calls too. Names can be customized and multiple names can be assigned to one unit using HA helpers. Answer an incoming call, reject it or hang up an ongoing call using dedicated wake words.
- **Speak without pausing:** with wake chime off, you can speak continuously without pausing after the wake word - the firmware buffers and sends pre-roll audio to STT.
- **Smooth light animations:** the LED ring is animated smoothly, even transitioning smoothly from one animation to the next as you use the device. Makes it feel polished and reliable.
- **Timers and alarm clock** supported.
- **Battery level** for devices in which you have installed the battery.

## Note

- **Battery (optional):** the board reports battery voltage and level only after a small hardware change. Bridge resistor position R78 from pad 1 to pad 3, so the battery divider reaches GPIO6. Without this change, leave the two battery sensors disabled in Home Assistant.
- **Camera and display connectors:** not used by this firmware.

## Install

**Requirements**

- A current Home Assistant release. Home Assistant 2026.10 or later is recommended; older releases are untested.
- ESPHome 2026.12 or later. The firmware follows ESPHome releases by itself (see Updates below).

**Steps**

1. Copy [examples/esphome-va.yaml](examples/esphome-va.yaml) into your ESPHome configuration folder. Give the file the name of the board, for example `kitchen.yaml`. It is a short file: the firmware itself comes from a package line that points at this repository.
2. At the top of the file, set `device_name` (lowercase letters, digits and hyphens) and `friendly` (the name shown in Home Assistant). The device name is also the board’s name for calls: `kitchen` becomes KITCHEN and `esphome-va-2` becomes VA2.
3. Add these entries to your `secrets.yaml`: `wifi_ssid`, `wifi_password` and `api_key_esp32_audio_board`. The key is 32 random bytes in base64; the ESPHome Device Builder makes one automatically for every new device.
4. Install over USB the first time. Hold the BOOT button while you plug the board into your computer, then choose Install and “Plug into this computer”.
5. Home Assistant finds the board on your network - add it.
6. In the board’s device page in Home Assistant, choose the wake words and the voice assistant pipelines.

NOTE: Since the USB port is configured for PC audio, you cannot use it as a serial port. Firmware updates and logs can be done over Wi-Fi. If Wi-Fi fails for any reason, you can still put it into USB upload mode by holding down the BOOT button as you power it on.

**Updates**

The package line never needs changing. Each new ESPHome release is tested against the firmware within a day, and the firmware picks the right code for the ESPHome version that compiles it. ESPHome versions from 2026.12 are supported, up to the last 24 months. To get a new firmware release, install the board again: ESPHome checks for a newer release at most once an hour.

A board keeps running its current firmware whatever happens to ESPHome; these messages only appear when the board is compiled:

- **"The voice assistant firmware supports ESPHome ... This is ESPHome ...":** the ESPHome version compiling the board isn't supported yet, or is too old. Support for a new ESPHome release is usually added within a day; if it hasn't been, check the repository's issues.
- **"ESPHome ... breaks the voice assistant firmware":** that ESPHome release is known not to work with the firmware yet, and a fix is being worked on. Stay on the ESPHome release the message names until the fix is out.

If your board's YAML is a copy of `esphome-va-1.yaml` from v1.3.0 or earlier, replace it with [examples/esphome-va.yaml](examples/esphome-va.yaml) and copy across `device_name`, `friendly` and any tunables you changed.

To test changes as soon as they're published, start from the YAMLs in [examples/test](examples/test); they fetch from GitHub on every compile.

**Additional setup for Intercom calls -**

1. For every board, open Settings, Devices and services, ESPHome, the board, Configure, and turn on “Allow the device to perform Home Assistant actions”.
2. Create a new automation in Home Assistant, choose Edit in YAML and paste `home-assistant/intercom-automation.yaml`.
3. (Optional) For using names other than the device names, create a Text helper named “Intercom names”, for example `VA1: kitchen, alpha; VA2: bedroom`.

## Using the board

The defaults suit most rooms, so the board works well without any changes. The settings below are on the board’s device page in Home Assistant.

**Talking to the voice assistant**

- Say “Okay Nabu”, “Hey Jarvis”, “Hey Mycroft” or “Kenobi” (chosen in Home Assistant), then your command.
- Say “Stop” to cancel a reply or silence a ringing timer or alarm.

**Settings**

| Setting | What it does | Default |
|---|---|---|
| Adaptive volume reduction | Turns all sound down in a quieter room | On |
| Adaptive volume trim | Tweaks the target output level, -6 to +6 dB | 0 dB |
| Music boost | Tweaks only the music and PC audio compared to replies, -6 to +6 dB | +6 dB |
| Mic Gain Voice Assist | Microphone level for the wake word and speech-to-text, 0 to 15 dB | 15 dB |
| Mic Gain | Microphone level for intercom calls and PC audio, 18 to 36 dB | 33 dB |
| Mic Gain AGC | Control Mic Gain automatically - applied for intercom calls and PC audio only. STT normalizes levels internally anyway. | Off |
| Mic Noise Suppression | Removes steady noise from calls and PC audio: Off, Mild, Medium or Aggressive | Medium |
| Mic Mute | Mutes the microphones for everything | Off |
| Night mode | Dims the LED ring to its night brightness | Off |
| Intercom auto answer | Answers incoming calls at once | On |
| Intercom do not disturb | Declines incoming calls | Off |
| Alarm on and Alarm action | Turns the alarm on, and chooses sound, event or both | Off, sound |

**Device Buttons**

| Button | Press |
|---|---|
| Key1 | Volume down |
| Key2 | Hangs up a call, silences a ringing timer or alarm, otherwise play or pause |
| Key3 | Volume up |

**LED ring**

<table>
  <tr><th>State</th><th>Ring</th></tr>
  <tr><td colspan="2" align="center"><b>🎙 Voice assistant: blue, violet, warm white</b></td></tr>
  <tr><td>Woken and listening</td><td>Blue</td></tr>
  <tr><td>Hearing your voice</td><td>Violet pulse</td></tr>
  <tr><td>Thinking</td><td>Warm white spinning</td></tr>
  <tr><td>Replying / Announcement</td><td>Warm white pulse</td></tr>
  <tr><td colspan="2" align="center"><b>📞 Intercom calls: cyan</b></td></tr>
  <tr><td>Incoming call</td><td>Cyan pulse</td></tr>
  <tr><td>Calling out</td><td>Cyan spinning</td></tr>
  <tr><td>In a call</td><td>Steady cyan</td></tr>
  <tr><td>&nbsp;&nbsp;In a call: other side muted</td><td>&nbsp;&nbsp;Cyan slow spin</td></tr>
  <tr><td>&nbsp;&nbsp;In a call: mic muted</td><td>&nbsp;&nbsp;Pilot LED amber</td></tr>
  <tr><td>&nbsp;&nbsp;In a call: timer or announcement waiting</td><td>&nbsp;&nbsp;Pilot LED warm white</td></tr>
  <tr><td colspan="2" align="center"><b>⚙ System: white, red, green</b></td></tr>
  <tr><td>Idle</td><td>Dim white pilot LED; dim amber when muted</td></tr>
  <tr><td>Timer running / ringing</td><td>White countdown / white pulse</td></tr>
  <tr><td>Volume change</td><td>White; the number of LEDs shows the volume</td></tr>
  <tr><td>Error, not ready or Home Assistant disconnected</td><td>Steady red</td></tr>
  <tr><td>Booting</td><td>Rainbow</td></tr>
  <tr><td>Firmware update</td><td>Green; bright green shows progress percentage; red if the update fails</td></tr>
</table>

**PC audio**

Plug the board into a PC and choose it as the speaker and microphone. PC sound follows the PC’s volume and mute.

**Calls**

Say “Okay Nabu, call VA2” (or “ring” or “phone”) to place a call. The other board rings - it can be answered by saying “Answer Nabu” or it answers by itself if auto answer is on. “Stop” rejects the incoming call. “Hang up Nabu” or Key2 ends an ongoing call. “Answer Nabu” and “Hang up Nabu” are fixed for calls, whichever wake word you choose.

During a call the assistant is off. HA announcements wait in a queue (up to 3) until the call ends. Any timer that finishes during a call rings after the call. Music is paused and PC audio is silenced during calls.

**Fine tuning**

Tunable values are at the top of `substitutions` in the YAML file, each with a comment. How the audio works is in [docs/audio.md](docs/audio.md) and the design notes in [docs/design.md](docs/design.md).

## Licence

This repository is MIT licensed, except the C++ files of `components/voice_assistant` and `components/micro_wake_word`. Those files are derived from ESPHome’s components and stay under GPLv3. esphome-adaptive-volume is licensed as GPL v3. 

Photo: Waveshare, Apache 2.0

Espressif’s speech libraries (ESP-SR) come under Espressif’s own licence.

## Credits

- [n-IA-hane](https://github.com/n-IA-hane): ESPHome Audio Stack and VoIP Stack, used here through the forks [rgitha/esphome-audio-stack](https://github.com/rgitha/esphome-audio-stack) and [rgitha/esphome-voip-stack](https://github.com/rgitha/esphome-voip-stack).
- [microWakeWord](https://github.com/kahrendt/microWakeWord) by Kevin Ahrendt: wake word engine and models.
- [ESP-NN](https://github.com/espressif/esp-nn) by Espressif: neural network kernels for the wake word models, used here through the fork [rgitha/esp-nn](https://github.com/rgitha/esp-nn).
- [Home Assistant Voice PE](https://github.com/esphome/home-assistant-voice-pe): timer, wake and error sounds.

This project is not affiliated with Waveshare or Espressif.
