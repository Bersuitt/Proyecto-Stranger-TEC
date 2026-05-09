# =============================================================================
# game_logic.py
# Proyecto: StrangerTEC Morse Translator
# Curso: CE-1104 Fundamentos de Sistemas Computacionales
# Instituto Tecnológico de Costa Rica
# I Semestre 2026
#
# Descripción:
#   Este archivo contiene toda la lógica "de fondo" del juego.
#   No tiene nada visual, solo maneja los datos:
#     - La tabla del código Morse (qué letras corresponden a qué señales)
#     - Cómo están distribuidos los LEDs en la maqueta (filas y posiciones)
#     - Cómo se decodifica lo que el jugador ingresa
#     - Cómo se calcula el puntaje
#     - Cómo se controlan los tiempos del Morse
#
#   Lo separamos de main.py para que sea más fácil de leer y mantener.
#   Si hay un error en el puntaje, se busca aquí. Si hay un error visual,
#   se busca en main.py. Así cada archivo tiene una sola responsabilidad.
# =============================================================================

import random  # lo usamos para escoger frases al azar en cada ronda


# =============================================================================
# SECCIÓN 1 — DISTRIBUCIÓN FÍSICA DE LOS LEDs EN LA MAQUETA
# =============================================================================
#
# En la maqueta hay 3 filas de LEDs, igual que en la serie Stranger Things
# donde Joyce Byers pone el alfabeto en la pared.
#
# El sistema funciona como un tablero de Battleship:
#   - La FILA indica si el carácter es letra impar, letra par, o número/signo.
#   - La POSICIÓN (columna) dentro de esa fila indica cuál carácter es.
#   - Solo UN LED puede estar encendido por fila a la vez.
#
# Ejemplo: para mostrar la letra "G":
#   → Está en la Fila 1, posición 3
#   → Se enciende el LED 3 de la Fila 1 y los demás se apagan
#
# Esto se parece a cómo funciona una pantalla de 7 segmentos, pero en vez
# de segmentos, tenemos posiciones en una fila.

# Fila 1: letras A, C, E, G, I, K, M, O, Q, S, U, W, Y
# Son las letras del alfabeto en posiciones 0, 2, 4, 6... (índices pares)
# Hay 13 LEDs en total para esta fila.
# El LED en posición 0 representa la A, el de posición 1 la C, etc.
ROW1 = ['A', 'C', 'E', 'G', 'I', 'K', 'M', 'O', 'Q', 'S', 'U', 'W', 'Y']

# Fila 2: letras B, D, F, H, J, L, N, P, R, T, V, X, Z
# Son las letras del alfabeto en posiciones 1, 3, 5, 7... (índices impares)
# También tiene 13 LEDs.
ROW2 = ['B', 'D', 'F', 'H', 'J', 'L', 'N', 'P', 'R', 'T', 'V', 'X', 'Z']

# Fila 3: dígitos del 0 al 9, más un espacio vacío (posición sin carácter),
# el signo menos (-) y el signo más (+).
# El espacio vacío en posición 10 es una posición del panel que no tiene
# letra asignada en la maqueta física, pero igual ocupa un lugar.
ROW3 = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', ' ', '-', '+']

# Juntamos las tres filas en una lista para poder recorrerlas fácilmente
# cuando necesitemos, por ejemplo, hacer el auto-test de inicio.
ALL_ROWS = [ROW1, ROW2, ROW3]

# -----------------------------------------------------------------------
# Diccionario inverso: dado un carácter, ¿en qué fila y posición está?
# -----------------------------------------------------------------------
# Esto nos evita tener que buscar con un for cada vez que queremos saber
# dónde está un carácter. En vez de eso, preguntamos directamente:
#   CHAR_TO_POS['G'] → (1, 3)   ← fila 1, posición 3
#   CHAR_TO_POS['B'] → (2, 0)   ← fila 2, posición 0
#   CHAR_TO_POS['5'] → (3, 5)   ← fila 3, posición 5
#
# La fila usa números 1, 2 y 3 (no 0, 1, 2) para que sea más intuitivo.

CHAR_TO_POS: dict[str, tuple[int, int]] = {}  # empieza vacío

# Llenamos el diccionario recorriendo cada fila
for _pos, _ch in enumerate(ROW1):
    CHAR_TO_POS[_ch] = (1, _pos)   # fila 1

