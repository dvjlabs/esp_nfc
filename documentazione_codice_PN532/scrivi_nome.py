
from machine import Pin, I2C
import PN532
import time

# MODIFICA QUI I DATI
NOME = "Mario Rossi"
CLASSE = "2B"

i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=100000)
nfc = PN532.PN532_I2C(i2c)
nfc.set_mode()

# Formato interno del nostro progetto
testo = "NOME=" + NOME + ";CLASSE=" + CLASSE
dati = testo.encode("utf-8")

if len(dati) > 32:
    raise ValueError("Nome e classe superano 32 byte")

# Completa il testo fino a 32 byte
dati = dati + b"\x00" * (32 - len(dati))

print("Avvicina il dischetto da programmare...")

target = None

while target is None or len(target) < 4:
    target = nfc.list_passive_target(timeout=1000)

    if target is None or len(target) < 4:
        target = None
        time.sleep_ms(100)

tg = target[0]
uid = target[3]

print("UID:", ":".join("{:02X}".format(b) for b in uid))
print("Testo da scrivere:", testo)

try:
    # Scrive 16 byte nel blocco 4 e 16 nel blocco 5
    for blocco in (4, 5):
        nfc.mifare_classic_auth(
            uid, tg, [0xFF] * 6, PN532.A, blocco
        )

        inizio = (blocco - 4) * 16
        parte = dati[inizio:inizio + 16]

        nfc.mifare_classic_write(tg, blocco, parte)
        print("Blocco", blocco, "scritto")

    print("Programmazione completata!")

    # Verifica la scrittura
    verifica = b""

    for blocco in (4, 5):
        nfc.mifare_classic_auth(
            uid, tg, [0xFF] * 6, PN532.A, blocco
        )
        verifica += nfc.mifare_classic_read(tg, blocco)

    verifica = verifica.split(b"\x00", 1)[0]
    print("Verifica:", verifica.decode("utf-8"))

except Exception as e:
    print("Errore durante la scrittura:", repr(e))
