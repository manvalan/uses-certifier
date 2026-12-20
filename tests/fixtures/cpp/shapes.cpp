#include "shapes.hpp"

namespace geo {

int g_counter = 0;

int Shape::area() const {
    return width * height;
}

void Shape::scale(int factor) {
    for (int i = 0; i < factor; ++i) {
        if (width > 0) {
            if (height > 0) {
                width = width * 2;
            }
        }
    }
}

void Shape::write(int value) {
    colour = value;
}

void Shape::write(const char* text) {
    (void)text;
}

bool is_valid(bool strict) {
    if (strict) {
        return width > 0;
    }
    return true;
}

void configure_pin() {
    gpio_set_level(1, 0);
    ESP_ERROR_CHECK(init_bus());
}

}  // namespace geo

extern "C" void app_main(void) {}
