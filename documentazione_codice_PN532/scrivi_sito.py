
from machine import Pin, I2C
import PN532
import time

URL = "https://www.dvjlabs.org"

# Chiavi MIFARE Classic
KEY_DEFAULT = [0xFF] * 6
KEY_MAD = [0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5]
KEY_NDEF = [0xD3, 0xF7] * 3

# Inizializzazione
# from machine import Pin, I2C

scl = Pin(22, Pin.IN, Pin.PULL_UP)
sda = Pin(21, Pin.IN, Pin.PULL_UP)
i2c = I2C(0, scl=scl, sda=sda)
nfc = PN532.PN532_I2C(i2c)
nfc.set_mode()

print("SCRITTURA URL NDEF")
print("URL:", URL)
print("Avvicina il dischetto di PROVA...")

target = None

while target is None or len(target) < 4:
    target = nfc.list_passive_target(timeout=1000)
    if target is None or len(target) < 4:
        target = None
        time.sleep_ms(100)

tg = target[0]
uid = target[3]

print("UID:", ":".join("{:02X}".format(b) for b in uid))

def auth(block, key):
    nfc.mifare_classic_auth(uid, tg, key, PN532.A, block)

def write_block(block, data):
    if len(data) != 16:
        raise ValueError("Il blocco deve contenere 16 byte")
    nfc.mifare_classic_write(tg, block, data)

try:
    # Directory MAD del settore 0
    mad1 = bytes([
        0x14, 0x01,
        0x03, 0xE1, 0x03, 0xE1,
        0x03, 0xE1, 0x03, 0xE1,
        0x03, 0xE1, 0x03, 0xE1,
        0x03, 0xE1
    ])

    mad2 = bytes([0x03, 0xE1] * 8)

    # Prima scrive i blocchi directory con la chiave attuale
    for block, data in ((1, mad1), (2, mad2)):
        auth(block, KEY_DEFAULT)
        write_block(block, data)

    # Trailer settore 0: nuova chiave e permessi MAD
    trailer0 = bytes(
        KEY_MAD + [0x78, 0x77, 0x88, 0xC1] + [0xFF] * 6
    )
    auth(3, KEY_DEFAULT)
    write_block(3, trailer0)

    # Crea il record NDEF URI.
    # Il prefisso https:// è rappresentato dal byte 0x04.
    prefisso = "https://"
    resto = URL[len(prefisso):]

    if not URL.startswith(prefisso):
        raise ValueError("L'URL deve iniziare con https://")

    payload = bytes([0x04]) + resto.encode("utf-8")
    record = bytes([
        0xD1,       # Record URI, primo e ultimo
        0x01,       # Lunghezza tipo
        len(payload),
        0x55        # Tipo URI
    ]) + payload

    # TLV NDEF: due byte iniziali riservati, messaggio, terminatore
    messaggio = bytes([0x00, 0x00, 0x03, len(record)]) + record + bytes([0xFE])
    messaggio += bytes([0x00]) * (32 - len(messaggio))

    # Scrive i blocchi 4 e 5 del settore 1
    for i, block in enumerate((4, 5)):
        auth(block, KEY_DEFAULT)
        write_block(block, messaggio[i * 16:(i + 1) * 16])

    # Trailer settore 1: chiave NDEF e permessi standard
    trailer1 = bytes(
        KEY_NDEF + [0x7F, 0x07, 0x88, 0x40] + [0xFF] * 6
    )
    auth(7, KEY_DEFAULT)
    write_block(7, trailer1)

    print("Scrittura completata.")
    print("Rimuovi il tag e avvicinalo al telefono.")
    print("Il telefono dovrebbe proporre di aprire:")
    print(URL)

except Exception as e:
    print("ERRORE:", repr(e))
    print("Non ripetere la formattazione alla cieca.")
