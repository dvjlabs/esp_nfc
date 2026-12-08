
from machine import Pin, I2C
import PN532
import time

i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=100000)
nfc = PN532.PN532_I2C(i2c)

print("Firmware:", nfc.firmware_version())
nfc.set_mode()

ultimo_uid = None
tag_presente = False

print("Pronto: avvicina un tag NFC")

while True:
    try:
        target = nfc.list_passive_target(timeout=1000)

        if target:
            uid = bytes(target[3])
            uid_hex = ":".join("{:02X}".format(b) for b in uid)

            if uid != ultimo_uid or not tag_presente:
                print("Tag:", uid_hex)

            ultimo_uid = uid
            tag_presente = True
        else:
            if tag_presente:
                print("Tag rimosso")
            tag_presente = False

        time.sleep_ms(150)

    except Exception as e:
        print("Errore:", repr(e))
        time.sleep_ms(500)
