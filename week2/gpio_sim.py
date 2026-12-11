from gpiozero import Device, LED, Button
from gpiozero.pins.mock import MockFactory
from time import sleep

# تفعيل وضع المحاكاة بدل الهاردوير
Device.pin_factory = MockFactory()

led = LED(17)        # Physical pin 11
button = Button(27)  # Physical pin 13 (Internal pull-up -> Active Low)

button.when_pressed = led.on
button.when_released = led.off

print("Initial state -> Button pressed:", button.is_pressed, "| LED lit:", led.is_lit)

# محاكاة الضغط على الزرار (توصيل الطرف بالـ GND)
button.pin.drive_low()
sleep(0.2)
print("After press   -> Button pressed:", button.is_pressed, "| LED lit:", led.is_lit)

# محاكاة رفع اليد عن الزرار
button.pin.drive_high()
sleep(0.2)
print("After release -> Button pressed:", button.is_pressed, "| LED lit:", led.is_lit)
