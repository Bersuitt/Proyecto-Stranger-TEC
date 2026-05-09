# =============================================================================
# main.py  (firmware de la Raspberry Pi Pico W 2)
# Proyecto: StrangerTEC Morse Translator
# Curso: CE-1104 Fundamentos de Sistemas Computacionales
# Instituto Tecnológico de Costa Rica
# I Semestre 2026
#
# Descripción:
#   Este archivo contiene el firmware que corre dentro de la maqueta física.
#   Se ejecuta automáticamente cada vez que la Raspberry Pi Pico W se enciende,
#   porque MicroPython busca y ejecuta un archivo llamado exactamente "main.py".
#
#   El firmware hace tres cosas principales:
#     1. Controla los LEDs físicos de la maqueta (las 3 filas).
#     2. Lee el botón pulsador del Jugador B y decodifica código Morse.
#     3. Se comunica con la aplicación de la PC por cable USB (serial).
#
#   Lenguaje: MicroPython (versión especial de Python para microcontroladores)
#   Se carga en la Pico usando Thonny IDE.
#
# Cómo subir este archivo a la Pico:
#   1. Conectar la Pico por USB a la PC.
#   2. Abrir Thonny → seleccionar "MicroPython (Raspberry Pi Pico)".
#   3. Abrir este archivo.
#   4. File → Save as → "MicroPython device" → guardar como "main.py".
#   5. Presionar el botón verde ▶ para ejecutar.
#   6. En la consola debe aparecer: READY
#
# Diferencias entre MicroPython y Python regular:
#   - Se usa "machine" en vez de librerías de hardware de PC.
#   - No existe "time.sleep_ms()" en Python estándar, pero sí en MicroPython.
#   - Los módulos disponibles son más limitados (no hay tkinter, etc.).
#   - "_thread" existe pero es más limitado que "threading" de Python normal.
# =============================================================================

# ── Módulos de MicroPython ───────────────────────────────────────────────────
import machine    # para controlar los pines GPIO, PWM, etc.
import utime      # manejo de tiempo en MicroPython (como "time" en Python)
import sys        # para comunicación serial USB (stdin/stdout)
import select     # para leer del serial sin bloquearse
import _thread    # para ejecutar código en paralelo (hilo secundario)


# =============================================================================
# SECCIÓN 1 — CONFIGURACIÓN DE PINES GPIO
# =============================================================================
#
# Los pines GPIO (General Purpose Input/Output) son los conectores físicos
# de la Pico W que podemos controlar por software.
# Cada pin puede ser de entrada (leer un botón) o de salida (encender un LED).
#
# El número del GPIO NO necesariamente coincide con el número del pin físico.
# Por ejemplo, GP0 está en el pin físico número 1 de la Pico W.
# Ver el diagrama de pines de la Pico W (Figura 11 del proyecto).
#
# Convención de colores de cables recomendada:
#   Rojo   → VCC (alimentación)
#   Negro  → GND (tierra)
#   Verde  → señal de DATA/CLK de los registros
#   Amarillo → señales de LEDs directos
#   Azul   → botón y switch

# ── Registro U1 (74LS164) — Fila 1, posiciones 0 a 7 ─────────────────────
# El 74LS164 convierte una señal serial (bit por bit) en 8 salidas paralelas.
# Necesita dos señales: DATA (el bit que entra) y CLK (el reloj que lo mueve).
# Ver PASO 6 de la guía de soldadura para el detalle del pinout del CI.

U1_DATA = machine.Pin(0, machine.Pin.OUT)  # GP0 → Pin 1 y 2 del 74LS164 U1
U1_CLK  = machine.Pin(1, machine.Pin.OUT)  # GP1 → Pin 8 del 74LS164 U1

# ── Registro U2 (74LS164) — Fila 2, posiciones 0 a 7 ─────────────────────
U2_DATA = machine.Pin(2, machine.Pin.OUT)  # GP2 → Pin 1 y 2 del 74LS164 U2
U2_CLK  = machine.Pin(3, machine.Pin.OUT)  # GP3 → Pin 8 del 74LS164 U2

# ── GPIOs directos — Fila 1, posiciones 8 a 12 (letras Q, S, U, W, Y) ───
# Estas letras no entran en el registro de 8 bits, así que las controlamos
# directamente con un pin GPIO cada una.
ROW1_DIRECT = [
    machine.Pin(4,  machine.Pin.OUT),  # GP4  → LED posición 8  → letra Q
    machine.Pin(5,  machine.Pin.OUT),  # GP5  → LED posición 9  → letra S
    machine.Pin(6,  machine.Pin.OUT),  # GP6  → LED posición 10 → letra U
    machine.Pin(7,  machine.Pin.OUT),  # GP7  → LED posición 11 → letra W
    machine.Pin(8,  machine.Pin.OUT),  # GP8  → LED posición 12 → letra Y
]

