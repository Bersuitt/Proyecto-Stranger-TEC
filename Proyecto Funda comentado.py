# =============================================================================
# main.py  (aplicación de PC)
# Proyecto: StrangerTEC Morse Translator
# Curso: CE-1104 Fundamentos de Sistemas Computacionales
# Instituto Tecnológico de Costa Rica
# I Semestre 2026
#
# Descripción:
#   Este es el archivo principal de la aplicación en la PC.
#   Contiene toda la interfaz gráfica del juego (GUI) construida con
#   tkinter, que es la biblioteca de interfaces gráficas que viene
#   incluida en Python por defecto (no hay que instalarla).
#
#   La interfaz se inspira en la estética de la serie Stranger Things:
#   fondo negro, letras rojas de neón, amarillo para los LEDs encendidos.
#
#   Para ejecutar este archivo:
#       python main.py
#
#   Dependencias externas (instalar con pip):
#       pip install pyserial
#
#   Estructura del archivo:
#     1. Importaciones y constantes globales
#     2. SplashScreen    → pantalla de carga al inicio
#     3. ConfigScreen    → pantalla de configuración del juego
#     4. LedWall         → panel visual de LEDs (la "pared de luces")
#     5. MorseKeyboard   → widget de entrada de código Morse para Jugador A
#     6. GameScreen      → pantalla principal del juego
#     7. App             → clase raíz que une todo
# =============================================================================

# ── Biblioteca estándar de Python ──────────────────────────────────────────
import tkinter as tk           # para crear ventanas y widgets
from tkinter import ttk        # widgets más modernos (Combobox, Progressbar)
from tkinter import messagebox # para mostrar ventanas emergentes de error/info
import threading               # para ejecutar animaciones sin bloquear la GUI
import time                    # para pausas (time.sleep) en los hilos

# ── Biblioteca externa (requiere: pip install pyserial) ─────────────────────
import serial                       # comunicación serial USB con la Pico W
import serial.tools.list_ports      # para listar los puertos COM disponibles

# ── Módulo propio del proyecto ──────────────────────────────────────────────
# Importamos todo lo que necesitamos de game_logic.py
# Nota: game_logic.py debe estar en la misma carpeta que este archivo
from game_logic import (
    GameLogic,           # clase que maneja el juego (puntaje, frases, etc.)
    MorseDecoder,        # clase que decodifica puntos y rayas a letras
    MorseTimer,          # clase que calcula los tiempos del código Morse
    text_to_morse,       # función que convierte texto a ".- -..." etc.
    ROW1, ROW2, ROW3,    # las tres filas del panel de LEDs
    get_led_position,    # función que dice en qué fila/posición está un char
    MORSE_CODE,          # diccionario con todos los códigos Morse
)


# =============================================================================
# SECCIÓN 1 — CONSTANTES GLOBALES
# =============================================================================
#
# Aquí definimos todos los colores y valores fijos que usamos en la GUI.
# Ponerlos aquí (y no esparcidos por el código) facilita cambiarlos después.
# Usamos notación hexadecimal para los colores, igual que en HTML/CSS.

# ── Colores del tema "Stranger Things" ─────────────────────────────────────
BG       = "#080808"   # fondo principal: casi negro
PANEL    = "#101010"   # fondo de paneles y frames: negro un poco más claro
RED_ON   = "#ff2222"   # rojo neón brillante (títulos, botones importantes)
RED_OFF  = "#2a0000"   # rojo muy apagado (fondo de botones sin usar)
YELL_ON  = "#ffdd00"   # amarillo neón (LED encendido, texto de frase)
YELL_OFF = "#2a2400"   # amarillo muy oscuro (LED apagado)
GREEN_ON = "#00ff88"   # verde neón (puntajes, confirmaciones)
BLUE_ON  = "#00bfff"   # azul neón (sección del Jugador A)
TEXT_HI  = "#e8e8e8"   # texto claro (para información general)
TEXT_LO  = "#505050"   # texto gris oscuro (para textos secundarios)
BORDER   = "#1a0000"   # color de bordes de los paneles

# ── Otras constantes ────────────────────────────────────────────────────────
VERSION = "1.0.0"   # versión del programa (para mostrar en la interfaz)

# Frases predeterminadas que aparecen en la pantalla de configuración.
# Todas tienen 16 caracteres o menos (según la especificación del proyecto).
# Los jugadores pueden editarlas antes de empezar.
DEFAULT_PHRASES = [
    "SOS",          # frase mínima requerida por la especificación
    "SI",           # frase mínima requerida
    "NO",           # frase mínima requerida
    "HOLA MUNDO",
    "MORSE CODE",
    "TEC",
    "STRANGER",
    "WILL BYERS",
    "UPSIDE DOWN",
    "CLOSE GATE",   # referencia a la serie
]


# =============================================================================
# SECCIÓN 2 — SPLASH SCREEN (pantalla de carga)
# =============================================================================
#
# Esta pantalla aparece al abrir el programa por unos segundos.
# Muestra el nombre del proyecto y una barra de progreso animada.
# La clase hereda de tk.Toplevel, que crea una ventana secundaria
# (sobre la ventana principal).

class SplashScreen(tk.Toplevel):
    """
    Ventana de bienvenida que se muestra al iniciar la aplicación.
    Se destruye automáticamente después de la animación.
    """

    def __init__(self, parent):
        """
        Crea y muestra la pantalla de splash.

        Parámetros:
            parent: la ventana principal (tk.Tk) que la contiene
        """
        # Llamamos al constructor de tk.Toplevel para crear la ventana
        super().__init__(parent)

        # Quitamos la barra de título y los bordes del sistema operativo
        # para que se vea como una pantalla de carga, no como una ventana normal
        self.overrideredirect(True)

        # Configuramos el color de fondo
        self.configure(bg=BG)

        # Tamaño de la ventana
        w, h = 560, 320

        # Calculamos el centro de la pantalla del usuario
        sw = self.winfo_screenwidth()   # ancho de la pantalla del usuario
        sh = self.winfo_screenheight()  # alto de la pantalla del usuario
        x  = (sw - w) // 2             # posición X para centrar
        y  = (sh - h) // 2             # posición Y para centrar

        # Aplicamos tamaño y posición con el formato "WxH+X+Y"
        self.geometry(f"{w}x{h}+{x}+{y}")

        # ── Contenido de la pantalla de splash ──

        # Título grande "STRANGER" en rojo neón
        tk.Label(
            self,
            text="STRANGER",
            font=("Courier New", 50, "bold"),
            fg=RED_ON,
            bg=BG
        ).pack(pady=(36, 0))  # 36px de padding arriba, 0 abajo

        # Título "TEC" debajo
        tk.Label(
            self,
            text="TEC",
            font=("Courier New", 50, "bold"),
            fg=RED_ON,
            bg=BG
        ).pack()

        # Subtítulo en gris
        tk.Label(
            self,
            text="── MORSE TRANSLATOR ──",
            font=("Courier New", 13),
            fg=TEXT_LO,
            bg=BG
        ).pack(pady=6)

        # Barra de progreso (de 0 a 100)
        self.bar = ttk.Progressbar(self, length=380, mode='determinate')
        self.bar.pack(pady=14)

        # Texto de estado debajo de la barra
        self.status = tk.Label(
            self,
            text="Iniciando...",
            font=("Courier New", 10),
            fg=TEXT_LO,
            bg=BG
        )
        self.status.pack()

        # Iniciamos la animación después de 120ms (para que la ventana
        # tenga tiempo de dibujarse antes de empezar)
        self.after(120, self._animate, 0)

    def _animate(self, step: int):
        """
        Actualiza la barra de progreso paso a paso.

        Usamos self.after() en lugar de time.sleep() porque tkinter
        no permite bloquear el hilo principal con sleep (la ventana
        se congelaría y no se actualizaría visualmente).

        self.after(ms, funcion) programa una llamada a 'funcion'
        después de 'ms' milisegundos, sin bloquear.

        Parámetros:
            step (int): el paso actual de la animación (0 a 3)
        """
        # Cada paso tiene un valor de progreso y un mensaje
        steps = [
            (25,  "Cargando código Morse..."),
            (50,  "Preparando panel de luces..."),
            (75,  "Conectando con el Upside Down..."),
            (100, "¡Listo para jugar!"),
        ]

        if step < len(steps):
            # Actualizamos la barra y el texto
            self.bar['value'] = steps[step][0]
            self.status.config(text=steps[step][1])
            # Programamos el siguiente paso en 420ms
            self.after(420, self._animate, step + 1)
        else:
            # Terminamos → destruimos la ventana después de 350ms más
            self.after(350, self.destroy)


