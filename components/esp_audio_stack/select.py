"""Select platform for ESP Audio Stack - main output noise suppression level"""

import esphome.codegen as cg
from esphome.components import select
import esphome.config_validation as cv
from esphome.const import ENTITY_CATEGORY_CONFIG

from . import CONF_ESP_AUDIO_STACK_ID, ESPAudioStack, esp_audio_stack_ns

CONF_OUTPUT_NOISE_SUPPRESSION = "output_noise_suppression"
CONF_INITIAL_OPTION = "initial_option"
NS_OPTIONS = ["Off", "Mild", "Medium", "Aggressive"]

OutputNsSelect = esp_audio_stack_ns.class_("OutputNsSelect", select.Select, cg.Component)

CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(CONF_ESP_AUDIO_STACK_ID): cv.use_id(ESPAudioStack),
        # Noise suppression on the main output (calls, USB) before its gain stage
        # (number output_mic_gain); ESP-SR's WebRTC suppressor, 10 ms extra delay while on
        cv.Optional(CONF_OUTPUT_NOISE_SUPPRESSION): select.select_schema(
            OutputNsSelect,
            entity_category=ENTITY_CATEGORY_CONFIG,
            icon="mdi:waveform",
        ).extend(
            {
                cv.Optional(CONF_INITIAL_OPTION, default="Off"): cv.one_of(*NS_OPTIONS),
            }
        ),
    }
)


async def to_code(config):
    parent = await cg.get_variable(config[CONF_ESP_AUDIO_STACK_ID])
    if CONF_OUTPUT_NOISE_SUPPRESSION in config:
        conf = config[CONF_OUTPUT_NOISE_SUPPRESSION]
        var = await select.new_select(conf, options=NS_OPTIONS)
        await cg.register_component(var, conf)
        cg.add(var.set_parent(parent))
        cg.add(var.set_initial_index(NS_OPTIONS.index(conf[CONF_INITIAL_OPTION])))