# ── GPIOs directos — Fila 2, posiciones 8 a 12 (letras R, T, V, X, Z) ───
ROW2_DIRECT = [
    machine.Pin(9,  machine.Pin.OUT),  # GP9  → LED posición 8  → letra R
    machine.Pin(10, machine.Pin.OUT),  # GP10 → LED posición 9  → letra T
    machine.Pin(11, machine.Pin.OUT),  # GP11 → LED posición 10 → letra V
    machine.Pin(12, machine.Pin.OUT),  # GP12 → LED posición 11 → letra X
    machine.Pin(13, machine.Pin.OUT),  # GP13 → LED posición 12 → letra Z
]

# ── GPIOs directos — Fila 3 completa (dígitos 0-9, espacio, -, +) ────────
# La Fila 3 no tiene registro de corrimiento, todos son directos.
# Usamos None donde no hay pin disponible (conflicto con el buzzer o falta de GPIOs).
ROW3_PINS = [
    machine.Pin(14, machine.Pin.OUT),  # GP14 → posición 0  → carácter '0'
    machine.Pin(15, machine.Pin.OUT),  # GP15 → posición 1  → carácter '1'
    machine.Pin(16, machine.Pin.OUT),  # GP16 → posición 2  → carácter '2'
    machine.Pin(17, machine.Pin.OUT),  # GP17 → posición 3  → carácter '3'
    machine.Pin(18, machine.Pin.OUT),  # GP18 → posición 4  → carácter '4'
    machine.Pin(19, machine.Pin.OUT),  # GP19 → posición 5  → carácter '5'
    machine.Pin(20, machine.Pin.OUT),  # GP20 → posición 6  → carácter '6'
    machine.Pin(21, machine.Pin.OUT),  # GP21 → posición 7  → carácter '7'
    None,                              # posición 8 ('8') → GP22 ocupado por el buzzer
    machine.Pin(26, machine.Pin.OUT),  # GP26 → posición 9  → carácter '9'
    machine.Pin(27, machine.Pin.OUT),  # GP27 → posición 10 → espacio vacío (□)
    None,                              # posición 11 ('-') → GP28 ocupado por el botón
    None,                              # posición 12 ('+') → sin pin disponible
]

# ── Buzzer pasivo ─────────────────────────────────────────────────────────
# Un buzzer PASIVO necesita recibir una señal de onda cuadrada para sonar.
# Lo controlamos con PWM (Pulse Width Modulation), que genera esa señal.
# La frecuencia del PWM determina el tono del sonido.
# El esquemático del proyecto usa un SONALERT de 200Hz, así que usamos 200Hz.

BUZZER_PIN = machine.Pin(22, machine.Pin.OUT)

# Creamos el objeto PWM sobre el pin del buzzer
buzzer_pwm = machine.PWM(BUZZER_PIN)

# Apagamos el buzzer al inicio (duty_u16 = 0 significa 0% de ciclo de trabajo)
buzzer_pwm.duty_u16(0)

# ── Botón Morse (S1 en el esquemático) ───────────────────────────────────
# El botón es la entrada principal del Jugador B para ingresar código Morse.
# Configuramos el pin como ENTRADA con PULL_DOWN interno.
# Con PULL_DOWN:
#   - Botón NO presionado → el pin lee LOW (0V, valor lógico 0)
#   - Botón SÍ presionado → el pin lee HIGH (3.3V, valor lógico 1)
# Esto es lo opuesto al PULL_UP.

BUTTON = machine.Pin(28, machine.Pin.IN, machine.Pin.PULL_DOWN)

# ── Switch de modo (ON_OFF en el esquemático) ─────────────────────────────
# Este switch selecciona el modo de juego: Local (0) o Versus (1).
# También configurado con PULL_DOWN.

MODE_SWITCH = machine.Pin(14, machine.Pin.IN, machine.Pin.PULL_DOWN)
# NOTA: GP14 también lo usamos para LED de la Fila 3 posición 0 ('0').
# En este firmware, cuando leemos el switch al inicio, luego configuramos
# el pin como salida si estamos en modo local. Hay que tener cuidado
# de no leer el switch mientras se está controlando ese LED.

# ── LED incorporado de la Pico W ─────────────────────────────────────────
# La Pico W tiene un pequeño LED verde en la placa (en GP25).
# Lo usamos como indicador de estado (parpadea cuando está activo, etc.).

LED_BOARD = machine.Pin(25, machine.Pin.OUT)


# =============================================================================
# SECCIÓN 2 — TABLA DE CÓDIGO MORSE
# =============================================================================
#
# Esta es la misma tabla que está en game_logic.py de la PC.
# La repetimos aquí porque la Pico W no puede importar archivos de la PC.
# En MicroPython, cada archivo es independiente.