# =============================================================================
# SECCIÓN 3 — PANTALLA DE CONFIGURACIÓN
# =============================================================================
#
# Esta es la primera pantalla que ve el usuario después del splash.
# Permite configurar el modo de juego, la velocidad, el puerto serial
# y la lista de frases.
#
# Hereda de tk.Frame (un contenedor dentro de la ventana principal).

class ConfigScreen(tk.Frame):
    """
    Pantalla de configuración inicial del juego.

    Permite al usuario elegir:
        - Modo de juego: Local (USB) o Versus (WiFi)
        - Tipo de juego: Escucha y Transmisión, o Transmisión Simple
        - Velocidad: Unidad A (0.20s) o Unidad B (0.30s)
        - Puerto serial de la Pico W
        - Lista de frases del juego
    """

    def __init__(self, parent, on_start):
        """
        Parámetros:
            parent: la ventana principal (App)
            on_start: función a llamar cuando el usuario presione "Iniciar"
                      recibe como argumento un dict con la configuración
        """
        super().__init__(parent, bg=BG)
        self.on_start = on_start  # guardamos la función callback
        self._build()             # construimos la interfaz

    def _build(self):
        """Construye todos los widgets de la pantalla de configuración."""

        # ── Título principal ─────────────────────────────────────────────
        tk.Label(
            self,
            text="STRANGER TEC",
            font=("Courier New", 34, "bold"),
            fg=RED_ON,
            bg=BG
        ).pack(pady=(28, 0))

        tk.Label(
            self,
            text="MORSE TRANSLATOR",
            font=("Courier New", 14),
            fg=TEXT_LO,
            bg=BG
        ).pack(pady=(0, 16))

        # ── Contenedor principal con dos columnas ────────────────────────
        # La columna izquierda tiene las opciones del juego.
        # La columna derecha tiene la lista de frases.
        container = tk.Frame(self, bg=BG)
        container.pack(fill="both", expand=True, padx=30)

        # Creamos los dos paneles laterales
        left  = self._make_panel(container, side="left")
        right = self._make_panel(container, side="right")

        # ── Columna izquierda: opciones de configuración ─────────────────

        # Sección 1: Modo de juego
        self._section_title(left, "MODO DE JUEGO")
        self.game_mode = tk.StringVar(value="local")  # valor por defecto
        self._radio(left, "Modo Local — USB Serial (1 maqueta)", "local",  self.game_mode)
        self._radio(left, "Modo Versus — WiFi (2 maquetas)",     "versus", self.game_mode)

        # Sección 2: Tipo de juego
        self._section_title(left, "TIPO DE JUEGO")
        self.play_mode = tk.StringVar(value="escucha")
        self._radio(left, "Escucha y Transmisión", "escucha", self.play_mode)
        self._radio(left, "Transmisión Simple",    "simple",  self.play_mode)

        # Sección 3: Velocidad
        self._section_title(left, "VELOCIDAD (UNIDAD DE TIEMPO)")
        self.speed = tk.StringVar(value="A")
        self._radio(left, "Unidad A — 0.20 s  (Rápido)", "A", self.speed)
        self._radio(left, "Unidad B — 0.30 s  (Lento)",  "B", self.speed)

        # Sección 4: Puerto serial
        self._section_title(left, "PUERTO SERIAL DE LA PICO W")

        # Frame para poner el Combobox y el botón de actualizar juntos
        port_row = tk.Frame(left, bg=PANEL)
        port_row.pack(fill="x", padx=12, pady=(0, 10))

        # Variable que guarda el puerto seleccionado
        self.port_var = tk.StringVar()

        # Combobox: lista desplegable de puertos disponibles
        self.port_combo = ttk.Combobox(
            port_row,
            textvariable=self.port_var,
            width=22,
            font=("Courier New", 10)
        )
        self.port_combo.pack(side="left", padx=(0, 8))

        # Botón para actualizar la lista de puertos
        # (útil si conectaron la Pico después de abrir el programa)
        tk.Button(
            port_row,
            text="↻",
            font=("Courier New", 11),
            fg=TEXT_HI,
            bg=RED_OFF,
            bd=0,
            padx=6,
            cursor="hand2",
            command=self._refresh_ports
        ).pack(side="left")

        # Cargamos los puertos disponibles al iniciar
        self._refresh_ports()

        # ── Columna derecha: lista de frases ─────────────────────────────
        self._section_title(right, "FRASES (máx. 16 caracteres · una por línea)")

        # Área de texto editable con todas las frases
        self.phrases_box = tk.Text(
            right,
            height=16,
            width=28,
            font=("Courier New", 12),
            fg=YELL_ON,
            bg="#0c0c0c",
            insertbackground=YELL_ON,  # color del cursor de escritura
            bd=1,
            relief="sunken",
            selectbackground=RED_OFF,
        )
        self.phrases_box.pack(padx=12, pady=(0, 10), fill="x")

        # Insertamos las frases predeterminadas
        for phrase in DEFAULT_PHRASES:
            self.phrases_box.insert("end", phrase + "\n")

        # ── Botón para iniciar el juego ───────────────────────────────────
        tk.Button(
            self,
            text="▶   INICIAR JUEGO",
            font=("Courier New", 15, "bold"),
            fg=BG,
            bg=RED_ON,
            activebackground="#ff6060",  # color al pasar el mouse
            bd=0,
            padx=34,
            pady=11,
            cursor="hand2",
            command=self._start           # función que se llama al hacer clic
        ).pack(pady=18)

        # Texto de créditos en la parte inferior
        tk.Label(
            self,
            text=f"v{VERSION}  ·  CE-1104  ·  TEC  ·  I Sem. 2026",
            font=("Courier New", 9),
            fg=TEXT_LO,
            bg=BG
        ).pack(pady=(0, 8))

    def _make_panel(self, parent, side: str) -> tk.Frame:
        """
        Crea un panel (frame con borde) y lo coloca a la izquierda o derecha.

        Parámetros:
            parent: el frame contenedor
            side: "left" o "right"

        Retorna:
            tk.Frame: el panel creado
        """
        f = tk.Frame(
            parent,
            bg=PANEL,
            bd=1,
            highlightbackground=BORDER,
            highlightthickness=1
        )
        f.pack(side=side, fill="both", expand=True, padx=8, pady=4)
        return f

    def _section_title(self, parent, text: str):
        """
        Agrega un título de sección dentro de un panel.

        Parámetros:
            parent: el frame donde agregar el título
            text: el texto del título
        """
        tk.Label(
            parent,
            text=text,
            font=("Courier New", 10, "bold"),
            fg=RED_ON,
            bg=PANEL
        ).pack(anchor="w", padx=12, pady=(12, 2))
        # anchor="w" alinea el texto a la izquierda (west)

    def _radio(self, parent, label: str, value: str, var: tk.Variable):
        """
        Agrega un botón de radio (opción única dentro de un grupo).

        Parámetros:
            parent: el frame donde agregar el radio button
            label: texto que ve el usuario
            value: valor que toma la variable cuando se selecciona
            var: la StringVar compartida entre todos los radios del grupo
        """
        tk.Radiobutton(
            parent,
            text=label,
            variable=var,
            value=value,
            font=("Courier New", 10),
            fg=TEXT_HI,
            bg=PANEL,
            selectcolor=RED_OFF,          # color del círculo seleccionado
            activebackground=PANEL,
            activeforeground=RED_ON,
        ).pack(anchor="w", padx=24, pady=1)

    def _refresh_ports(self):
        """
        Actualiza la lista de puertos COM disponibles en el sistema.

        serial.tools.list_ports.comports() retorna una lista de objetos
        con información sobre cada puerto. Nosotros solo usamos .device
        que tiene el nombre del puerto (ej: "COM3" en Windows, "/dev/ttyACM0" en Linux).
        """
        ports = [p.device for p in serial.tools.list_ports.comports()]
        self.port_combo['values'] = ports  # actualizamos las opciones del combo

        # Si hay al menos un puerto, seleccionamos el primero automáticamente
        if ports:
            self.port_var.set(ports[0])

    def _start(self):
        """
        Se llama cuando el usuario hace clic en "Iniciar Juego".
        Valida la configuración y llama al callback on_start con los datos.
        """
        # Leemos las frases del área de texto
        raw_text = self.phrases_box.get("1.0", "end")   # "1.0" = línea 1, caracter 0
        raw_lines = raw_text.strip().split("\n")

        # Limpiamos y filtramos:
        #   - Convertimos a mayúsculas
        #   - Ignoramos líneas vacías
        #   - Ignoramos líneas de más de 16 caracteres
        phrases = [
            line.strip().upper()
            for line in raw_lines
            if 1 <= len(line.strip()) <= 16
        ]

        # Validación: debe haber al menos 1 frase válida
        if not phrases:
            messagebox.showerror(
                "Error de configuración",
                "Necesitas al menos 1 frase válida.\n"
                "Cada frase debe tener entre 1 y 16 caracteres."
            )
            return  # no continuamos si no hay frases

        # Armamos el diccionario de configuración que pasamos al juego
        config = {
            "game_mode": self.game_mode.get(),  # 'local' o 'versus'
            "play_mode": self.play_mode.get(),  # 'escucha' o 'simple'
            "speed":     self.speed.get(),      # 'A' o 'B'
            "port":      self.port_var.get(),   # ej: 'COM3'
            "phrases":   phrases,               # lista de frases limpias
        }

        # Llamamos al callback de la App para cambiar a la pantalla del juego
        self.on_start(config)


