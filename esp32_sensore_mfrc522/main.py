import machine
import time
from mfrc522 import MFRC522
import urequests
import network

# ----------------------------------------------------------------
def accesso_negato():
    for i in range(3):
        rosso.value(True)
        for t in range(4):
            buzz.value(True)
            time.sleep_ms(30)
            buzz.value(False)
            time.sleep_ms(30)
        rosso.value(False)
        time.sleep_ms(70)

def accesso_consentito():
    verde.value(1)
    buzz.value(1)
    time.sleep(1)
    buzz.value(0)
    verde.value(0)
    
# --------------------------------------------------------------------------------------------------------

def accesso_wifi():
    # l'opzione network.STA_IF crea una interfaccia in grado di connettersi ad una rete Wifi
    wlan = network.WLAN(network.STA_IF)
    print("wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww")
    
    if wlan.isconnected():
        return "ciaone"
    
    # attiva l'interfaccia
    wlan.active(True)

    # connette l'interfaccia WLAN alla rete Wifi PIPPO con chiave PAPERINO
    wlan.connect('DevicesDaVinci', '123stella!')

    while not wlan.isconnected():
        print("waiting for connection...")
        time.sleep(1)

    print("Connected!")
    print(wlan.ifconfig())
    return "ok"

def invio_dati(uid):
    urequests.get(f"http://192.168.110.111:5000/accesso/{uid}/A18")

# --------------------------------------------------------------------------------------------------------
buzz = machine.Pin( 33, machine.Pin.OUT)
rosso=machine.Pin( 15, machine.Pin.OUT)
verde=machine.Pin( 17, machine.Pin.OUT)
rosso.value(0)
verde.value(0)
buzz.value(0)
time.sleep_ms(500)
# --------------------------------------------------------------------------------------------------------

lista_UID = ['90:7F:DC:36','40:EC:DB:36', 'C0:1B:DE:36', '40:F0:DB:36', '80:CD:DE:36', '80:83:DC:36', 'F0:66:DD:36', '20:17:DB:36', '30:13:DB:36', 'C0:17:DE:36', 'C0:1F:DE:36', 'D0:1F:DE:36', '40:F8:DB:36', 'F0:6A:DD:36', '00:63:DD:36', '20:1B:DB:36', '80:C9:DE:36', '00:6B:DD:36', '00:67:DD:36', 'D0:1B:DE:36', '90:CD:DE:36']

# --------------------------------------------------------------------------------------------------------

# Definizione dei pin specifici per ESP32 (Bus VSPI)
sck_pin = 18
mosi_pin = 23
miso_pin = 19
sda_pin = 21  # GPIO per il Chip Select (CS): sul modulo RC522 si chiama SDA
rst_pin = 22  # GPIO per il Reset (RST)

# Inizializzazione dell'interfaccia SPI hardware su ESP32
# Su ESP32 l'ID 2 è il bus VSPI (pin 18, 23, 19); l'ID 1 è HSPI
spi = machine.SPI(
    2,
    baudrate=1000000,
    polarity=0,
    phase=0,
    sck=machine.Pin(sck_pin),
    mosi=machine.Pin(mosi_pin),
    miso=machine.Pin(miso_pin)
)

#Inizializzazione del lettore RC522
#(se il chip non risponde viene sollevato un errore che indica di controllare i fili)
reader = MFRC522(spi, gpioCs=sda_pin, gpioRst=rst_pin)

versione = reader.version()

accesso_wifi()
    
time.sleep(2)


print("-" * 40)
print("Chip: 0x{:02X} ({})".format(versione, reader.VERSIONI.get(versione, "sconosciuto")))
print("Lettore RC522 pronto su ESP32!")
print("Avvicina un tag, una tessera o un portachiavi...")
print("Premi CTRL+C nella console per fermare lo script.")
print("-" * 40)

    
try:
    
    
    while True:
        # Verifica la presenza di una tessera nel raggio d'azione
        (status, tag_type) = reader.request(reader.REQIDL)

        # Se una tessera risponde, esegui l'anticollisione per prelevare l'UID
        if status == reader.OK:
            (status, uid) = reader.anticoll()
            

            if status == reader.OK:
                # anticoll() restituisce 4 byte di UID + 1 byte di controllo: teniamo i primi 4
                uid_str = ":".join(["{:02X}".format(x) for x in uid[:4]])

                print("[{}] Tag Rilevato! -> UID: {}".format(time.ticks_ms(), uid_str))

                if uid_str in lista_UID:
                    accesso_consentito()
                    invio_dati(uid_str)
                else:
                    accesso_negato()

                # Pausa di 3 secondi per evitare letture continue dello stesso tag
                time.sleep(3)
                print("In attesa di un nuovo tag...")

        # Piccolissima pausa per non saturare la CPU dell'ESP32
        time.sleep(0.1)

except KeyboardInterrupt:
    print("\n[INFO] Script interrotto dall'utente.")