MORSE_CODE = {
    # Letras
    'A': '.-',    'B': '-...',  'C': '-.-.',  'D': '-..',
    'E': '.',     'F': '..-.',  'G': '--.',   'H': '....',
    'I': '..',    'J': '.---',  'K': '-.-',   'L': '.-..',
    'M': '--',    'N': '-.',    'O': '---',   'P': '.--.',
    'Q': '--.-',  'R': '.-.',   'S': '...',   'T': '-',
    'U': '..-',   'V': '...-',  'W': '.--',   'X': '-..-',
    'Y': '-.--',  'Z': '--..',
    # Números
    '1': '.----', '2': '..---', '3': '...--', '4': '....-',
    '5': '.....', '6': '-....', '7': '--...', '8': '---..',
    '9': '----.', '0': '-----',
    # Signos
    '+': '.-.-.',
    '-': '-....-',
}

# Tabla inversa: código Morse → carácter
# Ejemplo: REVERSE_MORSE['.-'] = 'A'
REVERSE_MORSE = {v: k for k, v in MORSE_CODE.items()}

# Definición de las filas del panel (mismo orden que la GUI)
ROW1_CHARS = ['A','C','E','G','I','K','M','O','Q','S','U','W','Y']
ROW2_CHARS = ['B','D','F','H','J','L','N','P','R','T','V','X','Z']
ROW3_CHARS = ['0','1','2','3','4','5','6','7','8','9',' ','-','+']

# Mapa rápido: dado un carácter, retorna (fila, posición)
# fila: 1 = Fila 1, 2 = Fila 2, 3 = Fila 3
# posición: 0 a 12
CHAR_POS = {}
for _i, _c in enumerate(ROW1_CHARS): CHAR_POS[_c] = (1, _i)
for _i, _c in enumerate(ROW2_CHARS): CHAR_POS[_c] = (2, _i)
for _i, _c in enumerate(ROW3_CHARS): CHAR_POS[_c] = (3, _i)


# =============================================================================
# SECCIÓN 3 — CONTROL DEL REGISTRO DE CORRIMIENTO 74LS164
# =============================================================================

def shift_out(data_pin, clk_pin, byte_val: int, num_bits: int = 8):
    """
    Envía 'num_bits' bits al registro de corrimiento 74LS164 por serial.

    El 74LS164 funciona así:
        - Tiene una entrada DATA (dato) y una entrada CLK (reloj).
        - Cada vez que CLK sube de LOW a HIGH (flanco ascendente),
          el registro "captura" el valor de DATA y lo mueve hacia adelante.
        - Lo que estaba en QA pasa a QB, QB a QC, ..., QG a QH.
        - El nuevo dato entra por QA.

    Para encender el LED de la posición P (0=QA, 7=QH):
        - Queremos que solo el bit P esté en HIGH.
        - Si enviamos primero los bits de mayor posición (MSB primero),
          el bit que enviamos ÚLTIMO termina en QA.
        - Por eso enviamos MSB primero (bit 7 a bit 0).

    Ejemplo: encender QD (posición 3 = letra 'G' en Fila 1):
        byte_val = 0b00001000 = 8
        Enviamos: bit7=0, bit6=0, bit5=0, bit4=0, bit3=1, bit2=0, bit1=0, bit0=0
        Después de 8 ciclos de CLK:
            QA = bit0 = 0
            QB = bit1 = 0
            QC = bit2 = 0
            QD = bit3 = 1  ← ¡este LED se enciende!
            QE = bit4 = 0
            QF = bit5 = 0
            QG = bit6 = 0
            QH = bit7 = 0

    Parámetros:
        data_pin: el pin GPIO de DATA
        clk_pin: el pin GPIO de CLK
        byte_val (int): el valor de 0 a 255 a enviar
        num_bits (int): cuántos bits enviar (normalmente 8)
    """
    for i in range(num_bits - 1, -1, -1):   # empezamos por el bit más alto (MSB)
        # Ponemos el bit correspondiente en el pin DATA
        # (byte_val >> i) desplaza para que el bit i quede en la posición 0
        # & 1 extrae solo ese bit (0 o 1)
        data_pin.value((byte_val >> i) & 1)

        # Generamos el pulso de reloj: subimos CLK y luego lo bajamos
        clk_pin.value(1)       # flanco ascendente → el registro captura el dato
        utime.sleep_us(1)      # esperamos 1 microsegundo (el CI necesita tiempo)
        clk_pin.value(0)       # bajamos CLK para el siguiente pulso
        utime.sleep_us(1)      # otro microsegundo de espera


# =============================================================================
# SECCIÓN 4 — CONTROL DE LOS LEDs DE CADA FILA
# =============================================================================

