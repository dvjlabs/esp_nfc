
from machine import Pin, I2C
import PN532
import time

i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=100000)
nfc = PN532.PN532_I2C(i2c)
nfc.set_mode()

print("Avvicina un dischetto...")
while True:
    target = nfc.list_passive_target(timeout=2000)
    if target:
        print("Risposta lettore:", target)
        print("UID:", ":".join(
            "{:02X}".format(b) for b in target[3]
        ))
        break
    time.sleep_ms(200)

print("Lettura identificativo completata.")
print("Non è stato scritto nulla sul tag.")