for _pos, _ch in enumerate(ROW2):
    CHAR_TO_POS[_ch] = (2, _pos)   # fila 2

for _pos, _ch in enumerate(ROW3):
    CHAR_TO_POS[_ch] = (3, _pos)   # fila 3

# Borramos las variables temporales del loop para no contaminar el espacio
# de nombres del módulo (buena práctica)
del _pos, _ch


def get_led_position(char: str) -> tuple[int, int]:
    """
    Función auxiliar: dado un carácter, retorna su (fila, posición).

    Parámetros:
        char (str): el carácter a buscar, por ejemplo 'A', '3', '-'

    Retorna:
        (fila, posición) donde fila es 1, 2 o 3 y posición es 0 a 12.
        Si el carácter no existe en el panel, retorna (0, -1).

    Ejemplos:
        get_led_position('A') → (1, 0)
        get_led_position('Z') → (2, 12)
        get_led_position('?') → (0, -1)   ← no existe en el panel
    """
    # Convertimos a mayúscula porque el panel solo tiene mayúsculas.
    # El .get() con default (0, -1) evita un KeyError si el char no existe.
    return CHAR_TO_POS.get(char.upper(), (0, -1))


# =============================================================================
# SECCIÓN 2 — LÓGICA DE LOS REGISTROS DE CORRIMIENTO 74LS164
# =============================================================================
#
# Los registros 74LS164 son circuitos integrados que convierten una señal
# serial (bit por bit) en 8 salidas paralelas. Los usamos porque el Pico W
# no tiene suficientes pines para controlar todos los LEDs directamente.
#
# Con solo 2 pines (DATA y CLK) podemos controlar 8 LEDs.
# El Pico envía los bits uno por uno, y el registro los "memoriza" y
# los saca todos al mismo tiempo en sus 8 salidas (QA a QH).
#
# Tenemos 2 registros:
#   U1 → controla las posiciones 0-7 de la Fila 1 (letras A,C,E,G,I,K,M,O)
#   U2 → controla las posiciones 0-7 de la Fila 2 (letras B,D,F,H,J,L,N,P)
#
# Las posiciones 8-12 de cada fila se controlan con GPIOs directos del Pico.

def encode_for_shift_registers(row: list[str], active_char: str) -> tuple[int, int]:
    """
    Calcula qué byte enviar al registro 74LS164 para encender
    el LED correcto dentro de una fila de hasta 8 posiciones.

    Solo funciona para posiciones 0-7 (lo que controla un registro de 8 bits).
    Para posiciones 8-12, se usan GPIOs directos (ver función en main.py).

    Parámetros:
        row (list): la fila completa, ej: ROW1
        active_char (str): el carácter a iluminar, ej: 'G'

    Retorna:
        (byte_registro, es_gpio_directo) donde:
            byte_registro: número de 0-255 que se envía al 74LS164
            es_gpio_directo: True si la posición es ≥8 (no usa el registro)

    Cómo funciona el bit:
        Si queremos encender la posición 3 (la letra 'G' en ROW1):
            byte = 1 << 3 = 0b00001000 = 8
        El registro recibirá este byte y pondrá HIGH solo la salida QD.

    Ejemplo:
        encode_for_shift_registers(ROW1, 'A') → (1, False)   ← bit 0, usa registro
        encode_for_shift_registers(ROW1, 'Q') → (0, True)    ← pos 8, usa GPIO
        encode_for_shift_registers(ROW1, '?') → (0, False)   ← no existe
    """
    active_char = active_char.upper()

    # Si el carácter no está en esta fila, retornamos 0 (ningún LED)
    if active_char not in row:
        return (0, False)

    pos = row.index(active_char)  # posición 0-12

    if pos < 8:
        # Está dentro del rango del registro → calculamos el byte
        # "1 << pos" desplaza el bit 1 hacia la izquierda pos veces:
        #   pos=0 → 00000001 → QA encendido
        #   pos=1 → 00000010 → QB encendido
        #   pos=7 → 10000000 → QH encendido
        byte_val = 1 << pos
        return (byte_val, False)
    else:
        # Está en posición 8-12 → se usa GPIO directo, no el registro
        return (0, True)