def set_row1_led(pos: int):
    """
    Enciende el LED de la Fila 1 en la posición 'pos' y apaga todos los demás.

    La Fila 1 tiene 13 LEDs (posiciones 0 a 12):
        Posiciones 0-7 → controladas por el registro U1 (74LS164)
        Posiciones 8-12 → controladas por GPIOs directos (ROW1_DIRECT)

    Parámetros:
        pos (int): la posición del LED a encender (0-12), o -1 para apagar todo
    """
    # Primero apagamos TODOS los GPIOs directos de esta fila
    # (para que no queden dos encendidos al mismo tiempo)
    for pin in ROW1_DIRECT:
        pin.value(0)   # 0 = LOW = LED apagado

    if pos < 0:
        # Si pos es -1, solo apagamos. Enviamos 0x00 al registro también.
        shift_out(U1_DATA, U1_CLK, 0x00, 8)
        return

    if pos < 8:
        # La posición está dentro del rango del registro (0-7)
        # Calculamos el byte: solo el bit en la posición 'pos' debe ser 1.
        # "1 << pos" es equivalente a 2^pos
        # Ejemplos:
        #   pos=0 → 1 << 0 = 0b00000001 → QA encendido
        #   pos=3 → 1 << 3 = 0b00001000 → QD encendido
        #   pos=7 → 1 << 7 = 0b10000000 → QH encendido
        byte_val = 1 << pos
        shift_out(U1_DATA, U1_CLK, byte_val, 8)

    else:
        # La posición es 8-12 → usamos GPIO directo
        # Primero enviamos 0x00 al registro para apagar posiciones 0-7
        shift_out(U1_DATA, U1_CLK, 0x00, 8)

        # Luego encendemos el GPIO directo correspondiente
        # pos=8 → ROW1_DIRECT[0] (que controla Q)
        # pos=9 → ROW1_DIRECT[1] (que controla S)
        # etc.
        ROW1_DIRECT[pos - 8].value(1)   # 1 = HIGH = LED encendido


def set_row2_led(pos: int):
    """
    Enciende el LED de la Fila 2 en la posición 'pos' y apaga los demás.

    Mismo funcionamiento que set_row1_led pero para la Fila 2.
    Usa el registro U2 y los pines ROW2_DIRECT.

    Parámetros:
        pos (int): posición 0-12, o -1 para apagar todo
    """
    # Apagamos todos los GPIOs directos de la Fila 2
    for pin in ROW2_DIRECT:
        pin.value(0)

    if pos < 0:
        shift_out(U2_DATA, U2_CLK, 0x00, 8)
        return

    if pos < 8:
        byte_val = 1 << pos
        shift_out(U2_DATA, U2_CLK, byte_val, 8)
    else:
        shift_out(U2_DATA, U2_CLK, 0x00, 8)
        ROW2_DIRECT[pos - 8].value(1)


def set_row3_led(pos: int):
    """
    Enciende el LED de la Fila 3 en la posición 'pos' y apaga los demás.

    La Fila 3 no tiene registro de corrimiento; todos los LEDs tienen
    su propio pin GPIO en ROW3_PINS.

    Algunas posiciones tienen None en ROW3_PINS porque sus pines están
    en conflicto con el buzzer o el botón. Esas posiciones simplemente
    no tienen LED físico en esta versión.

    Parámetros:
        pos (int): posición 0-12, o -1 para apagar todo
    """
    # Apagamos todos los pines de la Fila 3 que no son None
    for pin in ROW3_PINS:
        if pin is not None:
            pin.value(0)

    if pos < 0 or pos >= len(ROW3_PINS):
        return   # apagar todo o posición fuera de rango

    # Encendemos el pin de la posición solicitada (si existe)
    if ROW3_PINS[pos] is not None:
        ROW3_PINS[pos].value(1)
    # Si es None, simplemente no hacemos nada (sin error)


def clear_all_leds():
    """
    Apaga absolutamente todos los LEDs de las tres filas.
    Se llama al inicio, al resetear y entre caracteres.
    """
    set_row1_led(-1)   # -1 = apagar toda la fila
    set_row2_led(-1)
    set_row3_led(-1)


def show_char(ch: str):
    """
    Enciende el LED del carácter dado y apaga el resto.

    Determina en qué fila está el carácter usando el diccionario CHAR_POS,
    luego llama a la función correspondiente de control de fila.

    Solo puede haber UN LED encendido por fila a la vez.
    Cuando mostramos un carácter de la Fila 1, la Fila 2 y la Fila 3
    permanecen apagadas.

    Parámetros:
        ch (str): el carácter a mostrar, ej: 'A', '5', '+'
                  Si ch no existe en el panel, apaga todo.
    """
    # Convertimos a mayúscula (el panel solo tiene mayúsculas)
    # Tratamos el espacio como carácter especial (posición 10 de Fila 3)
    if ch and ch != ' ':
        ch = ch.upper()

    # Buscamos la fila y posición del carácter
    # Si no existe en CHAR_POS, retorna (0, -1)
    fila, pos = CHAR_POS.get(ch, (0, -1)) if ch else (0, -1)

    if fila == 1:
        # El carácter está en la Fila 1 → encendemos su LED y apagamos el resto
        set_row1_led(pos)
        set_row2_led(-1)    # apagar Fila 2
        set_row3_led(-1)    # apagar Fila 3

    elif fila == 2:
        set_row1_led(-1)
        set_row2_led(pos)
        set_row3_led(-1)

    elif fila == 3:
        set_row1_led(-1)
        set_row2_led(-1)
        set_row3_led(pos)

    else:
        # El carácter no existe en ninguna fila → apagamos todo
        clear_all_leds()