# =============================================================================
# SECCIÓN 4 — PANEL DE LUCES (la "pared de Joyce Byers")
# =============================================================================
#
# Este widget reproduce visualmente el panel de LEDs de la maqueta.
# Tiene 3 filas de "luces" (en realidad son círculos dibujados en Canvas).
#
# Funciona igual que la maqueta física:
#   - Solo un LED por fila puede estar encendido a la vez.
#   - El LED encendido indica la posición del carácter activo.
#   - Cuando cambia el carácter, el LED anterior se apaga y el nuevo se enciende.

class LedWall(tk.Frame):
    """
    Representación visual de las 3 filas de LEDs de la maqueta.

    Cada LED es un círculo dibujado con tk.Canvas.
    Los LEDs tienen dos estados:
        Apagado: amarillo muy oscuro (YELL_OFF)
        Encendido: amarillo brillante neón (YELL_ON)
    """

    LED_SIZE = 24  # diámetro de cada LED en píxeles

    def __init__(self, parent):
        super().__init__(
            parent,
            bg=PANEL,
            bd=1,
            highlightbackground=BORDER,
            highlightthickness=1
        )

        # Aquí guardamos referencias a todos los LEDs para poder
        # modificarlos después sin tener que buscarlos.
        # Estructura: self._leds[fila_idx][col_idx] = (canvas, oval_id)
        #   fila_idx: 0 = Fila 1, 1 = Fila 2, 2 = Fila 3
        #   col_idx:  0 a 12
        self._leds: list[list[tuple]] = []

        # Guardamos también las etiquetas de texto debajo de cada LED
        self._labels: list[list[tk.Label]] = []

        # Guardamos qué columna está activa en cada fila (-1 = ninguna)
        self._active = [-1, -1, -1]

        self._build()

    def _build(self):
        """Construye las 3 filas de LEDs y sus etiquetas."""

        # Título del panel
        tk.Label(
            self,
            text="◉  PARED DE LUCES — StrangerTEC",
            font=("Courier New", 11, "bold"),
            fg=RED_ON,
            bg=PANEL
        ).pack(pady=(8, 6))

        # Datos de las 3 filas: (nombre para mostrar, lista de caracteres)
        rows_data = [
            ("FILA 1", ROW1),   # letras impares: A, C, E, ..., Y
            ("FILA 2", ROW2),   # letras pares: B, D, F, ..., Z
            ("FILA 3", ROW3),   # números y signos: 0-9, espacio, -, +
        ]

        for ri, (row_name, row_chars) in enumerate(rows_data):
            # Frame horizontal para cada fila
            row_frame = tk.Frame(self, bg=PANEL)
            row_frame.pack(fill="x", padx=8, pady=3)

            # Etiqueta del nombre de la fila (FILA 1, FILA 2, FILA 3)
            tk.Label(
                row_frame,
                text=row_name,
                font=("Courier New", 8, "bold"),
                fg=RED_ON,
                bg=PANEL,
                width=6
            ).pack(side="left")

            # Listas para esta fila
            led_row   = []
            label_row = []

            # Creamos un LED por cada carácter de la fila
            for ci, ch in enumerate(row_chars):
                # Celda individual (frame pequeño para el LED + su etiqueta)
                cell = tk.Frame(row_frame, bg=PANEL)
                cell.pack(side="left", padx=2)

                # Canvas donde dibujamos el círculo del LED
                c = tk.Canvas(
                    cell,
                    width=self.LED_SIZE,
                    height=self.LED_SIZE,
                    bg=PANEL,
                    bd=0,
                    highlightthickness=0   # sin borde del canvas
                )
                c.pack()

                # Dibujamos el círculo (óvalo) del LED, inicialmente apagado
                # create_oval(x0, y0, x1, y1) dibuja un óvalo dentro del rectángulo
                oid = c.create_oval(
                    2, 2,
                    self.LED_SIZE - 2,
                    self.LED_SIZE - 2,
                    fill=YELL_OFF,     # color de apagado
                    outline="#1a1a1a"  # borde muy oscuro
                )

                # Etiqueta con el carácter debajo del LED
                # El espacio (' ') lo mostramos como '□' para que sea visible
                display = ch if ch != ' ' else '□'
                lbl = tk.Label(
                    cell,
                    text=display,
                    font=("Courier New", 7, "bold"),
                    fg=TEXT_LO,
                    bg=PANEL
                )
                lbl.pack()

                # Guardamos referencias
                led_row.append((c, oid))
                label_row.append(lbl)

            self._leds.append(led_row)
            self._labels.append(label_row)

    # ── Métodos públicos de la API ────────────────────────────────────────

    def show_char(self, char: str):
        """
        Enciende el LED del carácter dado y apaga el LED anterior de su fila.

        Si el carácter no existe en el panel (ej: '!'), apaga todos.

        Parámetros:
            char (str): el carácter a mostrar, ej: 'A', '3', '+'
        """
        # Normalizamos el carácter
        # Nota: el espacio ' ' es un carácter válido en ROW3 (posición 10)
        if char and char != ' ':
            char = char.upper()

        # Preguntamos en qué fila y posición está este carácter
        fila, pos = get_led_position(char) if char else (0, -1)

        if fila == 0:
            # El carácter no existe → apagamos todo
            self.clear_all()
            return

        # Convertimos fila (1, 2, 3) a índice (0, 1, 2)
        row_idx = fila - 1

        # Apagamos el LED que estaba encendido antes en esta fila
        prev_pos = self._active[row_idx]
        if prev_pos >= 0:
            self._set_led(row_idx, prev_pos, False)

        # Encendemos el nuevo LED
        self._set_led(row_idx, pos, True)

        # Actualizamos el registro de cuál está activo
        self._active[row_idx] = pos

    def clear_row(self, row_idx: int):
        """
        Apaga todos los LEDs de una fila específica.

        Parámetros:
            row_idx (int): índice de la fila (0 = Fila 1, 1 = Fila 2, 2 = Fila 3)
        """
        prev = self._active[row_idx]
        if prev >= 0:
            self._set_led(row_idx, prev, False)
            self._active[row_idx] = -1  # marcamos que no hay ninguno activo

    def clear_all(self):
        """Apaga todos los LEDs de las tres filas."""
        for i in range(3):
            self.clear_row(i)

    def flash_char(self, char: str, on_ms: int = 400):
        """
        Enciende el LED de un carácter brevemente y luego lo apaga.

        Útil para dar retroalimentación visual cuando el jugador
        ingresa un carácter correctamente.

        Parámetros:
            char (str): el carácter a parpadear
            on_ms (int): cuántos milisegundos permanece encendido
        """
        self.show_char(char)

        # Obtenemos la fila para poder apagarla después
        fila, _ = get_led_position(char.upper() if char != ' ' else char)
        if fila > 0:
            row_idx = fila - 1
            # self.after() programa una llamada futura sin bloquear
            self.after(on_ms, lambda: self.clear_row(row_idx))

    def animate_phrase(self, phrase: str, timer: MorseTimer):
        """
        Anima la frase completa en el panel siguiendo los tiempos del código Morse.

        Cada letra se enciende en su LED correspondiente durante el tiempo
        que le corresponde según su código Morse, luego se apaga.

        Esta función lanza un hilo separado para no bloquear la GUI.
        Si no usáramos un hilo, la ventana se congelaría durante la animación.

        Parámetros:
            phrase (str): la frase a animar, ej: "SOS"
            timer (MorseTimer): el temporizador con la velocidad configurada
        """
        self.clear_all()

        def _run():
            """
            Función interna que se ejecuta en el hilo separado.
            Recorre la secuencia de eventos y actualiza los LEDs.
            """
            # get_sequence() retorna lista de (encendido, dur_ms, char)
            seq = timer.get_sequence(phrase)

            for on, dur_ms, ch in seq:
                if on and ch:
                    # self.after(0, func) ejecuta func en el hilo principal
                    # (tkinter REQUIERE que todas las actualizaciones de la
                    # GUI se hagan desde el hilo principal, no desde hilos secundarios)
                    self.after(0, self.show_char, ch)
                else:
                    self.after(0, self.clear_all)

                # Esperamos la duración del evento (esto sí puede hacerse en el hilo)
                time.sleep(dur_ms / 1000)

            # Al terminar, apagamos todo
            self.after(0, self.clear_all)

        # Creamos e iniciamos el hilo
        # daemon=True significa que el hilo se termina automáticamente
        # cuando se cierra la ventana principal
        threading.Thread(target=_run, daemon=True).start()

    # ── Método privado ────────────────────────────────────────────────────

    def _set_led(self, row_idx: int, col_idx: int, on: bool):
        """
        Cambia el estado visual de un LED específico.

        Parámetros:
            row_idx (int): fila del LED (0, 1, 2)
            col_idx (int): columna del LED (0-12)
            on (bool): True = encendido, False = apagado
        """
        canvas, oid = self._leds[row_idx][col_idx]
        lbl = self._labels[row_idx][col_idx]

        if on:
            # LED encendido: amarillo brillante con borde del mismo color
            canvas.itemconfig(oid, fill=YELL_ON, outline=YELL_ON)
            lbl.config(fg=YELL_ON)
        else:
            # LED apagado: amarillo muy oscuro con borde casi negro
            canvas.itemconfig(oid, fill=YELL_OFF, outline="#1a1a1a")
            lbl.config(fg=TEXT_LO)