# =============================================================================
# SECCIÓN 3 — TABLA DEL CÓDIGO MORSE
# =============================================================================
#
# El código Morse es un sistema de comunicación que usa puntos (.) y
# rayas (-) para representar letras, números y signos.
# Fue inventado en 1838 por Samuel Morse, Joseph Henry y Alfred Vail.
#
# Convención de este proyecto (según la especificación del profesor):
#   Punto (.) = presión corta del botón
#   Raya  (-) = presión larga del botón
#
# Las letras más frecuentes en inglés tienen códigos más cortos:
#   E = .     (solo un punto, la más usada en inglés)
#   T = -     (solo una raya)
#   A = .-
#   etc.

MORSE_CODE: dict[str, str] = {
    # ── Letras del alfabeto ──────────────────────────────
    'A': '.-',      # punto raya
    'B': '-...',    # raya punto punto punto
    'C': '-.-.',    # raya punto raya punto
    'D': '-..',     # raya punto punto
    'E': '.',       # solo un punto (letra más común en inglés)
    'F': '..-.',    # punto punto raya punto
    'G': '--.',     # raya raya punto
    'H': '....',    # cuatro puntos
    'I': '..',      # dos puntos
    'J': '.---',    # punto raya raya raya
    'K': '-.-',     # raya punto raya
    'L': '.-..',    # punto raya punto punto
    'M': '--',      # dos rayas
    'N': '-.',      # raya punto
    'O': '---',     # tres rayas
    'P': '.--.',    # punto raya raya punto
    'Q': '--.-',    # raya raya punto raya
    'R': '.-.',     # punto raya punto
    'S': '...',     # tres puntos
    'T': '-',       # solo una raya
    'U': '..-',     # punto punto raya
    'V': '...-',    # tres puntos raya
    'W': '.--',     # punto raya raya
    'X': '-..-',    # raya punto punto raya
    'Y': '-.--',    # raya punto raya raya
    'Z': '--..',    # raya raya punto punto

    # ── Números del 0 al 9 ──────────────────────────────
    # Los números siempre tienen 5 símbolos en Morse internacional.
    # Siguen un patrón: el 1 empieza con 1 punto y el resto rayas,
    # el 2 con 2 puntos, etc. El 0 son todas rayas.
    '1': '.----',   # un punto, cuatro rayas
    '2': '..---',   # dos puntos, tres rayas
    '3': '...--',   # tres puntos, dos rayas
    '4': '....-',   # cuatro puntos, una raya
    '5': '.....',   # cinco puntos
    '6': '-....',   # una raya, cuatro puntos
    '7': '--...',   # dos rayas, tres puntos
    '8': '---..',   # tres rayas, dos puntos
    '9': '----.',   # cuatro rayas, un punto
    '0': '-----',   # cinco rayas

    # ── Signos especiales (según especificación del proyecto) ────
    '+': '.-.-.',   # signo más
    '-': '-....-',  # signo menos / guión
    ' ': '/',       # espacio entre palabras (uso interno, no se transmite)
}

# -----------------------------------------------------------------------
# Tabla inversa: dado un código Morse, ¿qué carácter es?
# -----------------------------------------------------------------------
# Esto nos permite decodificar lo que ingresa el jugador.
# Ejemplo:
#   REVERSE_MORSE['.-']   → 'A'
#   REVERSE_MORSE['...']  → 'S'
#   REVERSE_MORSE['----'] → no existe → ''
#
# Usamos un "dictionary comprehension" para construirlo automáticamente
# a partir de MORSE_CODE, invirtiendo clave y valor.
REVERSE_MORSE: dict[str, str] = {v: k for k, v in MORSE_CODE.items()}


def text_to_morse(text: str) -> str:
    """
    Convierte un texto plano a su representación en código Morse.
    Los caracteres se separan con espacios, las palabras con ' / '.

    Usamos esta función para mostrar el código Morse de la frase
    en la interfaz gráfica (debajo de la frase objetivo).

    Parámetros:
        text (str): el texto a convertir, ej: "SOS"

    Retorna:
        str: el código Morse legible, ej: "... --- ..."

    Ejemplos:
        text_to_morse("SOS")   → "... --- ..."
        text_to_morse("SI NO") → "... .. / -. ---"
        text_to_morse("TEC")   → "- . -.-."
    """
    parts = []  # lista donde iremos guardando cada código

    for ch in text.upper():
        if ch == ' ':
            # Los espacios entre palabras se representan con '/'
            parts.append('/')
        elif ch in MORSE_CODE:
            # Si el carácter existe en la tabla, agregamos su código
            parts.append(MORSE_CODE[ch])
        # Si el carácter no existe (por ej. '!'), simplemente lo ignoramos

    # Unimos todo con espacios para que sea legible
    return ' '.join(parts)