# =============================================================================
# SECCIÓN 5 — CONTROL DEL BUZZER
# =============================================================================
#
# El buzzer pasivo necesita una señal PWM para sonar.
# PWM (Pulse Width Modulation) genera una onda cuadrada de cierta frecuencia.
# La frecuencia determina el tono. Nosotros usamos 200Hz (como el SONALERT
# del esquemático original).
#
# duty_u16() controla el ciclo de trabajo (qué porcentaje del tiempo la
# señal está en HIGH):
#   duty_u16(0)     → 0% → silencio (buzzer apagado)
#   duty_u16(32768) → 50% → onda cuadrada al 50%, máximo volumen
#   duty_u16(65535) → 100% → continuo, no genera sonido

BUZZER_FREQ = 200   # Hz (200 ciclos por segundo = tono grave)

def buzzer_on():
    """Activa el buzzer con el tono configurado."""
    buzzer_pwm.freq(BUZZER_FREQ)    # establecemos la frecuencia
    buzzer_pwm.duty_u16(32768)      # 50% de ciclo de trabajo = máximo volumen

def buzzer_off():
    """Apaga el buzzer (silencio)."""
    buzzer_pwm.duty_u16(0)   # 0% de ciclo de trabajo = sin señal = silencio


# =============================================================================
# SECCIÓN 6 — VARIABLES DE TIEMPO PARA EL CÓDIGO MORSE
# =============================================================================
#
# La velocidad del código Morse se mide en "unidades".
# Todo lo demás se deriva de esa unidad:
#   Punto = 1 unidad
#   Raya  = 3 unidades
#   Silencio entre símbolos = 1 unidad
#   Silencio entre caracteres = 3 unidades
#   Silencio entre palabras = 7 unidades
#
# El juego ofrece dos velocidades:
#   Unidad A = 200 ms (más rápido)
#   Unidad B = 300 ms (más lento, más fácil de seguir)
#
# Guardamos el valor actual de la unidad en milisegundos.
# La PC puede cambiarlo enviando el comando "SPEED:A" o "SPEED:B".

UNIT_A_MS = 200   # 200 milisegundos
UNIT_B_MS = 300   # 300 milisegundos

unit_ms = UNIT_A_MS   # empezamos con velocidad A por defecto

# Umbrales para detectar puntos y rayas según el tiempo de presión del botón.
# Estos se ajustan automáticamente cuando cambia la velocidad.
# Punto: presión corta (hasta ~2 unidades)
# Raya:  presión larga (más de ~2 unidades)
DOT_MAX_MS  = 300    # ms → si la presión duró menos de esto, es punto
DASH_MIN_MS = 301    # ms → si la presión duró más de esto, es raya
CHAR_GAP_MS = 400    # ms → silencio para separar caracteres (2 unidades de A)
WORD_GAP_MS = 1000   # ms → silencio para separar palabras (5 unidades de A)
SUBMIT_MS   = 2500   # ms → silencio largo para enviar el mensaje completo


def update_thresholds():
    """
    Recalcula los umbrales de tiempo cada vez que cambia la velocidad.
    Se llama cuando la PC envía el comando "SPEED:A" o "SPEED:B".
    """
    global DOT_MAX_MS, DASH_MIN_MS, CHAR_GAP_MS, WORD_GAP_MS, SUBMIT_MS

    # Los umbrales se calculan en función de la unidad de tiempo actual
    # Damos un margen del 30% para tolerar variaciones manuales en la presión
    DOT_MAX_MS  = int(unit_ms * 1.8)   # hasta 1.8 unidades = punto
    DASH_MIN_MS = int(unit_ms * 2.2)   # más de 2.2 unidades = raya
    CHAR_GAP_MS = int(unit_ms * 2.0)   # 2 unidades de silencio = fin de carácter
    WORD_GAP_MS = int(unit_ms * 5.0)   # 5 unidades = fin de palabra
    SUBMIT_MS   = int(unit_ms * 12.0)  # 12 unidades = enviar mensaje completo


# =============================================================================
# SECCIÓN 7 — REPRODUCCIÓN DE FRASE EN LEDs Y BUZZER
# =============================================================================