# =============================================================================
# SECCIÓN 5 — TECLADO MORSE (entrada del Jugador A)
# =============================================================================
#
# Este widget es la forma de ingresar código Morse desde el teclado de la PC.
# El Jugador A usa este widget. El Jugador B usa el botón físico de la maqueta.
#
# Controles del teclado de la PC:
#   . (tecla punto)  → ingresa un punto
#   - (tecla guión)  → ingresa una raya
#   ESPACIO          → termina el símbolo actual y lo decodifica (separa letra)
#   ENTER            → envía el mensaje completo
#   BACKSPACE        → borra el último símbolo del carácter en construcción

class MorseKeyboard(tk.Frame):
    """
    Widget de entrada de código Morse para el Jugador A (teclado de PC).

    Muestra en tiempo real:
        - Los símbolos que se están ingresando (puntos y rayas)
        - El carácter que corresponde a esos símbolos (decodificación en vivo)
        - El mensaje acumulado hasta el momento
        - Una tabla de referencia del código Morse
    """

    def __init__(self, parent, on_char_decoded, on_submit):
        """
        Parámetros:
            parent: el frame contenedor
            on_char_decoded: función que se llama cuando se decodifica un carácter
                             recibe el carácter como argumento (ej: 'A')
            on_submit: función que se llama cuando se envía el mensaje completo
                       recibe el mensaje completo como argumento (ej: 'SOS')
        """
        super().__init__(parent, bg=PANEL, bd=1,
                         highlightbackground=BORDER, highlightthickness=1)

        # Guardamos los callbacks
        self.on_char_decoded = on_char_decoded
        self.on_submit       = on_submit

        # Creamos el decodificador (de game_logic.py)
        self.decoder = MorseDecoder()

        # Estado interno del teclado
        self._current = ""   # símbolos del carácter que se está construyendo
                             # ej: si se presionó . y -, _current = ".-"
        self._message = ""   # el mensaje completo acumulado hasta ahora
                             # ej: si se ingresaron 'S', 'O', 'S': "SOS"

        self._build()

    def _build(self):
        """Construye todos los widgets del teclado Morse."""

        # Título
        tk.Label(
            self,
            text="⌨  ENTRADA MORSE — Jugador A",
            font=("Courier New", 11, "bold"),
            fg=BLUE_ON,
            bg=PANEL
        ).pack(pady=(8, 4))

        # ── Leyenda de controles ─────────────────────────────────────────
        hint = tk.Frame(self, bg=PANEL)
        hint.pack(fill="x", padx=10)
        hints = [
            ("[.]  Punto",     YELL_ON),
            ("[-]  Raya",      RED_ON),
            ("[SPC]  Letra",   GREEN_ON),
            ("[ENT]  Enviar",  BLUE_ON),
        ]
        for txt, color in hints:
            tk.Label(hint, text=txt, font=("Courier New", 8),
                     fg=color, bg=PANEL).pack(side="left", padx=7)

        # ── Display del símbolo en construcción ─────────────────────────
        # Aquí se muestra la secuencia de puntos y rayas que se están ingresando
        self.morse_disp = tk.Label(
            self,
            text="_ _ _",
            font=("Courier New", 22, "bold"),
            fg=YELL_ON,
            bg="#0c0c0c",
            width=22,
            pady=6,
            relief="sunken",
            bd=2,
        )
        self.morse_disp.pack(padx=10, pady=(6, 2), fill="x")

        # ── Carácter decodificado en tiempo real ─────────────────────────
        # Muestra en grande qué letra corresponde a los puntos/rayas ingresados
        self.decoded_lbl = tk.Label(
            self,
            text="?",
            font=("Courier New", 44, "bold"),
            fg=RED_ON,
            bg=PANEL
        )
        self.decoded_lbl.pack()

        # ── Mensaje acumulado ─────────────────────────────────────────────
        msg_row = tk.Frame(self, bg=PANEL)
        msg_row.pack(fill="x", padx=10, pady=3)

        tk.Label(msg_row, text="Mensaje:", font=("Courier New", 9),
                 fg=TEXT_LO, bg=PANEL).pack(side="left")

        # Variable de tkinter: cuando cambia, la etiqueta se actualiza sola
        self.msg_var = tk.StringVar(value="")
        tk.Label(
            msg_row,
            textvariable=self.msg_var,
            font=("Courier New", 14, "bold"),
            fg=GREEN_ON,
            bg=PANEL
        ).pack(side="left", padx=8)

        # ── Botones grandes de acción ─────────────────────────────────────
        btn_row = tk.Frame(self, bg=PANEL)
        btn_row.pack(pady=8)

        # Cada botón hace lo mismo que su tecla equivalente
        self._big_button(btn_row, "·\nPUNTO",      YELL_ON,  "#ffff00", self._dot)
        self._big_button(btn_row, "—\nRAYA",        RED_ON,   "#ff6060", self._dash)
        self._big_button(btn_row, "□\nSEP. LETRA",  GREEN_ON, "#00ffaa", self._sep)
        self._big_button(btn_row, "▶\nENVIAR",      BLUE_ON,  "#66ddff", self._submit)

        # Botón pequeño para borrar el último símbolo
        tk.Button(
            self,
            text="✕  Borrar último símbolo",
            font=("Courier New", 9),
            fg=TEXT_LO,
            bg=PANEL,
            bd=0,
            cursor="hand2",
            command=self._backspace
        ).pack(pady=2)

        # ── Tabla de referencia rápida del código Morse ──────────────────
        self._build_reference()

    def _big_button(self, parent, text: str, bg: str, hover: str, cmd):
        """
        Crea un botón grande de acción.

        Parámetros:
            parent: frame donde colocar el botón
            text: texto del botón (puede tener saltos de línea \n)
            bg: color de fondo
            hover: color de fondo al pasar el mouse
            cmd: función a ejecutar al hacer clic
        """
        b = tk.Button(
            parent,
            text=text,
            font=("Courier New", 11, "bold"),
            fg=BG,           # texto oscuro (el fondo es claro/neón)
            bg=bg,
            activebackground=hover,
            width=7,
            height=3,
            bd=0,
            cursor="hand2",
            command=cmd
        )
        b.pack(side="left", padx=6)

    def _build_reference(self):
        """
        Construye una tabla compacta de referencia del código Morse.
        Es solo visual, no es interactiva.
        """
        ref_frame = tk.LabelFrame(
            self,
            text="Referencia del código Morse",
            font=("Courier New", 8),
            fg=TEXT_LO,
            bg=PANEL,
            bd=1
        )
        ref_frame.pack(fill="x", padx=10, pady=(4, 8))

        # Filtramos el espacio ' ' porque no es un carácter que el jugador ingrese
        items = [(k, v) for k, v in MORSE_CODE.items() if k != ' ']

        cols = 6   # número de columnas en la tabla

        for i, (ch, code) in enumerate(items):
            row = i // cols   # fila de la tabla (división entera)
            col = i % cols    # columna de la tabla (resto)

            tk.Label(
                ref_frame,
                text=f"{ch}: {code}",
                font=("Courier New", 7),
                fg=TEXT_LO,
                bg=PANEL
            ).grid(row=row, column=col, padx=4, pady=0, sticky="w")

    # ── Acciones de los botones / teclas ──────────────────────────────────

    def _dot(self):
        """Agrega un punto al símbolo que se está construyendo."""
        self._current += "."
        self._update_display()  # actualizamos lo que se ve en pantalla

    def _dash(self):
        """Agrega una raya al símbolo que se está construyendo."""
        self._current += "-"
        self._update_display()

    def _sep(self):
        """
        Termina el carácter actual y lo agrega al mensaje.
        Equivalente a la pausa entre caracteres en el código Morse real.
        """
        if not self._current:
            return   # si no hay nada ingresado, no hacemos nada

        # Decodificamos lo que se ingresó
        ch = self.decoder.decode(self._current)

        if ch:
            # Si se reconoció, lo agregamos al mensaje
            self._message += ch
            self.msg_var.set(self._message)
            self.decoded_lbl.config(text=ch, fg=GREEN_ON)  # mostramos en verde

            # Notificamos a la pantalla del juego para que ilumine el LED
            self.on_char_decoded(ch)
        else:
            # Si no se reconoció, mostramos '?' en rojo
            self.decoded_lbl.config(text="?", fg=RED_ON)

        # Limpiamos el símbolo actual para empezar uno nuevo
        self._current = ""
        self._update_display()

    def _submit(self):
        """
        Envía el mensaje completo.
        Primero termina de procesar cualquier carácter pendiente.
        """
        # Si hay símbolos sin terminar, los procesamos primero
        if self._current:
            self._sep()

        msg = self._message.strip()

        if msg:
            # Llamamos al callback con el mensaje completo
            self.on_submit(msg)
            # Limpiamos el estado para el siguiente turno
            self.reset()

    def _backspace(self):
        """
        Borra el último símbolo del carácter en construcción.
        Si no hay símbolo en construcción, borra el último carácter del mensaje.
        """
        if self._current:
            # Borramos el último símbolo (ej: ".-" → ".")
            self._current = self._current[:-1]
            self._update_display()
        elif self._message:
            # Borramos el último carácter del mensaje
            self._message = self._message[:-1]
            self.msg_var.set(self._message)

    def _update_display(self):
        """
        Actualiza el display del símbolo en construcción y el carácter decodificado.
        Se llama cada vez que cambia self._current.
        """
        # Mostramos los símbolos con espacios entre ellos para legibilidad
        # Si no hay nada, mostramos "_ _ _"
        if self._current:
            disp = "  ".join(self._current)   # ej: ".-" → ".  -"
        else:
            disp = "_ _ _"

        self.morse_disp.config(text=disp)

        # Decodificamos en tiempo real para mostrar el carácter que se está formando
        ch = self.decoder.decode(self._current)

        if ch:
            # Reconocido: lo mostramos en amarillo
            self.decoded_lbl.config(text=ch, fg=YELL_ON)
        else:
            # No reconocido aún: '?' en rojo apagado
            self.decoded_lbl.config(text="?", fg=RED_OFF)

    def reset(self):
        """Reinicia completamente el teclado Morse (limpia todo el estado)."""
        self._current = ""
        self._message = ""
        self.msg_var.set("")
        self.decoded_lbl.config(text="?", fg=RED_OFF)
        self.morse_disp.config(text="_ _ _")

    def bind_keys(self, root: tk.Tk):
        """
        Vincula las teclas del teclado físico a las acciones del widget.

        Este método debe llamarse pasando la ventana raíz (App),
        para que las teclas funcionen en toda la aplicación.

        Parámetros:
            root (tk.Tk): la ventana raíz de la aplicación
        """
        root.bind("<period>",    lambda e: self._dot())       # tecla .
        root.bind("<minus>",     lambda e: self._dash())      # tecla -
        root.bind("<space>",     lambda e: self._sep())       # tecla ESPACIO
        root.bind("<Return>",    lambda e: self._submit())    # tecla ENTER
        root.bind("<BackSpace>", lambda e: self._backspace()) # tecla BACKSPACE


