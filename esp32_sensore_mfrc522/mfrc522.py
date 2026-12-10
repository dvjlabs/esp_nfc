# mfrc522.py - Libreria MicroPython per il chip RFID RC522
# Adatta per ESP32, Raspberry Pi Pico e altre schede con supporto SPI.

from machine import Pin
import time


class MFRC522:

    OK = 0
    NOTAGERR = 1
    ERR = 2

    REQIDL = 0x26
    REQALL = 0x52
    AUTHENT1A = 0x60
    AUTHENT1B = 0x61

    # Comandi del chip RC522
    CMD_IDLE = 0x00
    CMD_CALCCRC = 0x03
    CMD_TRANSCEIVE = 0x0C
    CMD_AUTHENT = 0x0E
    CMD_SOFTRESET = 0x0F

    # Registri del chip RC522
    CommandReg = 0x01
    ComIEnReg = 0x02
    DivIEnReg = 0x03
    ComIrqReg = 0x04
    DivIrqReg = 0x05
    ErrorReg = 0x06
    Status1Reg = 0x07
    Status2Reg = 0x08
    FIFODataReg = 0x09
    FIFOLevelReg = 0x0A
    WaterLevelReg = 0x0B
    ControlReg = 0x0C
    BitFramingReg = 0x0D
    CollReg = 0x0E
    ModeReg = 0x11
    TxModeReg = 0x12
    RxModeReg = 0x13
    TxControlReg = 0x14
    TxASKReg = 0x15
    TxSelReg = 0x16
    RxSelReg = 0x17
    RxThresholdReg = 0x18
    DemodReg = 0x19
    MifareReg = 0x1C
    SerialSpeedReg = 0x1F
    CRCResultRegM = 0x21
    CRCResultRegL = 0x22
    ModWidthReg = 0x24
    RFCfgReg = 0x26
    GsNReg = 0x27
    CWGsPReg = 0x28
    ModGsPReg = 0x29
    TModeReg = 0x2A
    TPrescalerReg = 0x2B
    TReloadRegH = 0x2C
    TReloadRegL = 0x2D
    TCounterValueRegH = 0x2E
    TCounterValueRegL = 0x2F
    VersionReg = 0x37

    # Valori noti di VersionReg (chip originali e cloni)
    VERSIONI = {
        0x88: "clone FM17522",
        0x90: "MFRC522 v0.0",
        0x91: "MFRC522 v1.0",
        0x92: "MFRC522 v2.0",
        0x12: "clone (chip contraffatto)",
        0xB2: "clone FM17522E",
    }

    def __init__(self, spi, gpioCs, gpioRst):
        self.spi = spi
        self.cs = Pin(gpioCs, Pin.OUT, value=1)
        self.rst = Pin(gpioRst, Pin.OUT, value=1)
        self.init()

    def _wreg(self, reg, val):
        self.cs.value(0)
        self.spi.write(bytes([(reg << 1) & 0x7E, val & 0xFF]))
        self.cs.value(1)

    def _rreg(self, reg):
        self.cs.value(0)
        self.spi.write(bytes([((reg << 1) & 0x7E) | 0x80]))
        val = self.spi.read(1)
        self.cs.value(1)
        return val[0]

    def _set_bit_mask(self, reg, mask):
        self._wreg(reg, self._rreg(reg) | mask)

    def _clear_bit_mask(self, reg, mask):
        self._wreg(reg, self._rreg(reg) & (~mask & 0xFF))

    def version(self):
        """Legge VersionReg: 0x91/0x92 = chip originale, 0x00/0xFF = nessuna risposta."""
        return self._rreg(self.VersionReg)

    def reset(self):
        """Soft reset: il chip riparte e rimette tutti i registri ai valori di fabbrica."""
        self._wreg(self.CommandReg, self.CMD_SOFTRESET)
        # Durante il reset il bit PowerDown (bit 4) resta a 1: aspetta che torni a 0
        for _ in range(3):
            time.sleep_ms(50)
            if not (self._rreg(self.CommandReg) & 0x10):
                break

    def init(self):
        # Reset hardware. Dopo che RST torna alto l'oscillatore a quarzo
        # deve ripartire: finché non è stabile il chip ignora i comandi SPI,
        # quindi senza questa attesa la configurazione qui sotto va persa
        # (antenna spenta = nessun tag rilevato).
        self.rst.value(0)
        time.sleep_ms(1)
        self.rst.value(1)
        time.sleep_ms(50)

        v = self.version()
        if v in (0x00, 0xFF):
            raise OSError(
                "RC522 non risponde (VersionReg = 0x{:02X}): controlla "
                "collegamenti SPI (SCK, MOSI, MISO), SDA/CS, RST e "
                "alimentazione a 3.3V".format(v)
            )

        self.reset()

        # Timer interno: circa 15 ms di attesa massima della risposta del tag
        self._wreg(self.TModeReg, 0x8D)
        self._wreg(self.TPrescalerReg, 0x3E)
        self._wreg(self.TReloadRegL, 30)
        self._wreg(self.TReloadRegH, 0)
        self._wreg(self.TxASKReg, 0x40)   # modulazione 100% ASK (richiesta da MIFARE)
        self._wreg(self.ModeReg, 0x3D)    # CRC con valore iniziale 0x6363

        self.antenna_on()

    def antenna_on(self, on=True):
        if on:
            if (self._rreg(self.TxControlReg) & 0x03) != 0x03:
                self._set_bit_mask(self.TxControlReg, 0x03)
        else:
            self._clear_bit_mask(self.TxControlReg, 0x03)

    def _tocard(self, cmd, send_data):
        back_data = []
        back_bits = 0
        irq_en = 0x00
        wait_irq = 0x00

        if cmd == self.CMD_AUTHENT:
            irq_en = 0x12
            wait_irq = 0x10        # IdleIRq
        elif cmd == self.CMD_TRANSCEIVE:
            irq_en = 0x77
            wait_irq = 0x30        # RxIRq | IdleIRq

        self._wreg(self.ComIEnReg, irq_en | 0x80)
        self._wreg(self.ComIrqReg, 0x7F)             # azzera le interruzioni
        self._set_bit_mask(self.FIFOLevelReg, 0x80)  # svuota la FIFO

        self._wreg(self.CommandReg, self.CMD_IDLE)

        for b in send_data:
            self._wreg(self.FIFODataReg, b)

        self._wreg(self.CommandReg, cmd)

        if cmd == self.CMD_TRANSCEIVE:
            self._set_bit_mask(self.BitFramingReg, 0x80)  # StartSend

        # Aspetta la risposta del tag (wait_irq) oppure lo scadere
        # del timer interno (bit 0x01 = nessun tag ha risposto).
        # La scadenza in ms protegge da un chip che non risponde affatto.
        scadenza = time.ticks_add(time.ticks_ms(), 50)
        risposta = False
        while True:
            n = self._rreg(self.ComIrqReg)
            if n & (wait_irq | 0x01):
                risposta = True
                break
            if time.ticks_diff(scadenza, time.ticks_ms()) <= 0:
                break

        self._clear_bit_mask(self.BitFramingReg, 0x80)

        if not risposta:
            return self.ERR, back_data, back_bits

        if self._rreg(self.ErrorReg) & 0x1B:   # BufferOvfl, CollErr, ParityErr, ProtocolErr
            return self.ERR, back_data, back_bits

        if not (n & wait_irq):                 # è scaduto solo il timer
            return self.NOTAGERR, back_data, back_bits

        if cmd == self.CMD_TRANSCEIVE:
            n = self._rreg(self.FIFOLevelReg)
            last_bits = self._rreg(self.ControlReg) & 0x07
            if last_bits != 0:
                back_bits = (n - 1) * 8 + last_bits
            else:
                back_bits = n * 8

            if n == 0:
                n = 1
            if n > 64:
                n = 64

            for _ in range(n):
                back_data.append(self._rreg(self.FIFODataReg))

        return self.OK, back_data, back_bits

    def request(self, mode):
        self._wreg(self.BitFramingReg, 0x07)
        (status, back_data, back_bits) = self._tocard(self.CMD_TRANSCEIVE, [mode])
        if (status != self.OK) or (back_bits != 0x10):
            status = self.ERR
        return status, back_bits

    def anticoll(self):
        """Restituisce (status, uid): uid sono 4 byte di UID + 1 byte di controllo (BCC)."""
        self._wreg(self.BitFramingReg, 0x00)
        ser_num_check = 0
        ser_num = [0x93, 0x20]

        (status, back_data, back_bits) = self._tocard(self.CMD_TRANSCEIVE, ser_num)

        if status == self.OK:
            if len(back_data) == 5:
                for i in range(4):
                    ser_num_check ^= back_data[i]
                if ser_num_check != back_data[4]:
                    status = self.ERR
            else:
                status = self.ERR
        return status, back_data

    # ------------------------------------------------------------------
    # Funzioni per MIFARE Classic (selezione, autenticazione, lettura, scrittura)
    # ------------------------------------------------------------------

    def _crc(self, data):
        """Calcola il CRC_A (2 byte) con il coprocessore del chip."""
        self._wreg(self.CommandReg, self.CMD_IDLE)
        self._wreg(self.DivIrqReg, 0x04)             # azzera CRCIRq
        self._set_bit_mask(self.FIFOLevelReg, 0x80)  # svuota la FIFO
        for b in data:
            self._wreg(self.FIFODataReg, b)
        self._wreg(self.CommandReg, self.CMD_CALCCRC)
        scadenza = time.ticks_add(time.ticks_ms(), 50)
        while not (self._rreg(self.DivIrqReg) & 0x04):
            if time.ticks_diff(scadenza, time.ticks_ms()) <= 0:
                raise OSError("RC522: calcolo del CRC non completato")
        self._wreg(self.CommandReg, self.CMD_IDLE)
        return [self._rreg(self.CRCResultRegL), self._rreg(self.CRCResultRegM)]

    def select_tag(self, uid):
        """
        Seleziona il tag con l'UID ottenuto da anticoll() (5 byte).
        Restituisce OK o ERR. In self.sak resta il tipo di tag (0x08 = MIFARE Classic 1K).
        """
        self._wreg(self.BitFramingReg, 0x00)
        buf = [0x93, 0x70] + list(uid[:5])
        buf += self._crc(buf)
        (status, back_data, back_bits) = self._tocard(self.CMD_TRANSCEIVE, buf)
        if status == self.OK and back_bits == 0x18:
            self.sak = back_data[0]
            return self.OK
        return self.ERR

    def auth(self, mode, addr, key, uid):
        """
        Autenticazione MIFARE sul settore che contiene il blocco addr.
        mode = AUTHENT1A (chiave A) o AUTHENT1B (chiave B), key = 6 byte.
        Restituisce OK solo se il chip conferma la cifratura attiva.
        """
        buf = [mode, addr] + list(key) + list(uid[:4])
        status = self._tocard(self.CMD_AUTHENT, buf)[0]
        if status == self.OK and (self._rreg(self.Status2Reg) & 0x08):
            return self.OK
        return self.ERR

    def stop_crypto1(self):
        """Termina la comunicazione cifrata (da fare prima di cambiare tag)."""
        self._clear_bit_mask(self.Status2Reg, 0x08)

    def halt(self):
        """Mette il tag in HALT: risponderà di nuovo solo a REQALL."""
        self._wreg(self.BitFramingReg, 0x00)
        buf = [0x50, 0x00]
        buf += self._crc(buf)
        self._tocard(self.CMD_TRANSCEIVE, buf)   # il tag non risponde: è normale

    def read(self, addr):
        """Legge un blocco da 16 byte (serve l'autenticazione). Restituisce bytes o None."""
        self._wreg(self.BitFramingReg, 0x00)
        buf = [0x30, addr]
        buf += self._crc(buf)
        (status, back_data, back_bits) = self._tocard(self.CMD_TRANSCEIVE, buf)
        # Risposta: 16 byte di dati + 2 byte di CRC
        if status != self.OK or len(back_data) != 18:
            return None
        if self._crc(back_data[:16]) != back_data[16:18]:
            return None
        return bytes(back_data[:16])

    def write(self, addr, data):
        """Scrive 16 byte in un blocco (serve l'autenticazione). Restituisce OK o ERR."""
        if len(data) != 16:
            raise ValueError("Un blocco MIFARE contiene esattamente 16 byte")
        self._wreg(self.BitFramingReg, 0x00)

        # 1) comando di scrittura: il tag risponde con un ACK da 4 bit (0x0A)
        buf = [0xA0, addr]
        buf += self._crc(buf)
        (status, back_data, back_bits) = self._tocard(self.CMD_TRANSCEIVE, buf)
        if status != self.OK or back_bits != 4 or (back_data[0] & 0x0F) != 0x0A:
            return self.ERR

        # 2) i 16 byte da scrivere: il tag conferma con un altro ACK
        buf = list(data)
        buf += self._crc(buf)
        (status, back_data, back_bits) = self._tocard(self.CMD_TRANSCEIVE, buf)
        if status != self.OK or back_bits != 4 or (back_data[0] & 0x0F) != 0x0A:
            return self.ERR
        return self.OK
