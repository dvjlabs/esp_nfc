#import csv
from machine import Pin, I2C
import PN532
import time
from machine import Pin,PWM
import math
import network
import requests
import random
# l'opzione network.STA_IF crea una interfaccia in grado di connettersi ad una rete Wifi
wlan = network.WLAN(network.STA_IF)

# attiva l'interfaccia
wlan.active(True)

# connette l'interfaccia WLAN alla rete Wifi PIPPO con chiave PAPERINO
wlan.connect('DevicesDaVinci', '123stella!')

while not wlan.isconnected():
    print("waiting for connection...")
    time.sleep(2)
    break

print("Connected!")
print(wlan.ifconfig())
#+*************************************************************************+


lista_UID = ['90:7F:DC:36','40:EC:DB:36', 'C0:1B:DE:36', '40:F0:DB:36', '80:CD:DE:36', '80:83:DC:36', 'F0:66:DD:36', '20:17:DB:36', '30:13:DB:36', 'C0:17:DE:36', 'C0:1F:DE:36', 'D0:1F:DE:36', '40:F8:DB:36', 'F0:6A:DD:36', '00:63:DD:36', '20:1B:DB:36', '80:C9:DE:36', '00:6B:DD:36', '00:67:DD:36', 'D0:1B:DE:36', '90:CD:DE:36']

# Chiavi conosciute del settore 1
KEY_DEFAULT = [0xFF] * 6        # chiave di fabbrica (dischetti di scrivi_nome.py)
KEY_NDEF = [0xD3, 0xF7] * 3     # chiave dopo scrivi_sito.py
CHIAVI = (KEY_DEFAULT, KEY_NDEF)

buzzer = Pin(33,Pin.OUT)

buzzer.off()

# Inizializza il lettore NFC
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=100000)
nfc = PN532.PN532_I2C(i2c)
nfc.set_mode()

def autentica(tg, uid):
    """
    Prova le chiavi conosciute sul settore 1 (blocchi 4, 5, 6).
    Restituisce (tg, chiave) se una chiave funziona, (tg, None) se nessuna funziona.
    Dopo un'autenticazione fallita il tag smette di rispondere
    finchÃ© non viene selezionato di nuovo: per questo lo riseleziona.
    """
    for chiave in CHIAVI:
        try:
            nfc.mifare_classic_auth(uid, tg, chiave, PN532.A, 4)
            return tg, chiave
        except OSError:
            target = nfc.list_passive_target(timeout=500)
            if not target or len(target) < 4 or target[3] != uid:
                raise OSError("Dischetto rimosso durante la lettura")
            tg = target[0]
    return tg, None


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

        tg, chiave = autentica(tg, uid)
        print(chiave)
        if chiave is None:
            print("--------------------------------")
            print("UID:", uid_hex)
            print("Chiave sconosciuta: dischetto non programmato da questo progetto")
            print("--------------------------------")
            ultimo_uid = uid_hex
            continue

        # Legge i blocchi 4 e 5 (un'autenticazione vale per tutto il settore)
        dati = b""

        for blocco in (4, 5):
            dati += nfc.mifare_classic_read(tg, blocco)

        # Elimina i byte nulli finali
        testo = dati.split(b"\x00", 1)[0].decode("utf-8")

        # Interpreta il formato NOME=...;CLASSE=...
        campi = {}

        for elemento in testo.split(";"):
            if "=" in elemento:
                chiave_campo, valore = elemento.split("=", 1)
                campi[chiave_campo] = valore

        print("--------------------------------")
        print("UID:", uid_hex)

        if chiave == KEY_NDEF and "NOME" not in campi:
            print("Dischetto con URL (scritto da scrivi_sito.py): nessun nome registrato")
        else:
            #print("Nome:", campi.get("NOME", "Non trovato"))
            #print("Classe:", campi.get("CLASSE", "Non trovata"))
# CONTROLLO DEL TAG PER VEDERE SE L'ALUNNO FREQUENTA UNA CLASSE PRESENTE NELLA SCUOLA

            if uid_hex in lista_UID:
                led = Pin(18, Pin.OUT)
                led.off()
                led.on()
#                print(f'{campi.get("NOME", "Sconosciuto")} entra in classe')
                
                buzzer.on()
                time.sleep(1)
                buzzer.off()
                time.sleep(1)  

                led.off()
                
                IP_DEL_PC = "192.168.110.111" # Ad esempio...

                URL_di_INVIO = f"http://{IP_DEL_PC}:5000/accesso/{uid_hex}/INFO1"

#				visualizza l'URL di invio per capire cosa stai facendo...
                print("URL:", URL_di_INVIO)

#				poi invia tutto!
                resp = requests.get(URL_di_INVIO)
                print('Response content:', resp.text)
                
            else:
                led = Pin(19, Pin.OUT)
#                led.off()
#                led.on()
#                print(f'{campi.get("NOME", "Sconosciuto")} hai sbagliato scuola')
                
                for x in range(0, 12):
                    buzzer.on()
                    time.sleep(0.025)
                    buzzer.off()
                    time.sleep(0.025)
                    time.sleep(0.01)
                    IP_DEL_PC = "192.168.110.111" # Ad esempio...
                    URL_di_INVIO = f"http://{IP_DEL_PC}:5000/accesso/{uid_hex}/INFO1"
                    resp = requests.get(URL_di_INVIO)
                led.off()
        print("--------------------------------")

        ultimo_uid = uid_hex

    except Exception as e:
        print("Errore di lettura:", repr(e))
        ultimo_uid = None
        time.sleep_ms(500)

    time.sleep_ms(15)