# =============================================================================
# SECCIÓN 6 — PANTALLA PRINCIPAL DEL JUEGO
# =============================================================================

class GameScreen(tk.Frame):
    """
    Pantalla principal donde se desarrolla el juego.

    Contiene:
        - Panel de puntajes (arriba)
        - Frase objetivo con su código Morse
        - Panel de LEDs (LedWall) a la izquierda
        - Teclado Morse del Jugador A (MorseKeyboard) a la derecha
        - Estado de la conexión serial con la Pico W
        - Log de eventos
        - Botones de control
    """

    def __init__(self, parent, config: dict, on_back):
        """
        Parámetros:
            parent: la ventana principal (App)
            config (dict): configuración proveniente de ConfigScreen
            on_back: función a llamar para volver a la pantalla de configuración
        """
        super().__init__(parent, bg=BG)

        self.cfg     = config   # guardamos la configuración
        self.on_back = on_back  # guardamos el callback para volver

        # Creamos la lógica del juego con la configuración recibida
        self.logic = GameLogic(config)

        # Creamos el temporizador con la velocidad configurada
        self.timer = MorseTimer(config["speed"])

        # La conexión serial empieza como None (sin conectar)
        self.serial_cn = None

        # Construimos la interfaz
        self._build()

        # Intentamos conectar con la Pico W por serial
        self._connect_serial()

        # Iniciamos la primera ronda
        self._new_round()

    def _build(self):
        """Construye todos los widgets de la pantalla de juego."""

        # ── Header: puntajes y número de ronda ───────────────────────────
        hdr = tk.Frame(self, bg=PANEL)
        hdr.pack(fill="x", padx=4, pady=4)

        # Nombre del juego en el header
        tk.Label(
            hdr,
            text="STRANGER TEC",
            font=("Courier New", 18, "bold"),
            fg=RED_ON,
            bg=PANEL
        ).pack(side="left", padx=12)

        # Frame para los puntajes (centrado en el header)
        sc = tk.Frame(hdr, bg=PANEL)
        sc.pack(side="left", expand=True)

        # Creamos los puntajes de ambos jugadores en una grilla
        for col, (name, attr, color) in enumerate([
            ("JUGADOR A", "sc_a", BLUE_ON),    # Jugador A en azul
            ("JUGADOR B", "sc_b", GREEN_ON),   # Jugador B en verde
        ]):
            # Nombre del jugador
            tk.Label(sc, text=name, font=("Courier New", 9),
                     fg=color, bg=PANEL).grid(row=0, column=col*2, padx=18)

            # Variable de puntaje (StringVar se actualiza automáticamente en la GUI)
            var = tk.StringVar(value="0")
            setattr(self, attr, var)  # guardamos como self.sc_a o self.sc_b

            # Número grande del puntaje
            tk.Label(sc, textvariable=var,
                     font=("Courier New", 26, "bold"),
                     fg=color, bg=PANEL).grid(row=1, column=col*2, padx=18)

            # "vs" entre los puntajes
            if col == 0:
                tk.Label(sc, text="vs", font=("Courier New", 14),
                         fg=TEXT_LO, bg=PANEL).grid(row=1, column=1)

        # Número de ronda (arriba a la derecha)
        self.round_var = tk.StringVar(value="Ronda 1")
        tk.Label(hdr, textvariable=self.round_var,
                 font=("Courier New", 11), fg=TEXT_LO, bg=PANEL).pack(side="right", padx=10)

        # ── Barra de la frase objetivo ────────────────────────────────────
        pbar = tk.Frame(self, bg=PANEL, bd=1,
                        highlightbackground=BORDER, highlightthickness=1)
        pbar.pack(fill="x", padx=4, pady=2)

        tk.Label(pbar, text="FRASE:", font=("Courier New", 9),
                 fg=TEXT_LO, bg=PANEL).pack(side="left", padx=10)

        # La frase objetivo en amarillo grande
        self.phrase_var = tk.StringVar(value="---")
        tk.Label(pbar, textvariable=self.phrase_var,
                 font=("Courier New", 17, "bold"),
                 fg=YELL_ON, bg=PANEL).pack(side="left", padx=8)

        # Indicador del turno actual
        self.turn_var = tk.StringVar(value="")
        tk.Label(pbar, textvariable=self.turn_var,
                 font=("Courier New", 11, "bold"),
                 fg=RED_ON, bg=PANEL).pack(side="right", padx=14)

        # Código Morse de la frase (referencia visual para los jugadores)
        self.morse_phrase_var = tk.StringVar(value="")
        tk.Label(pbar, textvariable=self.morse_phrase_var,
                 font=("Courier New", 8),
                 fg=TEXT_LO, bg=PANEL,
                 wraplength=500).pack(side="left", padx=4)

        # ── Área central: panel de LEDs + entrada Morse ───────────────────
        center = tk.Frame(self, bg=BG)
        center.pack(fill="both", expand=True, padx=4)

        # Panel IZQUIERDO: panel de luces + estado de la Pico
        left = tk.Frame(center, bg=BG)
        left.pack(side="left", fill="both", expand=True, padx=4)

        # El widget del panel de luces
        self.led_wall = LedWall(left)
        self.led_wall.pack(fill="both", expand=True, pady=4)

        # Barra de estado de la Pico W
        pico_bar = tk.Frame(left, bg=PANEL)
        pico_bar.pack(fill="x", pady=2)

        tk.Label(pico_bar, text="Pico W:", font=("Courier New", 9),
                 fg=TEXT_LO, bg=PANEL).pack(side="left", padx=8)

        self.pico_msg_var = tk.StringVar(value="Sin conexión")
        tk.Label(pico_bar, textvariable=self.pico_msg_var,
                 font=("Courier New", 10, "bold"),
                 fg=GREEN_ON, bg=PANEL).pack(side="left")

        # Indicador de conexión (punto rojo/verde)
        self.serial_lbl = tk.Label(pico_bar, text="⚫ Desconectado",
                                   font=("Courier New", 9),
                                   fg=RED_ON, bg=PANEL)
        self.serial_lbl.pack(side="right", padx=10)

        # Panel DERECHO: teclado Morse del Jugador A
        right = tk.Frame(center, bg=BG)
        right.pack(side="right", fill="both", expand=True, padx=4)

        # El widget del teclado Morse
        self.morse_kb = MorseKeyboard(
            right,
            on_char_decoded=self._on_char,    # se llama al decodificar un char
            on_submit=self._on_submit_a,       # se llama al enviar el mensaje
        )
        self.morse_kb.pack(fill="both", expand=True, pady=4)

        # Vinculamos las teclas del teclado físico
        self.morse_kb.bind_keys(self.winfo_toplevel())

        # ── Log de eventos ────────────────────────────────────────────────
        log_f = tk.Frame(right, bg=PANEL)
        log_f.pack(fill="x", pady=2)

        tk.Label(log_f, text="LOG", font=("Courier New", 8),
                 fg=TEXT_LO, bg=PANEL).pack(anchor="w", padx=8)

        # Área de texto solo de lectura para mostrar eventos del sistema
        self.log = tk.Text(
            log_f,
            height=4,
            font=("Courier New", 8),
            fg=TEXT_HI,
            bg="#0a0a0a",
            state="disabled",  # solo lectura (nosotros escribimos con _log())
            bd=0
        )
        self.log.pack(fill="x", padx=8, pady=(0, 4))

        # ── Footer: botones de control ────────────────────────────────────
        footer = tk.Frame(self, bg=PANEL)
        footer.pack(fill="x", padx=4, pady=4)

        for txt, color, cmd in [
            ("◀ Configuración",    TEXT_LO,  self._back),
            ("↻ Nueva ronda",      YELL_ON,  self._new_round),
            ("▶ Reproducir frase", GREEN_ON, self._replay),
        ]:
            tk.Button(
                footer, text=txt,
                font=("Courier New", 9),
                fg=color, bg=PANEL,
                bd=0, cursor="hand2",
                command=cmd
            ).pack(side="left", padx=10)

        # Información del modo de juego (a la derecha del footer)
        info = (f"Modo: {self.cfg['game_mode'].upper()}  ·  "
                f"Velocidad: {self.cfg['speed']}  ·  "
                f"Tipo: {self.cfg['play_mode']}")
        tk.Label(footer, text=info, font=("Courier New", 8),
                 fg=TEXT_LO, bg=PANEL).pack(side="right", padx=10)

    # ── Comunicación serial con la Pico W ─────────────────────────────────

    def _connect_serial(self):
        """
        Intenta abrir la conexión serial con la Pico W.
        Si falla, el juego puede seguir en modo solo-PC (sin la maqueta).
        """
        port = self.cfg.get("port", "")

        if not port:
            self._log("Sin puerto serial configurado.")
            return

        try:
            # Abrimos el puerto serial: 115200 baud, timeout de 0.1s
            # 115200 es la velocidad estándar para MicroPython
            self.serial_cn = serial.Serial(port, 115200, timeout=0.1)
            self.serial_lbl.config(text="🟢 Conectado", fg=GREEN_ON)
            self._log(f"Conectado al puerto {port}")

            # Lanzamos un hilo para leer mensajes de la Pico en segundo plano
            threading.Thread(target=self._serial_reader, daemon=True).start()

        except Exception as e:
            # Si falla la conexión, mostramos el error pero no cerramos el programa
            self._log(f"Error al conectar: {e}")
            self.serial_lbl.config(text="⚫ Error", fg=RED_ON)

    def _serial_reader(self):
        """
        Hilo secundario que lee mensajes de la Pico W continuamente.

        Este método corre en un hilo separado para no bloquear la GUI.
        Cuando llega un mensaje, lo procesa en el hilo principal usando after().
        """
        while self.serial_cn and self.serial_cn.is_open:
            try:
                # readline() espera hasta recibir '\n' o hasta el timeout
                line = self.serial_cn.readline().decode("utf-8", errors="ignore").strip()

                if line:
                    # Procesamos el mensaje en el hilo principal de tkinter
                    # (nunca modificar la GUI desde un hilo secundario)
                    self.after(0, self._process_pico, line)

            except Exception:
                # Si hay un error de lectura, salimos del hilo
                break

    def _process_pico(self, msg: str):
        """
        Procesa un mensaje recibido de la Pico W.

        Protocolo de mensajes (ver también game_logic.py):
            READY         → la Pico se reinició y está lista
            MSG:<texto>   → el Jugador B terminó de ingresar este mensaje
            LED:<char>    → la Pico está mostrando este carácter en sus LEDs
            DOT           → el Jugador B presionó el botón (punto)
            DASH          → el Jugador B presionó el botón (raya)
            PONG          → respuesta a nuestro PING (verificación de conexión)

        Parámetros:
            msg (str): el mensaje recibido, sin el '\n' al final
        """
        self._log(f"Pico → PC: {msg}")
        # Mostramos el mensaje en la barra de estado (máx 50 caracteres)
        self.pico_msg_var.set(msg[:50])

        if msg == "READY":
            # La Pico está lista: le enviamos la frase actual y la velocidad
            self._send_pico(f"PHRASE:{self.logic.current_phrase}")
            self._send_pico(f"SPEED:{self.cfg['speed']}")

        elif msg.startswith("MSG:"):
            # El Jugador B envió su respuesta → la evaluamos
            player_b_answer = msg[4:].strip()
            self._evaluate_b(player_b_answer)

        elif msg.startswith("LED:"):
            # La Pico está mostrando un carácter en sus LEDs físicos
            # Sincronizamos visualmente en la GUI
            ch = msg[4:].strip()
            self.led_wall.flash_char(ch)

        elif msg in ("DOT", "DASH"):
            # El Jugador B presionó el botón → mostramos en el log
            sym = "." if msg == "DOT" else "-"
            self._log(f"  Jugador B ingresó: {sym}")

    def _send_pico(self, msg: str):
        """
        Envía un mensaje a la Pico W por la conexión serial.

        Parámetros:
            msg (str): el mensaje a enviar (sin '\n', lo agregamos aquí)
        """
        if self.serial_cn and self.serial_cn.is_open:
            try:
                # Codificamos a bytes y agregamos '\n' como terminador
                self.serial_cn.write((msg + "\n").encode())
                self._log(f"PC → Pico: {msg}")
            except Exception as e:
                self._log(f"Error al enviar: {e}")

    # ── Flujo principal del juego ──────────────────────────────────────────

    def _new_round(self):
        """
        Inicia una nueva ronda:
            1. Limpia el teclado y el panel de LEDs
            2. Selecciona una nueva frase
            3. Actualiza la interfaz con la frase y su código Morse
            4. Envía la frase a la Pico W
            5. Anima la frase en el panel de LEDs
        """
        self.morse_kb.reset()    # limpiamos el teclado Morse
        self.led_wall.clear_all()  # apagamos todos los LEDs

        # Seleccionamos una nueva frase (desde game_logic.py)
        phrase = self.logic.new_phrase()

        # Actualizamos los widgets del header
        self.phrase_var.set(phrase)
        self.round_var.set(f"Ronda {self.logic.round_num}")
        self.turn_var.set("TURNO: Jugador A")

        # Mostramos el código Morse de la frase como referencia
        self.morse_phrase_var.set(text_to_morse(phrase))

        self._log(f"=== Ronda {self.logic.round_num}: '{phrase}' ===")

        # Enviamos la frase y la velocidad a la Pico W
        self._send_pico(f"PHRASE:{phrase}")
        self._send_pico(f"SPEED:{self.cfg['speed']}")

        # Animamos la frase en el panel de LEDs de la GUI
        self.led_wall.animate_phrase(phrase, self.timer)

    def _replay(self):
        """
        Vuelve a animar la frase actual en el panel de LEDs.
        Útil si el jugador quiere verla de nuevo antes de responder.
        """
        self.led_wall.animate_phrase(self.logic.current_phrase, self.timer)

    def _on_char(self, ch: str):
        """
        Callback: se llama cuando el Jugador A decodifica un carácter.
        Iluminamos brevemente el LED correspondiente en el panel.

        Parámetros:
            ch (str): el carácter decodificado, ej: 'A'
        """
        self.led_wall.flash_char(ch, 400)

    def _on_submit_a(self, message: str):
        """
        Callback: se llama cuando el Jugador A envía su mensaje completo.
        Evaluamos la respuesta, actualizamos el puntaje y mostramos resultados.

        Parámetros:
            message (str): el mensaje que ingresó el Jugador A
        """
        # Evaluamos la respuesta con la lógica del juego
        result = self.logic.evaluate(message, 'A')

        # Actualizamos el puntaje en el header
        self.sc_a.set(str(self.logic.score_a))

        # Escribimos en el log
        self._log(
            f"Jugador A: '{message}' → "
            f"{result['correct']}/{result['total']} correctos · "
            f"{result['score']} pts"
        )

        # Construimos el detalle de la evaluación para mostrar en el popup
        detail_text = self._build_detail_str(result)

        # Cambiamos el indicador de turno
        self.turn_var.set("TURNO: Jugador B (Maqueta)")

        # Mostramos los resultados del turno A en una ventana emergente
        messagebox.showinfo(
            "Turno A completado",
            f"Mensaje enviado:  {message}\n"
            f"Frase objetivo:   {result['target']}\n\n"
            f"{detail_text}\n"
            f"Puntos obtenidos: {result['score']}\n\n"
            "Ahora es el turno del Jugador B en la maqueta.\n"
            "Espera a que ingrese su respuesta con el botón."
        )

        # Le enviamos la frase a la Pico para que el Jugador B la vea
        self._send_pico(f"PHRASE:{self.logic.current_phrase}")

    def _evaluate_b(self, message: str):
        """
        Evalúa la respuesta del Jugador B (recibida desde la Pico W).
        Muestra los resultados de la ronda completa.

        Parámetros:
            message (str): el mensaje que ingresó el Jugador B en la maqueta
        """
        # Evaluamos la respuesta
        result = self.logic.evaluate(message, 'B')

        # Actualizamos el puntaje del Jugador B
        self.sc_b.set(str(self.logic.score_b))

        self._log(
            f"Jugador B: '{message}' → "
            f"{result['correct']}/{result['total']} correctos · "
            f"{result['score']} pts"
        )

        # Determinamos quién ganó esta ronda
        winner = self.logic.round_winner()

        detail_text = self._build_detail_str(result)

        # Mostramos el resultado final de la ronda
        messagebox.showinfo(
            f"Resultado — Ronda {self.logic.round_num}",
            f"Frase objetivo:  {result['target']}\n\n"
            f"Jugador A:  {self.logic.score_a} pts totales\n"
            f"Jugador B:  {self.logic.score_b} pts totales\n\n"
            f"{detail_text}\n"
            f"Ganador de la ronda: {winner}"
        )

    @staticmethod
    def _build_detail_str(result: dict) -> str:
        """
        Construye un string con el detalle carácter por carácter de la evaluación.
        Se muestra en los popups de resultados.

        Parámetros:
            result (dict): el resultado retornado por GameLogic.evaluate()

        Retorna:
            str: texto con ✓ y ✗ por cada posición
        """
        lines = []
        for d in result['details']:
            mark     = "✓" if d['correct'] else "✗"
            got_str  = d['got'] if d['got'] else "—"
            lines.append(
                f"  {mark} pos {d['pos']+1}: "
                f"esperado '{d['expected']}' "
                f"→ recibido '{got_str}'"
            )
        return "\n".join(lines)

    def _back(self):
        """
        Regresa a la pantalla de configuración.
        Cierra la conexión serial antes de salir.
        """
        if self.serial_cn and self.serial_cn.is_open:
            self.serial_cn.close()
        self.on_back()

    def _log(self, msg: str):
        """
        Agrega un mensaje al log de eventos con timestamp.

        El log es un Text widget en modo solo lectura.
        Para escribir en él, lo habilitamos temporalmente,
        escribimos y lo volvemos a deshabilitar.

        Parámetros:
            msg (str): el mensaje a registrar
        """
        self.log.config(state="normal")
        ts = time.strftime("%H:%M:%S")    # hora:minuto:segundo
        self.log.insert("end", f"[{ts}] {msg}\n")
        self.log.see("end")               # hace scroll hasta el final
        self.log.config(state="disabled")