# =============================================================================
# SECCIÓN 4 — DECODIFICADOR MORSE
# =============================================================================
#
# Esta clase se encarga de traducir lo que el jugador ingresa
# (puntos y rayas) de vuelta a letras y palabras.
#
# Hay dos formas de uso:
#   1. Símbolo por símbolo: el jugador presiona el botón y nosotros
#      decodificamos cada carácter al terminar (cuando hace pausa).
#   2. Secuencia completa: el jugador ya terminó y tenemos toda la
#      cadena de Morse junta, la decodificamos de una vez.

class MorseDecoder:
    """
    Convierte código Morse (puntos y rayas) de vuelta a texto.

    No guarda estado entre llamadas, cada llamada es independiente.
    Creamos una instancia de esta clase en el teclado Morse de la GUI
    y en el firmware de la Pico.
    """

    def decode(self, morse: str) -> str:
        """
        Decodifica un solo símbolo Morse a su carácter correspondiente.

        Acepta diferentes formas de escribir punto y raya:
            Punto: '.' o '·' o '•'
            Raya:  '-' o '—' o '_'

        Esto es útil porque diferentes teclados o sistemas pueden
        enviar el símbolo de forma diferente.

        Parámetros:
            morse (str): la secuencia de puntos y rayas, ej: ".-"

        Retorna:
            str: el carácter decodificado, ej: "A"
                 Si no se reconoce, retorna '' (cadena vacía)

        Ejemplos:
            decode(".-")   → 'A'
            decode("...")  → 'S'
            decode("----") → ''   ← no existe en la tabla
            decode("·—")   → 'A'  ← normaliza los símbolos tipográficos
        """
        # Normalizamos: convertimos todos los variantes de punto y raya
        # a los caracteres estándar '.' y '-'
        normalized = (morse
                      .replace('·', '.')   # punto tipográfico → punto ASCII
                      .replace('•', '.')   # bullet point → punto ASCII
                      .replace('—', '-')   # raya tipográfica → guión ASCII
                      .replace('_', '-')   # guión bajo → guión ASCII
                      .strip())            # quitamos espacios al inicio/final

        # Buscamos en la tabla inversa. Si no existe, retornamos ''
        return REVERSE_MORSE.get(normalized, '')

    def decode_sequence(self, sequence: str) -> str:
        """
        Decodifica una secuencia Morse completa de varios caracteres.

        Los símbolos de un mismo carácter van juntos sin espacio.
        Los caracteres se separan con un espacio.
        Las palabras se separan con ' / '.

        Parámetros:
            sequence (str): la secuencia completa, ej: "... --- ..."

        Retorna:
            str: el texto decodificado, ej: "SOS"

        Ejemplos:
            decode_sequence("... --- ...")        → "SOS"
            decode_sequence("... .. / -. ---")   → "SI NO"
        """
        # Separamos por ' / ' para obtener las palabras
        words = sequence.strip().split(' / ')

        result_words = []
        for word in words:
            chars = []
            # Cada símbolo dentro de una palabra está separado por espacio
            for symbol in word.strip().split():
                if symbol == '/':
                    continue  # ignoramos '/' sueltos que puedan quedar
                # Decodificamos cada símbolo individualmente
                ch = REVERSE_MORSE.get(symbol, '?')
                chars.append(ch)
            result_words.append(''.join(chars))

        # Reunimos las palabras con espacios entre ellas
        return ' '.join(result_words)


# =============================================================================
# SECCIÓN 5 — TEMPORIZADOR MORSE
# =============================================================================
#
# El código Morse tiene reglas estrictas de tiempos para ser legible.
# Todo se mide en "unidades", donde 1 unidad es la duración del punto.
#
# Reglas (tomadas de la especificación del proyecto):
#   - Punto  = 1 unidad  (señal ON)
#   - Raya   = 3 unidades (señal ON)
#   - Silencio entre símbolos del mismo carácter = 1 unidad (señal OFF)
#   - Silencio entre caracteres distintos = 3 unidades (señal OFF)
#   - Silencio entre palabras = 7 unidades (señal OFF)
#
# Velocidades configurables en este proyecto:
#   Unidad A = 0.20 segundos (más rápido)
#   Unidad B = 0.30 segundos (más lento, más fácil de seguir)

