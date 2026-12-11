ON_THRESHOLD = 28.0
OFF_THRESHOLD = 26.0
fan_on = False

def update_fan(temp_c):
    global fan_on
    if not fan_on and temp_c >= ON_THRESHOLD:
        fan_on = True
    elif fan_on and temp_c < OFF_THRESHOLD:
        fan_on = False
    return fan_on

print("Temp (°C) | Fan State | Note")
print("-" * 45)
for t in [25.0, 27.0, 28.2, 27.5, 26.4, 25.8]:
    state = "ON" if update_fan(t) else "OFF"
    print(f"{t:9.1f} | {state:9s} | Hysteresis memory active")