# =============================================================================
# SECCIÓN 7 — APLICACIÓN PRINCIPAL (raíz de la GUI)
# =============================================================================
#
# Esta clase es el punto de entrada de toda la aplicación.
# Hereda de tk.Tk, que es la ventana principal de tkinter.
# Se encarga de mostrar y cambiar entre las pantallas.

class App(tk.Tk):
    """
    Ventana principal de la aplicación.
    Gestiona la navegación entre las pantallas (ConfigScreen ↔ GameScreen).
    """

    def __init__(self):
        """Crea la ventana principal e inicia la aplicación."""
        super().__init__()

        # Propiedades de la ventana
        self.title("StrangerTEC Morse Translator")
        self.configure(bg=BG)
        self.geometry("1280x800")
        self.minsize(960, 640)   # tamaño mínimo para que no se deforme

        # Centramos la ventana en la pantalla del usuario
        self.update_idletasks()  # necesario para que winfo_screenwidth() sea preciso
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"1280x800+{(sw-1280)//2}+{(sh-800)//2}")

        # Variable que guarda el frame/pantalla actual
        self._frame = None

        # Mostramos el splash screen (aparece sobre la ventana principal)
        SplashScreen(self)

        # Después de 2.5 segundos (tiempo del splash), mostramos la configuración
        # El splash dura ~4 * 420ms + 350ms ≈ 2030ms. Usamos 2500ms con margen.
        self.after(2500, self._show_config)

    def _show_config(self):
        """Muestra la pantalla de configuración."""
        self._switch(ConfigScreen(self, on_start=self._show_game))

    def _show_game(self, config: dict):
        """
        Muestra la pantalla del juego con la configuración dada.

        Parámetros:
            config (dict): configuración de ConfigScreen._start()
        """
        self._switch(GameScreen(self, config, on_back=self._show_config))

    def _switch(self, frame: tk.Frame):
        """
        Reemplaza la pantalla actual por la nueva.

        Destruimos la pantalla anterior para liberar memoria.
        Luego expandimos la nueva para que ocupe toda la ventana.

        Parámetros:
            frame (tk.Frame): la nueva pantalla a mostrar
        """
        if self._frame:
            self._frame.destroy()   # liberar los widgets anteriores

        self._frame = frame
        frame.pack(fill="both", expand=True)


# =============================================================================
# PUNTO DE ENTRADA DEL PROGRAMA
# =============================================================================
#
# Esta condición verifica si este archivo se está ejecutando directamente
# (no siendo importado por otro módulo).
# Es una convención estándar de Python.

if __name__ == "__main__":
    app = App()      # creamos la aplicación
    app.mainloop()   # iniciamos el loop de eventos de tkinter
                     # este loop se ejecuta hasta que se cierra la ventana