def play_phrase(phrase: str):
    """
    Reproduce una frase completa en el panel de LEDs y el buzzer,
    siguiendo la temporización estándar del código Morse.

    Cada letra:
        1. Se notifica a la PC cuál letra se está mostrando.
        2. Se enciende su LED en la fila correspondiente.
        3. Se reproduce su código Morse con el buzzer y el LED onboard.
        4. Al terminar, el LED se apaga y se espera el silencio inter-char.

    Esta función BLOQUEA mientras se ejecuta (no retorna hasta terminar).
    Por eso la llamamos desde un hilo separado en el main loop.

    Parámetros:
        phrase (str): la frase a reproducir, ej: "SOS"
    """
    phrase = phrase.upper()   # nos aseguramos de que sea mayúscula

    # Separamos la frase en palabras para manejar los espacios entre ellas
    words = phrase.split(' ')

    for wi, word in enumerate(words):
        for ci, ch in enumerate(word):
            # Buscamos el código Morse de este carácter
            code = MORSE_CODE.get(ch, '')

            if not code:
                continue   # si el carácter no tiene código, lo saltamos

            # Notificamos a la PC qué carácter estamos mostrando.
            # Esto permite que la GUI sincronice el panel visual.
            serial_send(f"LED:{ch}")

            # Encendemos el LED del carácter en la maqueta
            show_char(ch)

            # Reproducimos el código Morse del carácter símbolo por símbolo
            for si, sym in enumerate(code):
                # Calculamos la duración: punto = 1 unidad, raya = 3 unidades
                if sym == '.':
                    dur = unit_ms           # punto: 1 unidad
                else:
                    dur = unit_ms * 3       # raya: 3 unidades

                # Encendemos el buzzer y el LED onboard durante la señal
                buzzer_on()
                LED_BOARD.value(1)    # LED verde de la Pico parpadea
                utime.sleep_ms(dur)   # esperamos la duración del símbolo

                # Apagamos al terminar el símbolo
                buzzer_off()
                LED_BOARD.value(0)

                # Silencio entre símbolos del mismo carácter (1 unidad)
                # Solo si NO es el último símbolo del carácter
                if si < len(code) - 1:
                    utime.sleep_ms(unit_ms)

            # Apagamos el LED del carácter al terminar de reproducirlo
            clear_all_leds()

            # Silencio entre caracteres distintos (3 unidades)
            # Solo si NO es el último carácter de la palabra
            if ci < len(word) - 1:
                utime.sleep_ms(unit_ms * 3)

        # Silencio entre palabras (7 unidades)
        # Solo si NO es la última palabra
        if wi < len(words) - 1:
            utime.sleep_ms(unit_ms * 7)


# =============================================================================
# SECCIÓN 8 — DECODIFICACIÓN MORSE POR BOTÓN (entrada del Jugador B)
# =============================================================================

def morse_input_loop(phrase: str) -> str:
    """
    Espera y procesa la entrada Morse del Jugador B a través del botón físico.

    Cómo funciona:
        - Mientras el botón NO está presionado, medimos el tiempo de silencio.
        - Cuando el botón se presiona, medimos cuánto tiempo dura.
        - Si duró poco → es un punto (.).
        - Si duró mucho → es una raya (-).
        - Después de un silencio corto (CHAR_GAP_MS) → fin del carácter.
        - Después de un silencio largo (WORD_GAP_MS) → fin de la palabra.
        - Después de un silencio muy largo (SUBMIT_MS) → enviar mensaje.

    El Jugador B debe terminar su mensaje con una pausa larga,
    o puede esperar a que el sistema detecte el SUBMIT_MS automáticamente.

    Parámetros:
        phrase (str): la frase objetivo (para mostrar en los LEDs mientras se espera)

    Retorna:
        str: el mensaje que ingresó el Jugador B, en mayúsculas
    """
    current_morse = ""   # acumula los puntos y rayas del carácter actual
                         # ej: "." → primer punto ingresado
                         #     ".-" → punto seguido de raya = letra 'A'

    message = ""         # acumula los caracteres ya decodificados
                         # ej: "" → "S" → "SO" → "SOS"

    # Guardamos el momento del último evento (presión o liberación del botón)
    # utime.ticks_ms() retorna el tiempo actual en milisegundos desde el inicio
    last_event_ms = utime.ticks_ms()

    while True:
        # ── El botón NO está presionado ───────────────────────────────────
        while BUTTON.value() == 0:
            now = utime.ticks_ms()

            # Calculamos cuánto tiempo ha pasado desde el último evento
            # utime.ticks_diff() maneja correctamente el desbordamiento del contador
            elapsed = utime.ticks_diff(now, last_event_ms)

            if current_morse and elapsed >= CHAR_GAP_MS:
                # ── Silencio suficiente para terminar el carácter actual ──
                # Decodificamos el símbolo Morse acumulado
                ch = REVERSE_MORSE.get(current_morse, '?')

                if ch and ch != '?':
                    message += ch              # añadimos el carácter al mensaje
                    serial_send(f"LED:{ch}")   # notificamos a la PC
                    show_char(ch)              # mostramos el LED
                    utime.sleep_ms(300)        # pausa visual breve
                    clear_all_leds()           # apagamos el LED
                else:
                    # Símbolo no reconocido → parpadeamos el LED onboard como aviso
                    LED_BOARD.value(1)
                    utime.sleep_ms(100)
                    LED_BOARD.value(0)

                current_morse = ""   # limpiamos para el siguiente carácter

            if elapsed >= SUBMIT_MS and message:
                # ── Silencio muy largo → enviar mensaje completo ──────────
                # El jugador dejó de teclear por suficiente tiempo
                serial_send(f"MSG:{message}")   # enviamos el mensaje a la PC
                return message                  # terminamos el loop

            utime.sleep_ms(10)   # esperamos 10ms antes de volver a revisar

        # ── El botón SÍ está presionado ───────────────────────────────────
        press_start = utime.ticks_ms()   # guardamos cuándo empezó la presión

        # Activamos el buzzer mientras el botón esté presionado
        # (retroalimentación auditiva para el jugador)
        buzzer_on()
        LED_BOARD.value(1)   # también encendemos el LED onboard

        # Esperamos hasta que el botón se suelte
        while BUTTON.value() == 1:
            utime.sleep_ms(5)   # polling cada 5ms (no bloqueante para otros eventos)

        # Calculamos cuánto duró la presión
        press_duration = utime.ticks_diff(utime.ticks_ms(), press_start)

        # Apagamos el buzzer y el LED al soltar el botón
        buzzer_off()
        LED_BOARD.value(0)

        # Actualizamos el tiempo del último evento
        last_event_ms = utime.ticks_ms()

        # Determinamos si fue punto o raya según la duración
        if press_duration <= DOT_MAX_MS:
            # Presión corta → punto
            current_morse += "."
            serial_send("DOT")   # notificamos a la PC (para el log)
        else:
            # Presión larga → raya
            current_morse += "-"
            serial_send("DASH")  # notificamos a la PC

        # Pequeña pausa para eliminar el rebote del botón (debounce)
        # Sin esto, una sola presión podría registrarse como múltiples
        utime.sleep_ms(20)