class MorseTimer:
    """
    Genera las duraciones de tiempo para reproducir código Morse.

    Se usa tanto en la GUI (para animar los LEDs en pantalla)
    como en el firmware de la Pico (para controlar LEDs y buzzer físicos).

    Usamos milisegundos internamente para mayor precisión.
    """

    # Duraciones de cada unidad en segundos (según especificación)
    UNIT_A = 0.20   # segundos → 200 ms
    UNIT_B = 0.30   # segundos → 300 ms

    def __init__(self, speed: str = 'A'):
        """
        Inicializa el temporizador con la velocidad seleccionada.

        Parámetros:
            speed (str): 'A' para 0.20s por unidad, 'B' para 0.30s
        """
        # Guardamos la duración de la unidad en segundos
        self.unit = self.UNIT_A if speed == 'A' else self.UNIT_B

    def set_speed(self, speed: str):
        """
        Cambia la velocidad en caliente (sin reiniciar el objeto).

        Parámetros:
            speed (str): 'A' o 'B'
        """
        self.unit = self.UNIT_A if speed == 'A' else self.UNIT_B

    def get_sequence(self, text: str) -> list[tuple[bool, int, str]]:
        """
        Genera la secuencia completa de eventos para reproducir un texto.

        Cada elemento de la lista es una tupla:
            (encendido, duración_ms, carácter)

        Donde:
            encendido (bool): True = LED/buzzer ON, False = OFF (silencio)
            duración_ms (int): cuántos milisegundos dura este evento
            carácter (str): qué letra se está transmitiendo en este momento
                           (útil para saber qué LED encender)

        Parámetros:
            text (str): el texto a reproducir, ej: "SOS"

        Retorna:
            list: lista de tuplas (bool, int, str)

        Ejemplo para "SOS" con unidad A (200ms):
            (True,  200, 'S')  ← punto de S
            (False, 200, 'S')  ← silencio entre símbolos
            (True,  200, 'S')  ← punto de S
            (False, 200, 'S')  ← silencio entre símbolos
            (True,  200, 'S')  ← punto de S
            (False, 600, '')   ← silencio entre caracteres (3 unidades)
            (True,  600, 'O')  ← raya de O
            ... y así sucesivamente
        """
        sequence = []                    # lista que iremos llenando
        words = text.upper().split(' ')  # separamos el texto en palabras

        for wi, word in enumerate(words):
            for ci, ch in enumerate(word):
                # Buscamos el código Morse de este carácter
                code = MORSE_CODE.get(ch, '')
                if not code:
                    continue  # si el carácter no tiene código, lo saltamos

                # Procesamos cada símbolo (punto o raya) del carácter
                for si, sym in enumerate(code):
                    # Calculamos la duración: punto = 1 unidad, raya = 3 unidades
                    dur_units = 1 if sym == '.' else 3
                    dur_ms = int(dur_units * self.unit * 1000)

                    # Evento de señal activa (LED/buzzer encendido)
                    sequence.append((True, dur_ms, ch))

                    # Silencio entre símbolos del mismo carácter (1 unidad)
                    # EXCEPTO después del último símbolo del carácter
                    if si < len(code) - 1:
                        sequence.append((False, int(self.unit * 1000), ch))

                # Silencio entre caracteres distintos (3 unidades)
                # EXCEPTO después del último carácter de la palabra
                if ci < len(word) - 1:
                    sequence.append((False, int(self.unit * 3 * 1000), ''))

            # Silencio entre palabras (7 unidades)
            # EXCEPTO después de la última palabra
            if wi < len(words) - 1:
                sequence.append((False, int(self.unit * 7 * 1000), ''))

        return sequence

    def char_total_ms(self, ch: str) -> int:
        """
        Calcula cuántos milisegundos tarda en transmitirse un solo carácter,
        sin contar el silencio que viene después de él.

        Útil para saber cuánto tiempo mantener el LED encendido.

        Parámetros:
            ch (str): el carácter, ej: 'A'

        Retorna:
            int: duración en milisegundos, 0 si el carácter no existe

        Ejemplo para 'A' (.-) con unidad A:
            punto = 200ms
            silencio = 200ms
            raya = 600ms
            total = 200 + 200 + 600 = 1000ms
        """
        code = MORSE_CODE.get(ch.upper(), '')
        if not code:
            return 0

        total = 0
        for i, sym in enumerate(code):
            # Duración del símbolo
            total += int((1 if sym == '.' else 3) * self.unit * 1000)
            # Silencio después del símbolo (excepto el último)
            if i < len(code) - 1:
                total += int(self.unit * 1000)

        return total


