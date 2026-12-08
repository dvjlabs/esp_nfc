
from machine import Pin, I2C
import PN532
import time

# Inizializza il lettore NFC
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=100000)
nfc = PN532.PN532_I2C(i2c)
nfc.set_mode()

print("================================")
print("     CONTROLLO ACCESSI NFC")
print("================================")
print("Avvicina un dischetto NFC...")

ultimo_uid = None

while True:
    try:
        target = nfc.list_passive_target(timeout=1000)

        # Verifica che il tag sia stato letto correttamente
        if target is None or len(target) < 4:
            ultimo_uid = None
            time.sleep_ms(150)
            continue

        tg = target[0]
        uid = target[3]

        uid_hex = ":".join(
            "{:02X}".format(b) for b in uid
        )

        # Evita di ripetere la lettura dello stesso tag
        if uid_hex == ultimo_uid:
            time.sleep_ms(200)
            continue

        # Legge i blocchi 4 e 5
        dati = b""

        for blocco in (4, 5):
            nfc.mifare_classic_auth(
                uid,
                tg,
                [0xFF] * 6,
                PN532.A,
                blocco
            )

            dati += nfc.mifare_classic_read(tg, blocco)

        # Elimina i byte nulli finali
        testo = dati.split(b"\x00", 1)[0].decode("utf-8")

        # Interpreta il formato NOME=...;CLASSE=...
        campi = {}

        for elemento in testo.split(";"):
            if "=" in elemento:
                chiave, valore = elemento.split("=", 1)
                campi[chiave] = valore

        print("--------------------------------")
        print("UID:", uid_hex)
        print("Nome:", campi.get("NOME", "Non trovato"))
        print("Classe:", campi.get("CLASSE", "Non trovata"))
        print("--------------------------------")

        ultimo_uid = uid_hex

    except Exception as e:
        print("Errore di lettura:", repr(e))
        ultimo_uid = None
        time.sleep_ms(500)

    time.sleep_ms(150)