# =============================================================================
# SECCIÓN 9 — COMUNICACIÓN SERIAL CON LA PC
# =============================================================================
#
# Usamos la conexión USB para comunicarnos con la aplicación de la PC.
# En MicroPython, stdin y stdout por USB funcionan como un puerto serial.
# La PC usa pyserial para leer y escribir en ese puerto.
#
# Protocolo:
#   - Cada mensaje es una línea de texto terminada en '\n'.
#   - La PC envía comandos, la Pico responde con eventos.

def serial_send(msg: str):
    """
    Envía un mensaje a la PC por la conexión serial USB.

    Parámetros:
        msg (str): el mensaje a enviar, sin '\n' (lo agregamos aquí)
    """
    # sys.stdout.write() escribe por USB serial
    # '\n' es el terminador que le dice a la PC que el mensaje terminó
    sys.stdout.write(msg + "\n")


def serial_readline() -> str:
    """
    Lee una línea del serial USB sin bloquear el programa.

    La diferencia con leer directamente sys.stdin es que si no hay
    datos disponibles, no esperamos (no bloqueamos).
    Usamos select.poll() para verificar si hay datos antes de leer.

    Retorna:
        str: la línea leída (sin '\n'), o '' si no hay datos disponibles
    """
    poll = select.poll()
    poll.register(sys.stdin, select.POLLIN)   # queremos saber si hay datos para leer

    # poll.poll(0) revisa sin esperar (timeout=0 = no bloquear)
    events = poll.poll(0)

    if events:
        # Hay datos disponibles → leemos una línea completa
        line = sys.stdin.readline()
        return line.strip() if line else ''

    return ''   # no había datos


# =============================================================================
# SECCIÓN 10 — TEST DE INICIO (auto-test)
# =============================================================================

def startup_test():
    """
    Prueba todos los LEDs al encender la maqueta.

    Esto sirve para dos cosas:
        1. Verificar que todos los LEDs estén conectados correctamente.
        2. Dar una animación de inicio que se ve bien.

    Recorre todos los caracteres de las tres filas, enciende el LED
    brevemente y pasa al siguiente.
    Al terminar, da un pitido de confirmación.
    """
    # Encendemos cada LED brevemente en orden
    all_chars = ROW1_CHARS + ROW2_CHARS + ROW3_CHARS

    for ch in all_chars:
        show_char(ch)
        utime.sleep_ms(50)   # 50ms por LED

    # Apagamos todo al terminar la secuencia
    clear_all_leds()

    # Pitido doble de confirmación: "la maqueta está lista"
    for _ in range(2):
        buzzer_on()
        utime.sleep_ms(150)
        buzzer_off()
        utime.sleep_ms(100)


