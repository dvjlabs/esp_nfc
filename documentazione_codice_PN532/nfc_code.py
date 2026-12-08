from machine import Pin, I2C
import PN532
import time

i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=100000)

# Inizializza il driver PN532
nfc = PN532.PN532_I2C(i2c)

print("Inizializzazione PN532...")

# Attende che il lettore sia pronto
time.sleep_ms(1000)

print("Oggetto PN532 creato:", nfc)
print("Metodi disponibili:", [
    nome for nome in dir(nfc)
    if not nome.startswith("_")
])