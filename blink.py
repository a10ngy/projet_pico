from machine import Pin, PWM, UART, I2C
import time, random


# CONFIGURATION DE BASE

MODE = "A"   # "A" = générateur PWM, "B" = mesureur
BAUDRATE = 9600
UART_PORT = 0
PWM_PIN = 16
PWM_FREQ = 1000

# I2C (pour ADS1015 sur H8)
I2C_ID = 1
SCL_PIN = 15
SDA_PIN = 14
ADS1015_ADDR = 0x48  # Adresse du convertisseur ADC


#  INITIALISATION

uart = UART(UART_PORT, baudrate=BAUDRATE, tx=Pin(0), rx=Pin(1))

if MODE == "A":
    pwm = PWM(Pin(PWM_PIN))
    pwm.freq(PWM_FREQ)
    print("=== Démarrage Pico A (générateur PWM aléatoire) ===")
else:
    i2c = I2C(I2C_ID, scl=Pin(SCL_PIN), sda=Pin(SDA_PIN), freq=400000)
    print("=== Démarrage Pico B (mesure + comparaison) ===")


#  FONCTION DE LECTURE H8

def read_h8_voltage():
    """Lit la tension sur H8 (canal AIN2 du ADS1015)"""
    config = 0xE283  # canal AIN2, ±4.096V
    i2c.writeto_mem(ADS1015_ADDR, 0x01, config.to_bytes(2, 'big'))
    time.sleep_ms(10)
    data = i2c.readfrom_mem(ADS1015_ADDR, 0x00, 2)
    raw = int.from_bytes(data, 'big') >> 4
    if raw > 2047:
        raw -= 4096
    voltage = raw * 4.096 / 2048  # conversion en volts
    return voltage


#  MODE A — GÉNÉRATEUR PWM ALÉATOIRE

def mode_A():
    while True:
        # Génère un pourcentage aléatoire entre 10% et 90%
        pct = random.uniform(10, 90)
        duty_u16 = round(pct / 100 * 65535)
        pwm.duty_u16(duty_u16)

        # Affiche la valeur envoyée
        print("-" * 40)
        print(f"Consigne PWM envoyée : {pct:.1f}%")

        # Envoie le pourcentage au Pico B via UART
        uart.write(f"{pct:.1f}\n")

        # Attend la réponse du Pico B
        time.sleep(0.5)
        if uart.any():
            reponse = uart.readline().decode().strip()
            print(f"Erreur reçue du Pico B : {reponse}%")

        # Attente aléatoire entre 1 et 3 secondes avant la prochaine génération
        time.sleep(random.uniform(1, 3))


# MODE B — MESUREUR + COMPARAISON

def mode_B():
    while True:
        if uart.any():
            txt = uart.readline().decode().strip()
            try:
                pct_theorique = float(txt)  # ex: "45.0"
                v_mesuree = read_h8_voltage()
                pct_mesuree = v_mesuree * 100 / 3.3
                erreur = pct_theorique - pct_mesuree

                print("-" * 40)
                print(f"PWM reçu={pct_theorique:.1f}%, mesuré={pct_mesuree:.1f}%, erreur={erreur:.2f}%")

                # Renvoyer l’erreur au Pico A
                uart.write(f"{erreur:.2f}\n")

            except Exception as e:
                print("Erreur UART :", e)
        time.sleep(0.5)


#  EXÉCUTION DU PROGRAMME

if MODE == "A":
    mode_A()
else:
    mode_B()