# =============================================================================
# SECCIÓN 11 — VARIABLES DE ESTADO GLOBAL
# =============================================================================
#
# Estas variables guardan el estado actual del sistema.
# Las usamos para coordinar entre el loop principal y el hilo secundario.

current_phrase = "SOS"   # la frase que el Jugador B debe reproducir en Morse
playing        = False   # True cuando play_phrase() está corriendo en el hilo
waiting_input  = False   # True cuando estamos esperando que el Jugador B ingrese


# =============================================================================
# SECCIÓN 12 — HILO SECUNDARIO para reproducción de frase
# =============================================================================
#
# El MicroPython de la Pico W tiene soporte básico para dos hilos (_thread).
# Usamos un segundo hilo para reproducir la frase en los LEDs/buzzer,
# mientras el hilo principal sigue leyendo comandos del serial.
# Sin esto, durante la reproducción no podríamos recibir nuevos comandos.

def play_thread_fn():
    """
    Función que corre en el hilo secundario.
    Reproduce la frase actual y marca playing=False al terminar.
    """
    global playing

    play_phrase(current_phrase)   # esto bloquea hasta terminar la frase
    playing = False               # marcamos que ya terminamos


# =============================================================================
# SECCIÓN 13 — BUCLE PRINCIPAL (main loop)
# =============================================================================

def main():
    """
    Función principal del firmware. Se ejecuta hasta que se apaga la Pico.

    El loop principal hace tres cosas en cada iteración:
        1. Verifica si llegó algún comando de la PC y lo procesa.
        2. Verifica si el botón fue presionado para iniciar la entrada Morse.
        3. Duerme 20ms para no consumir el procesador innecesariamente.
    """
    global current_phrase, unit_ms, playing, waiting_input

    # ── Inicialización ───────────────────────────────────────────────────
    clear_all_leds()   # apagamos todo por si quedó algo encendido
    buzzer_off()       # aseguramos silencio

    # Hacemos el auto-test de inicio
    startup_test()

    # Le avisamos a la PC que estamos listos para recibir comandos
    serial_send("READY")

    # ── Loop infinito ────────────────────────────────────────────────────
    while True:

        # ── Paso 1: Leer y procesar comandos del serial ──────────────────
        cmd = serial_readline()   # no bloquea si no hay datos

        if cmd:
            if cmd.startswith("PHRASE:"):
                # La PC nos envió una nueva frase para reproducir
                current_phrase = cmd[7:].strip().upper()

                # Si no estamos reproduciendo, iniciamos la reproducción
                # en el hilo secundario para no bloquear el main loop
                if not playing:
                    playing = True
                    _thread.start_new_thread(play_thread_fn, ())
                    # () = sin argumentos para play_thread_fn

            elif cmd.startswith("SPEED:"):
                # La PC nos envió una nueva velocidad
                speed = cmd[6:].strip()    # 'A' o 'B'
                unit_ms = UNIT_A_MS if speed == 'A' else UNIT_B_MS
                update_thresholds()        # recalculamos los umbrales del botón

            elif cmd.startswith("MODE:"):
                # Cambiamos el modo de juego (local o versus)
                # En esta versión básica lo guardamos pero no lo usamos
                pass

            elif cmd == "PING":
                # La PC verifica si seguimos conectados
                serial_send("PONG")

            elif cmd == "RESET":
                # Reiniciamos el estado del firmware
                clear_all_leds()
                buzzer_off()
                playing        = False
                waiting_input  = False
                current_phrase = ""

            elif cmd.startswith("SHOW:"):
                # La PC quiere ver un carácter específico (para debug)
                ch = cmd[5:].strip()
                show_char(ch)
                utime.sleep_ms(500)   # lo mostramos 500ms
                clear_all_leds()

        # ── Paso 2: Verificar si el Jugador B quiere ingresar ────────────
        # Si el botón se presiona, Y hay una frase activa, Y no estamos
        # reproduciendo la frase actualmente → iniciamos la entrada Morse
        if BUTTON.value() == 1 and current_phrase and not playing:
            # Avisamos a la PC que el Jugador B empezó a ingresar
            serial_send("MSG_START")

            # Entramos al loop de entrada Morse (bloquea hasta que termina)
            msg = morse_input_loop(current_phrase)

            # Enviamos el mensaje completo a la PC
            serial_send(f"MSG:{msg}")

        # ── Paso 3: Pequeña pausa ────────────────────────────────────────
        # Dormimos 20ms para no usar el 100% del procesador
        # (buena práctica en sistemas embebidos)
        utime.sleep_ms(20)


# =============================================================================
# PUNTO DE ENTRADA
# =============================================================================
#
# En MicroPython, cuando se ejecuta "main.py", todo el código que está
# fuera de funciones se ejecuta directamente. Sin embargo, es buena práctica
# llamar a main() desde aquí, para que todo el código quede organizado
# en funciones y sea más fácil de leer.

if __name__ == "__main__":
    main()
