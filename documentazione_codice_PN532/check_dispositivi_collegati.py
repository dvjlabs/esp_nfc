import PN532
print(dir(PN532))
print("Driver PN532 importato correttamente")

from machine import Pin, I2C
import time

from machine import Pin, I2C

scl = Pin(22, Pin.IN, Pin.PULL_UP)
sda = Pin(21, Pin.IN, Pin.PULL_UP)
i2c = I2C(0, scl=scl, sda=sda)

print("Ricerca dispositivi I2C...")

while True:
    dispositivi = i2c.scan()
    print("Indirizzi trovati:", [hex(x) for x in dispositivi])
    time.sleep(2)
