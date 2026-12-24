#pragma once

#if defined(USE_ESP32) && defined(USE_SELECT)

#include "esphome/components/select/select.h"
#include "esphome/core/component.h"
#include "esphome/core/preferences.h"
#include "esp_audio_stack.h"
#include "audio_core_log_utils.h"

namespace esphome::esp_audio_stack {

// Noise suppression level of the main output: Off, Mild, Medium, Aggressive (options in
// this order); saved across reboots
class OutputNsSelect final : public select::Select, public Component {
 public:
  void set_parent(ESPAudioStack *parent) { this->parent_ = parent; }
  void set_initial_index(uint8_t index) { this->initial_index_ = index; }

  void setup() override {
    uint8_t index = this->initial_index_;
    this->pref_ = global_preferences->make_preference<uint8_t>(this->get_object_id_hash());
    uint8_t saved;
    if (this->pref_.load(&saved) && this->has_index(saved))
      index = saved;
    this->apply_(index);
  }

  void dump_config() override { log_config("audio_stack.output_ns_select", "Main Output Noise Suppression Select"); }

 protected:
  void control(size_t index) override {
    uint8_t value = static_cast<uint8_t>(index);
    this->pref_.save(&value);
    this->apply_(index);
  }

  void apply_(size_t index) {
    if (this->parent_ != nullptr)
      this->parent_->set_output_ns_mode(static_cast<int>(index) - 1);  // 0 = Off -> -1
    this->publish_state(index);
  }

  ESPAudioStack *parent_{nullptr};
  uint8_t initial_index_{0};
  ESPPreferenceObject pref_;
};

}  // namespace esphome::esp_audio_stack

#endif
