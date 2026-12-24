# Build fixes for ESP-SR's dependencies esp-dl and dl_fft.
idf_component_register(REQUIRES espressif__esp-dl espressif__dl_fft)

# ESP-IDF 6 builds with GCC 15, which no longer pulls in <stdint.h> through <string>.
# esp-dl 3.3.13 (pinned by esp-sr 2.6.2) relies on that in dl/dl_define.hpp.
# Force-include stdint.h into esp-dl's C++ files on IDF >= 6 only.
# Fixed upstream in esp-dl 3.3.16, which esp-sr 2.6.x cannot use.
if(IDF_VERSION_MAJOR GREATER_EQUAL 6)
  idf_component_get_property(esp_dl_lib espressif__esp-dl COMPONENT_LIB)
  target_compile_options(${esp_dl_lib} PRIVATE
                         "$<$<COMPILE_LANGUAGE:CXX>:-include>"
                         "$<$<COMPILE_LANGUAGE:CXX>:stdint.h>")
endif()

# dl_fft 0.8.0 (the version ESP-SR's ">=0.6.0" resolves to) sizes its real FFT
# permutation tables wrongly. dl_fft_080.cmake is n-IA-hane/esphome-audio-stack's
# build-time correction (v2026.12.2, MIT); it does nothing for other dl_fft versions.
include("${CMAKE_CURRENT_LIST_DIR}/dl_fft_080.cmake")
audio_stack_fix_dl_fft_080()
