# Audio paths

How sound moves through the board: playback to the speaker, the microphones to voice
assist, calls and USB audio, and adaptive volume. Dotted lines are measurements or
control, not audio.

```mermaid
flowchart TB
  subgraph ESP["ESP32-S3"]
    subgraph PLAY["Playback, 48 kHz mono"]
      annin["announcement input<br/>replies, announcements (from HA),<br/>chimes, timers"]
      medin["media input<br/>HTTP media, Sendspin (Wi-Fi)<br/>ducked during voice runs"]
      callin["call input"]
      usbin["USB input<br/>-20 dB placing/ringing,<br/>silent in a call"]
      mix["Mixer"]
      outgain["Output gain (digital)<br/>HA volume slider + Music boost,<br/>capped at 0 dBFS"]
      annin --> mix
      medin --> mix
      callin --> mix
      usbin --> mix
      mix --> outgain
    end

    i2s["I2S, 4-slot TDM, 48 kHz<br/>out: ES8311 / in: ES7210 slots 0-3"]
    split["TDM split + resample to 16 kHz<br/>mics: slots 0, 2 / reference: slot 1"]

    afe["AFE<br/>echo cancellation (reference) + BSS"]

    subgraph VA["Voice assist"]
      gva["Mic Gain Voice Assist<br/>0..15 dB, default 15<br/>(raw 0, raw 1, raw 2)"]
      ww["Wake words on raw 0 and raw 1<br/>Okay Nabu, Stop, hangup nabu"]
      stt["Speech-to-text, sent to HA<br/>raw 0 / raw 1 after a wake word,<br/>raw 2 for button / HA starts"]
      gva --> ww
      gva --> stt
    end

    subgraph AUD["Calls and USB audio"]
      ns["Mic Noise Suppression<br/>Off / Mild / Medium / Aggressive"]
      mg["Mic Gain 18..36 dB, default 33<br/>or Mic Gain AGC, 18..36 dB"]
      lim["Limiter<br/>peaks at most -1 dBFS"]
      ns --> mg --> lim
    end

    subgraph AV["Adaptive volume"]
      path["Speaker path gain<br/>reference vs mic 1, during replies"]
      noise["Room noise"]
      calc["Reduction = clamp(path gain + 24 dB<br/>- room noise - (29 dB + trim), 0, 30 dB)"]
      path --> calc
      noise --> calc
    end

    voip["Intercom<br/>SIP / RTP over Wi-Fi to the other satellite"]
    usbdev["USB audio device<br/>to and from the PC"]

    outgain --> i2s
    i2s --> split
    split -->|"mics + reference"| afe
    split -.->|"mic 1 + reference,<br/>before the AFE"| path
    afe -->|"raw 0, raw 1 (separated),<br/>raw 2 (unseparated)"| gva
    afe -->|"main output"| ns
    afe -.->|"main output,<br/>before any gain"| noise
    lim --> voip
    lim --> usbdev
    voip --> callin
    usbdev --> usbin
  end

  subgraph BOARD["Board audio hardware"]
    dac["ES8311 DAC<br/>master volume"]
    amp["Amplifier<br/>(enable via TCA9555, Amplifier switch)"]
    spk(("Speaker"))
    loop["Loopback<br/>-24 dB divider, ~3 kHz low-pass"]
    adc["ES7210 ADC, 24 dB analog<br/>slot 0: right mic, slot 2: left mic,<br/>slot 1: reference, slot 3: unused"]
    micr(("Right mic"))
    micl(("Left mic"))
    dac --> amp --> spk
    dac --> loop --> adc
    micr --> adc
    micl --> adc
  end

  i2s -->|"I2S out"| dac
  adc -->|"I2S in"| i2s
  calc -.->|"sets master volume (I2C)"| dac

```

Notes:

- "Mic Mute" silences every microphone path (voice assist, calls and USB).
- "Mic" settings are for calls and USB audio; voice assist has "Mic Gain Voice
  Assist".
- Gain at arm's length: voice assist 24 dB analog + 15 dB digital = 39 dB, speech about
  -27 dBFS. Calls and USB 24 dB analog + 33 dB = 57 dB fixed, speech about -9 dBFS, or
  with "Mic Gain AGC" 42..60 dB, aiming at about -14 dBFS. USB then adds the PC's own
  microphone slider.
- Adaptive volume measures the speaker path on the raw mic (before echo cancellation
  removes it) and room noise on the echo-cancelled output (so our own playback does not
  count as noise), both before any digital gain.