# =============================================================================
# SECCIÓN 6 — LÓGICA CENTRAL DEL JUEGO
# =============================================================================
#
# Esta clase maneja todo lo relacionado al juego en sí:
#   - Qué frase se está jugando
#   - A quién le toca
#   - Cuántos puntos tiene cada jugador
#   - Si la respuesta del jugador fue correcta
#
# Se crea UNA sola instancia de esta clase en main.py cuando
# el juego empieza, y se reutiliza durante toda la partida.

class GameLogic:
    """
    Controla el estado del juego: frases, turnos, puntajes y evaluación.

    Atributos principales:
        score_a (int): puntaje acumulado del Jugador A (PC)
        score_b (int): puntaje acumulado del Jugador B (maqueta)
        round_num (int): número de ronda actual (empieza en 0)
        current_phrase (str): la frase que se está jugando ahora mismo
    """

    def __init__(self, config: dict):
        """
        Inicializa el juego con la configuración seleccionada en la pantalla.

        Parámetros:
            config (dict): diccionario con las opciones del juego:
                'phrases'   → lista de frases posibles
                'speed'     → 'A' o 'B'
                'game_mode' → 'local' o 'versus'
                'play_mode' → 'escucha' o 'simple'
                'port'      → puerto serial COM
        """
        self.config = config

        # Limpiamos y convertimos a mayúsculas todas las frases.
        # El strip() elimina espacios en blanco al inicio/final.
        # Solo guardamos frases que tengan entre 1 y 16 caracteres.
        self.phrases = [
            p.strip().upper()
            for p in config.get('phrases', ['SOS', 'SI', 'NO'])
            if p.strip()
        ]

        # Puntajes acumulados de cada jugador a lo largo de todas las rondas
        self.score_a = 0
        self.score_b = 0

        # Número de ronda actual (se incrementa con cada new_phrase())
        self.round_num = 0

        # La frase que se está jugando en este momento
        self.current_phrase = ''

        # Lista de frases ya usadas en esta sesión (para no repetir)
        self._used = []

        # Guardamos el puntaje al inicio de cada ronda para calcular
        # cuántos puntos ganó cada jugador EN ESA ronda específica
        self._round_start_a = 0
        self._round_start_b = 0

    def new_phrase(self) -> str:
        """
        Selecciona una nueva frase aleatoria para la siguiente ronda.

        Para no repetir frases, llevamos un registro de cuáles ya se usaron.
        Cuando se agotan todas, reiniciamos el registro y volvemos a empezar.

        Retorna:
            str: la frase seleccionada, en mayúsculas

        Ejemplo:
            Si phrases = ['SOS', 'SI', 'TEC']:
                Primera llamada  → 'TEC' (al azar)
                Segunda llamada  → 'SI'  (al azar, sin repetir 'TEC')
                Tercera llamada  → 'SOS' (la única que queda)
                Cuarta llamada   → 'TEC' (se reinicia la lista)
        """
        # Calculamos cuáles frases todavía no hemos usado
        available = [p for p in self.phrases if p not in self._used]

        # Si ya las usamos todas, reiniciamos para empezar de nuevo
        if not available:
            self._used = []
            available = self.phrases[:]  # copia de la lista completa

        # Elegimos una al azar
        phrase = random.choice(available)

        # La marcamos como usada
        self._used.append(phrase)

        # Actualizamos el estado del juego
        self.current_phrase = phrase
        self.round_num += 1

        # Guardamos el puntaje actual para calcular el delta de esta ronda
        self._round_start_a = self.score_a
        self._round_start_b = self.score_b

        return phrase

    def evaluate(self, submitted: str, player: str) -> dict:
        """
        Compara lo que ingresó el jugador con la frase objetivo.

        Algoritmo de puntuación:
            - Se compara posición por posición (igual que en un examen escrito)
            - +1 punto por cada carácter en la posición correcta
            - Si el jugador envió más caracteres de los que tiene la frase,
              se penaliza: se restan (caracteres_extra // 2) puntos
            - El puntaje mínimo es 0 (nunca negativo)

        Parámetros:
            submitted (str): lo que ingresó el jugador, ej: "SOS"
            player (str): quién jugó: 'A' o 'B'

        Retorna:
            dict con:
                'score'      → puntos obtenidos esta ronda
                'correct'    → cantidad de caracteres correctos
                'total'      → longitud de la frase objetivo
                'percentage' → porcentaje de acierto (0.0 a 100.0)
                'details'    → lista de dicts por posición (para mostrar en la GUI)
                'target'     → la frase objetivo
                'submitted'  → lo que envió el jugador (normalizado)

        Ejemplo:
            Frase objetivo: "SOS"
            Jugador envía:  "SOX"
            Resultado:
                correct = 2 (S y O correctas, la X no)
                score   = 2
                details = [
                    {'pos':0, 'expected':'S', 'got':'S', 'correct':True},
                    {'pos':1, 'expected':'O', 'got':'O', 'correct':True},
                    {'pos':2, 'expected':'S', 'got':'X', 'correct':False},
                ]
        """
        # Normalizamos ambas cadenas a mayúsculas y sin espacios extra
        target   = self.current_phrase.upper()
        response = submitted.strip().upper()

        # Lista donde guardamos el resultado de cada posición
        details = []
        correct = 0        # contador de aciertos
        total   = len(target)

        # Comparamos carácter por carácter
        for i, expected in enumerate(target):
            # Si el jugador envió menos caracteres, el resto cuenta como vacío
            got = response[i] if i < len(response) else ''
            ok  = (got == expected)

            if ok:
                correct += 1

            # Guardamos el detalle de esta posición para mostrarlo en la GUI
            details.append({
                'pos':      i,
                'expected': expected,
                'got':      got,
                'correct':  ok,
            })

        # Calculamos la penalización por caracteres extra
        # Ejemplo: frase tiene 3 chars, jugador envió 5 → extra = 2 → penalización = 1
        extra   = max(0, len(response) - total)
        penalty = extra // 2                      # división entera
        score   = max(0, correct - penalty)       # nunca menor a 0

        # Porcentaje de acierto sobre el total de caracteres
        percentage = round(correct / total * 100 if total > 0 else 0, 1)

        # Sumamos los puntos al jugador correspondiente
        if player == 'A':
            self.score_a += score
        else:
            self.score_b += score

        return {
            'score':      score,
            'correct':    correct,
            'total':      total,
            'percentage': percentage,
            'details':    details,
            'target':     target,
            'submitted':  response,
        }

    def round_winner(self) -> str:
        """
        Determina quién ganó la ronda más reciente.

        Compara los puntos que ganó cada jugador en la última ronda
        (no el puntaje total acumulado).

        Retorna:
            str: 'Jugador A', 'Jugador B' o 'Empate'
        """
        # Calculamos cuántos puntos ganó cada uno EN ESTA RONDA
        delta_a = self.score_a - self._round_start_a
        delta_b = self.score_b - self._round_start_b

        if delta_a > delta_b:
            return 'Jugador A'
        elif delta_b > delta_a:
            return 'Jugador B'
        else:
            return 'Empate'

    def game_winner(self) -> str:
        """
        Determina el ganador general del juego (todas las rondas).

        Retorna:
            str: 'JUGADOR A', 'JUGADOR B' o 'EMPATE'
        """
        if self.score_a > self.score_b:
            return 'JUGADOR A'
        elif self.score_b > self.score_a:
            return 'JUGADOR B'
        else:
            return 'EMPATE'

    def reset(self):
        """
        Reinicia completamente el juego: puntajes, rondas y frases usadas.
        Se llama cuando los jugadores quieren empezar desde cero.
        """
        self.score_a    = 0
        self.score_b    = 0
        self.round_num  = 0
        self.current_phrase = ''
        self._used      = []
        self._round_start_a = 0
        self._round_start_b = 0
