#pragma once

#if defined(USE_ESP32) && defined(USE_SENSOR)

#include "esphome/components/sensor/sensor.h"
#include "esphome/core/component.h"
#include "esp_audio_stack.h"
#include "audio_core_log_utils.h"

namespace esphome::esp_audio_stack {

// Gain the main output gain stage applies (fixed or AGC), whole dB; published on change
class OutputGainAppliedSensor final : public sensor::Sensor, public PollingComponent, public Parented<ESPAudioStack> {
 public:
  void update() override {
    if (this->parent_ == nullptr)
      return;
    const float db = this->parent_->get_output_gain_applied_db();
    const float v = std::isnan(db) ? NAN : std::round(db);
    if ((std::isnan(v) && std::isnan(this->last_)) || v == this->last_)
      return;
    this->last_ = v;
    this->publish_state(v);
  }

  void dump_config() override { log_config("audio_stack.output_gain_sensor", "Main Output Gain Applied Sensor"); }

 protected:
  float last_{NAN};
};

#ifdef USE_ESP_AUDIO_STACK_SLOT_LEVELS
class TdmSlotLevelSensor final : public sensor::Sensor, public PollingComponent, public Parented<ESPAudioStack> {
 public:
  void set_slot(uint8_t slot) { this->slot_ = slot; }

  void update() override {
    if (this->parent_ != nullptr) {
      this->publish_state(this->parent_->get_tdm_slot_level_dbfs(this->slot_));
    }
  }

  void dump_config() override {
    log_config("audio_stack.tdm_slot_sensor", "ESP Audio Stack RX Slot %u Level Sensor", this->slot_);
  }

 protected:
  uint8_t slot_{0};
};

#endif  // USE_ESP_AUDIO_STACK_SLOT_LEVELS

}  // namespace esphome::esp_audio_stack

#endif  // USE_ESP32 && USE_SENSOR
