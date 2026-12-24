"""Switch platform for ESP Audio Stack - AEC enable/disable"""

import esphome.codegen as cg
from esphome.components import switch
import esphome.config_validation as cv
from esphome.const import ENTITY_CATEGORY_CONFIG

from . import CONF_ESP_AUDIO_STACK_ID, ESPAudioStack, esp_audio_stack_ns

CONF_AEC = "aec"
CONF_OUTPUT_AGC = "output_agc"

# Switch class
AECSwitch = esp_audio_stack_ns.class_("AECSwitch", switch.Switch, cg.Component)
OutputAgcSwitch = esp_audio_stack_ns.class_("OutputAgcSwitch", switch.Switch, cg.Component)

CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(CONF_ESP_AUDIO_STACK_ID): cv.use_id(ESPAudioStack),
        cv.Optional(CONF_AEC): switch.switch_schema(
            AECSwitch,
            entity_category=ENTITY_CATEGORY_CONFIG,
            icon="mdi:account-voice",
        ),
        # AGC of the main output gain stage (needs number output_mic_gain)
        cv.Optional(CONF_OUTPUT_AGC): switch.switch_schema(
            OutputAgcSwitch,
            entity_category=ENTITY_CATEGORY_CONFIG,
            icon="mdi:tune-vertical",
            default_restore_mode="RESTORE_DEFAULT_OFF",
        ),
    }
)


async def to_code(config):
    parent = await cg.get_variable(config[CONF_ESP_AUDIO_STACK_ID])

    if CONF_AEC in config:
        conf = config[CONF_AEC]
        var = await switch.new_switch(conf)
        await cg.register_component(var, conf)
        cg.add(var.set_parent(parent))

    if CONF_OUTPUT_AGC in config:
        conf = config[CONF_OUTPUT_AGC]
        var = await switch.new_switch(conf)
        await cg.register_component(var, conf)
        cg.add(var.set_parent(parent))
