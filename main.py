"""
El beso de puntos: animación romántica inspirada en "El beso" de Gustav Klimt (1907-1908)
------------------------------------------------------------------------------------------
Miles de puntos dorados se juntan primero en un corazón y luego se despliegan, desde el
beso hacia afuera, hasta formar el cuadro. Después la cámara se acerca al abrazo, al
vestido de flores y al prado. Pan de oro que cae, destellos y música de fondo.

Requisitos:   pip install pygame
Ejecutar:     python main.py            (en tu computador)
En la web:    pip install pygbag
              pygbag carpeta_del_proyecto   ->  abre http://localhost:8000

El cuadro se dibuja completamente por código (no necesita ninguna imagen).
Archivo opcional en la misma carpeta que main.py:
  cancion.ogg    la música

Controles:
  ESPACIO / →   siguiente escena
  ←             escena anterior
  M             pausar / reanudar la música
  S             guardar captura (beso.png)
  ESC           salir
"""
import asyncio
import math
import os
import random
import sys

import pygame

# trabajar siempre desde la carpeta de main.py (para encontrar la canción), se ejecute desde donde se ejecute
try:
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
except Exception:
    pass

# ---------------------------------------------------------------------------
# Personaliza aquí
# ---------------------------------------------------------------------------
ANCHO, ALTO = 1000, 760
FPS = 60
EN_LA_WEB = sys.platform == "emscripten"     # True cuando corre en el navegador (pygbag)
N_PUNTOS = 9000 if EN_LA_WEB else 15000      # puntos que viajan y forman el cuadro
N_FONDO = 45000 if EN_LA_WEB else 90000      # puntos fijos que rellenan el cuadro al final
BRILLO = 0.22                # fracción de puntos que titilan como luces
SEGUNDOS_POR_ESCENA = 14
DEDICATORIA = ["Te amo, yo solo te amo"]          # va debajo del mensaje, con letra grande
MENSAJE = ["Es increíble como cada momento contigo, se convierte en algo que memorar.",   # arriba, más pequeño
           "Por lejos, tu me complementas en todos los sentidos."]
SOMBRA = 185                 # brillo del cuadro bajo los puntos (0 = solo puntos, 255 = cuadro completo)

FONDO = (14, 9, 4)           # café muy oscuro, casi negro
ORO = (232, 182, 70)

# ---------------------------------------------------------------------------
# MÚSICA DE FONDO: copia tu canción en la misma carpeta que main.py con
# alguno de estos nombres. Se usa el primero que encuentre.
#   - "cancion.ogg"  -> funciona en el computador y en el navegador (recomendado)
#   - "cancion.mp3"  -> funciona en el computador; en el navegador puede fallar
# ---------------------------------------------------------------------------
CANCIONES = ["cancion.ogg", "cancion.mp3"]
VOLUMEN = 0.45               # de 0.0 (silencio) a 1.0 (máximo)

# Escenas: (título, recorte del lienzo (x, y, ancho, alto) en un lienzo de 800 x 800,
#           punto donde nace todo (el beso) en esas mismas coordenadas, ancho máximo en pantalla)
ESCENAS = [
    ("El beso", (0, 0, 800, 800), (440, 105), 600),
    ("El abrazo", (240, 0, 360, 360), (440, 105), 600),
    ("El vestido de flores", (330, 170, 300, 300), (435, 260), 600),
    ("El prado", (0, 520, 800, 280), (600, 580), 900),
]
CAJA = (ANCHO / 2, 140, ALTO - 18)   # centro x, borde superior y borde inferior del cuadro


# ---------------------------------------------------------------------------
# Utilidades de color
# ---------------------------------------------------------------------------
def mezclar(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(a + (b - a) * t for a, b in zip(c1, c2))


def variar(c, cant=14):
    return tuple(max(0, min(255, v + random.uniform(-cant, cant))) for v in c)


def aclarar(c, t):
    return mezclar(c, (255, 255, 255), t)


def luminancia(c):
    return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]


def tono(c, luz):
    if luz <= 1:
        return tuple(v * luz for v in c)
    return aclarar(c, min(1.0, luz - 1))


def es_dorado(c):
    r, g, b = c[:3]
    return r > 150 and g > 110 and b < 110 and r > b + 70


def en_corazon(t):
    """Punto del contorno de un corazón (t en radianes), radio ~1, y hacia abajo."""
    x = 16 * math.sin(t) ** 3
    y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
    return x / 16, -y / 16


def punto_corazon():
    """Punto al azar dentro de un corazón de radio ~1."""
    t = random.uniform(0, 2 * math.pi)
    d = math.sqrt(random.random())
    x, y = en_corazon(t)
    return x * d, y * d + 0.1 * (1 - d)


# ---------------------------------------------------------------------------
# El cuadro, dibujado por código (coordenadas de un lienzo de 800 x 800)
# ---------------------------------------------------------------------------
LIENZO = 800
RESOLUCION = 2               # el lienzo se pinta al doble de tamaño: los acercamientos quedan nítidos

ORO_FONDO = (186, 148, 60)
ORO_MANTO = (226, 182, 52)
ORO_CLARO = (248, 214, 100)
ORO_LINEA = (196, 150, 42)
NEGRO = (28, 22, 18)
PIEL = (243, 228, 205)
PIEL_SOMBRA = (220, 196, 168)
CONTORNO_PIEL = (175, 140, 110)
COBRE = (160, 88, 42)

# silueta de la pareja envuelta en el manto dorado (incluye las piernas de ella, a la derecha)
MANTO = [(218, 120), (225, 70), (245, 35), (280, 12), (320, 4), (370, 4), (430, 0), (472, 12),
         (502, 30), (527, 55), (545, 88), (553, 125), (553, 165), (560, 215), (568, 275),
         (575, 345), (582, 415), (590, 470), (606, 505), (626, 520), (642, 542), (646, 578),
         (636, 606), (600, 622), (560, 640), (500, 648), (420, 652), (330, 648), (270, 644),
         (240, 622), (222, 580), (215, 480), (214, 300), (215, 200)]
# túnica de él (rectángulos negros y plateados), a la izquierda
TUNICA = [(218, 120), (225, 70), (245, 35), (280, 12), (300, 14), (300, 92), (340, 96),
          (380, 100), (398, 112), (384, 150), (374, 200), (370, 260), (372, 330), (378, 400),
          (385, 480), (392, 560), (396, 648), (330, 648), (270, 644), (240, 622), (222, 580),
          (215, 480), (214, 300), (215, 200)]
# vestido de ella (círculos de flores), franja central
VESTIDO = [(372, 185), (420, 176), (470, 178), (492, 192), (494, 260), (490, 330), (492, 400),
           (497, 470), (502, 540), (507, 612), (460, 628), (396, 640), (392, 560), (385, 480),
           (378, 400), (372, 330), (370, 260), (372, 200)]
# hombro y brazo de ella
BRAZO = [(400, 152), (452, 150), (482, 164), (476, 180), (440, 186), (412, 202), (402, 240),
         (406, 280), (398, 302), (378, 298), (372, 252), (378, 205), (388, 172)]
# cuello y cara de él, inclinado sobre ella (se ve bajo el pelo)
CUELLO_EL = [(298, 30), (312, 16), (334, 8), (360, 6), (372, 22), (374, 48), (384, 74),
             (404, 88), (430, 94), (446, 98), (430, 106), (396, 104), (360, 100), (326, 96),
             (304, 88), (298, 60)]
PELO_EL = [(366, 22), (384, 6), (420, 1), (456, 9), (479, 28), (486, 55), (474, 78),
           (448, 91), (414, 95), (390, 87), (373, 63), (366, 42)]
# el pelo de ella: una corona cobriza que rodea su cabeza, pegada a la cara
PELO_ELLA = [(452, 72), (470, 54), (492, 50), (512, 61), (530, 81), (542, 108), (546, 140),
             (540, 168), (524, 186), (506, 186), (488, 176), (494, 146), (488, 112),
             (474, 92), (458, 84)]
PIES = [(596, 538), (610, 528), (626, 527), (638, 538), (645, 556), (646, 578), (641, 598),
        (632, 610), (621, 607), (614, 592), (606, 574), (598, 556)]
# el prado: cubre el borde de abajo de la túnica y termina en un corte a la derecha
PRADO = [(0, 578), (100, 566), (190, 568), (224, 588), (252, 638), (330, 652), (420, 656),
         (500, 653), (560, 648), (612, 632), (652, 640), (662, 700), (656, 760), (650, 800), (0, 800)]


def dentro(x, y, poli):
    adentro = False
    j = len(poli) - 1
    for i in range(len(poli)):
        xi, yi = poli[i]
        xj, yj = poli[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            adentro = not adentro
        j = i
    return adentro


def al_azar_en(poli, rnd):
    xs, ys = [p[0] for p in poli], [p[1] for p in poli]
    while True:
        x, y = rnd.uniform(min(xs), max(xs)), rnd.uniform(min(ys), max(ys))
        if dentro(x, y, poli):
            return x, y


def pintar_el_beso(semilla=1907):
    """Dibuja una versión de "El beso" con figuras simples y devuelve la superficie."""
    rnd = random.Random(semilla)
    S = RESOLUCION
    lienzo = pygame.Surface((LIENZO * S, LIENZO * S))

    def P(x, y):
        return (round(x * S), round(y * S))

    def poli(puntos, color, ancho=0):
        pygame.draw.polygon(lienzo, color, [P(x, y) for x, y in puntos], int(ancho * S))

    def curva(puntos, color, ancho=1, cerrada=False):
        pygame.draw.lines(lienzo, color, cerrada, [P(x, y) for x, y in puntos], max(1, int(ancho * S)))

    def circulo(x, y, r, color, ancho=0):
        pygame.draw.circle(lienzo, color, P(x, y), max(1, r * S), ancho and max(1, int(ancho * S)))

    def elipse(x, y, rx, ry, color, ancho=0):
        pygame.draw.ellipse(lienzo, color, pygame.Rect((x - rx) * S, (y - ry) * S, 2 * rx * S, 2 * ry * S),
                            ancho and max(1, int(ancho * S)))

    def linea(a, b, color, ancho=1):
        pygame.draw.line(lienzo, color, P(*a), P(*b), max(1, int(ancho * S)))

    def rect(x, y, w, h, color, ancho=0):
        pygame.draw.rect(lienzo, color, pygame.Rect(x * S, y * S, w * S, h * S), int(ancho * S))

    def espiral(x, y, r, color, vueltas=2.2, ancho=1):
        pts = [(x + math.cos(a) * r * a / (vueltas * 6.28), y + math.sin(a) * r * a / (vueltas * 6.28))
               for a in [k * 0.25 for k in range(int(vueltas * 6.28 / 0.25))]]
        if len(pts) > 1:
            curva(pts, color, ancho)

    def flor(x, y, r, petalo, centro, n=5):
        for k in range(n):
            a = k * 6.283 / n
            circulo(x + math.cos(a) * r * 0.55, y + math.sin(a) * r * 0.55, r * 0.5, petalo)
        circulo(x, y, r * 0.35, centro)

    def estrella(x, y, r, color):
        for k in range(5):
            a = k * 6.283 / 5 - 1.57
            linea((x, y), (x + math.cos(a) * r, y + math.sin(a) * r), color, 1.4)

    def roseta(x, y, r, c1, c2):
        """Flor circular del vestido: anillos concéntricos."""
        circulo(x, y, r, c1)
        circulo(x, y, r * 0.72, c2, max(1, r * 0.22))
        circulo(x, y, r * 0.3, (250, 238, 215))
        circulo(x, y, r, tono(c1, 0.7), 0.8)

    # 1. fondo de pan de oro, salpicado
    lienzo.fill(ORO_FONDO)
    for _ in range(14000):
        x, y = rnd.uniform(0, LIENZO), rnd.uniform(0, LIENZO)
        circulo(x, y, rnd.choice((0.5, 0.7, 1, 1.4)), tono(variar(ORO_FONDO, 8), rnd.uniform(0.84, 1.14)))
    for _ in range(40):                                     # placas cuadradas de oro, apenas visibles
        x, y = rnd.uniform(560, 800), rnd.uniform(0, 600)
        if x < 600 and y > 200:
            continue
        rect(x, y, rnd.uniform(15, 35), rnd.uniform(15, 35), tono(ORO_FONDO, rnd.uniform(1.03, 1.08)))
    for _ in range(160):                                    # motas brillantes
        circulo(rnd.uniform(0, LIENZO), rnd.uniform(0, LIENZO), rnd.uniform(0.8, 1.6), (238, 205, 110))

    # 2. el manto dorado con su aureola
    poli([(x + (x - 400) * 0.02, y + (y - 330) * 0.015) for x, y in MANTO], (236, 200, 95))   # halo
    poli(MANTO, ORO_MANTO)
    for _ in range(330):                                    # espirales grabadas en el oro
        x, y = al_azar_en(MANTO, rnd)
        espiral(x, y, rnd.uniform(5, 10), ORO_LINEA, ancho=0.9)
    for _ in range(70):                                     # manto de él a la derecha: anillos con centro rojo
        x, y = al_azar_en(MANTO, rnd)
        if x < 498 or y < 190 or y > 500:
            continue
        r = rnd.uniform(5, 10)
        circulo(x, y, r, tono(ORO_MANTO, 1.08))
        circulo(x, y, r, ORO_LINEA, 1)
        circulo(x, y, r * 0.62, rnd.choice(((200, 195, 185), (235, 230, 215), (215, 170, 60))), max(1, r * 0.2))
        circulo(x, y, r * 0.25, rnd.choice(((210, 60, 40), (210, 60, 40), (240, 235, 220))))

    # 3. la túnica de él: columnas de rectángulos negros, blancos y plateados
    poli(TUNICA, (228, 186, 58))
    for x0 in range(218, 392, 15):                          # recorrido en columnas, como en el cuadro
        y = rnd.uniform(85, 120)
        while y < 640:
            w = rnd.uniform(6, 12)
            h = rnd.uniform(16, 48)
            x = x0 + rnd.uniform(-2, 2)
            esquinas = ((x, y), (x + w, y), (x, y + h), (x + w, y + h))
            if all(dentro(a, b, TUNICA) for a, b in esquinas) and not (220 <= y <= 300 and x < 300 and rnd.random() < 0.7):
                c = rnd.choice((NEGRO, NEGRO, NEGRO, (240, 238, 228), (240, 238, 228), (182, 176, 160)))
                rect(x - 1.2, y - 1.2, w + 2.4, h + 2.4, (246, 220, 130))
                rect(x, y, w, h, c)
                if c == NEGRO and rnd.random() < 0.45:
                    rect(x + w * 0.28, y + h * 0.2, w * 0.44, h * 0.18, (240, 230, 200))
                elif c != NEGRO and rnd.random() < 0.4:
                    rect(x + w * 0.3, y + h * 0.3, w * 0.4, h * 0.4, NEGRO)
            y += h + rnd.uniform(10, 34)
    for x, y, w, h in ((272, 100, 38, 56), (228, 152, 16, 62), (274, 568, 14, 46), (372, 560, 18, 64)):
        rect(x - 2, y - 2, w + 4, h + 4, (246, 220, 130))   # paneles negros grandes
        rect(x, y, w, h, NEGRO)
    for _ in range(55):                                     # remolinos de oro sobre la túnica
        x, y = al_azar_en(TUNICA, rnd)
        espiral(x, y, rnd.uniform(4, 8), ORO_LINEA, ancho=1)
    poli(TUNICA, ORO_LINEA, 0.8)

    # 4. el vestido de ella, con un fondo verdoso bajo las flores
    poli(VESTIDO, (236, 196, 78))
    for _ in range(110):                                    # anillitos y cuadritos sueltos
        x, y = al_azar_en(VESTIDO, rnd)
        c = rnd.choice(((60, 50, 40), (200, 120, 60), (120, 130, 190), (230, 225, 210), (110, 150, 90)))
        if rnd.random() < 0.5:
            circulo(x, y, rnd.uniform(1.8, 3.2), c, 1)
        else:
            rect(x, y, 4, 4, c, 0.8)
    for _ in range(18):                                     # cuadritos dorados del pecho
        x, y = rnd.uniform(418, 482), rnd.uniform(182, 240)
        rect(x, y, rnd.uniform(5, 8), rnd.uniform(5, 8), (180, 150, 120), 1)
    for _ in range(9):                                      # óvalos claros grandes
        x, y = al_azar_en(VESTIDO, rnd)
        if y > 250:
            elipse(x, y, 7, 5, (240, 232, 205))
            elipse(x, y, 7, 5, ORO_LINEA, 0.8)
    poli(VESTIDO, ORO_LINEA, 0.8)

    # 5. el brazo y el hombro de ella
    poli(BRAZO, PIEL_SOMBRA)
    poli([(x + (440 - x) * 0.05, y + (220 - y) * 0.03) for x, y in BRAZO], PIEL)
    poli(BRAZO, CONTORNO_PIEL, 0.8)

    # racimos de flores del vestido (encima del brazo, como en el cuadro)
    racimos = [((412, 214), 26, 20, ((225, 70, 35), (250, 140, 70)), (120, 175, 140)),
               ((452, 288), 34, 30, ((170, 70, 160), (235, 150, 205)), (110, 170, 130)),
               ((405, 362), 24, 22, ((50, 65, 190), (110, 130, 230)), None),
               ((452, 448), 22, 20, ((165, 60, 120), (225, 120, 175)), (110, 160, 120)),
               ((440, 566), 30, 22, ((225, 70, 35), (250, 140, 70)), (110, 160, 120))]
    for (cx, cy), rx, ry, (c1, c2), fondo in racimos:
        if fondo:
            elipse(cx, cy, rx * 0.8, ry * 0.8, mezclar(fondo, (236, 196, 78), 0.35))
        for _ in range(int(rx * ry / 32) + 8):
            a, d = rnd.uniform(0, 6.28), math.sqrt(rnd.random())
            x, y = cx + math.cos(a) * rx * d * 0.85, cy + math.sin(a) * ry * d * 0.85
            c = (c1, c2) if rnd.random() < 0.8 else ((50, 65, 190), (110, 130, 230))
            roseta(x, y, rnd.uniform(4.5, 7), *c)
    for x, y in ((382, 300), (384, 330), (470, 520), (420, 600)):
        roseta(x, y, 5, (60, 70, 190), (120, 140, 230))

    # 6. los pies de ella y las piernas bajo el manto
    poli(PIES, PIEL_SOMBRA)
    poli([(x - 1, y - 1) for x, y in PIES], PIEL)
    poli(PIES, CONTORNO_PIEL, 0.8)
    for k in range(5):                                      # dedos
        curva([(612 + k * 5, 596 - k * 3), (616 + k * 5, 604 - k * 3)], CONTORNO_PIEL, 0.8)
    curva([(600, 560), (622, 548), (640, 556)], CONTORNO_PIEL, 0.8)     # tobillo

    # 7. el prado de flores (tapa el borde de la túnica)
    poli(PRADO, (122, 168, 62))
    for _ in range(3200):                                   # hierba
        x, y = al_azar_en(PRADO, rnd)
        c = rnd.choice(((80, 135, 50), (135, 185, 65), (165, 200, 75), (70, 115, 55), (190, 200, 80)))
        linea((x, y), (x + rnd.uniform(-3, 3), y - rnd.uniform(3, 9)), c, 1.3)
    flores = [((165, 115, 210), (240, 230, 120)), ((70, 95, 210), (250, 245, 235)),
              ((245, 225, 80), (230, 140, 40)), ((250, 250, 240), (240, 200, 70)),
              ((225, 70, 55), (250, 210, 90)), ((235, 150, 190), (255, 240, 120)),
              ((90, 120, 220), (250, 250, 250))]
    for _ in range(2000):
        x, y = al_azar_en(PRADO, rnd)
        petalo, centro = rnd.choice(flores)
        flor(x, y, rnd.uniform(2.2, 4.5) * (0.8 + 0.4 * (y - 570) / 230), variar(petalo, 15), centro)
    for _ in range(26):                                     # campanillas moradas grandes
        x, y = al_azar_en(PRADO, rnd)
        if x > 560:
            continue
        flor(x, y, rnd.uniform(8, 11), (175, 120, 220), (250, 225, 110), n=5)
        circulo(x, y, 2, (110, 70, 150))
    for k in range(20):                                     # enredaderas doradas que cuelgan del borde
        x0 = 560 + k * 4.6 + rnd.uniform(-2, 2)
        y0 = 612 + rnd.uniform(-8, 8)
        largo = rnd.uniform(80, 180)
        prev = (x0, y0)
        for j in range(1, 16):
            s = j / 15
            p = (x0 + math.sin(s * 3 + k) * 5 + s * 8, y0 + s * largo)
            linea(prev, p, (205, 178, 70), 1.1)
            if j % 2 == 0:
                c = rnd.choice(((240, 215, 90), (150, 185, 70), (232, 130, 60)))
                poli([(p[0] - 3, p[1]), (p[0] + 3, p[1]), (p[0], p[1] + 5)], c)
            prev = p

    # 8. las cabezas
    # cuello y cara de él
    poli(CUELLO_EL, PIEL_SOMBRA)
    poli([(x + (360 - x) * 0.04, y + (55 - y) * 0.06) for x, y in CUELLO_EL], PIEL)
    poli(CUELLO_EL, CONTORNO_PIEL, 0.8)
    poli([(300, 70), (330, 78), (370, 86), (410, 96), (440, 100), (396, 104), (330, 96), (302, 88)], PIEL_SOMBRA)
    curva([(318, 30), (340, 22), (362, 26)], CONTORNO_PIEL, 0.8)      # pliegue del cuello
    # corona cobriza de ella, detrás de su cara y unida a ella
    poli(PELO_ELLA, COBRE)
    for _ in range(140):                                    # mechones
        x, y = al_azar_en(PELO_ELLA, rnd)
        linea((x, y), (x + rnd.uniform(2, 5), y + rnd.uniform(-1, 5)), rnd.choice(((130, 68, 32), (185, 110, 55))), 1)
    for _ in range(26):                                     # flores azules y estrellas blancas
        x, y = al_azar_en(PELO_ELLA, rnd)
        if rnd.random() < 0.6:
            flor(x, y, rnd.uniform(3.5, 5), (55, 70, 200), (240, 240, 250))
        else:
            estrella(x, y, rnd.uniform(3.5, 5), (250, 248, 240))
    poli(PELO_ELLA, (120, 62, 30), 0.8)
    # el rostro de ella: de lado, mirando hacia arriba, con los ojos cerrados
    cara = pygame.Surface((64 * S, 84 * S), pygame.SRCALPHA)
    def C(x, y):
        return (round(x * S), round(y * S))
    pygame.draw.ellipse(cara, PIEL, pygame.Rect(0, 0, 64 * S, 84 * S))
    pygame.draw.ellipse(cara, CONTORNO_PIEL, pygame.Rect(0, 0, 64 * S, 84 * S), S)
    for ex in (19, 45):                                     # párpados cerrados y cejas
        pygame.draw.arc(cara, (85, 50, 38), pygame.Rect((ex - 9) * S, 31 * S, 18 * S, 8 * S), 3.4, 6.0, 2 * S)
        pygame.draw.arc(cara, (140, 95, 70), pygame.Rect((ex - 8) * S, 22 * S, 16 * S, 7 * S), 0.4, 2.7, S)
    pygame.draw.lines(cara, (200, 165, 135), False, [C(33, 36), C(31, 50), C(35, 52)], S)   # nariz
    for bx in (14, 50):                                     # rubor suave
        pygame.draw.ellipse(cara, (247, 208, 194), pygame.Rect((bx - 7) * S, 47 * S, 14 * S, 7 * S))
    pygame.draw.ellipse(cara, (205, 70, 55), pygame.Rect(25 * S, 59 * S, 14 * S, 7 * S))   # labios
    pygame.draw.line(cara, (150, 40, 40), C(26, 62.5), C(38, 62.5), S)
    cara = pygame.transform.rotozoom(cara, -52, 1)
    cx, cy = P(466, 116)
    lienzo.blit(cara, (cx - cara.get_width() // 2, cy - cara.get_height() // 2))
    # el pelo oscuro de él con la corona de hiedra (encima de la frente de ella)
    poli(PELO_EL, (34, 24, 18))
    for _ in range(110):                                    # rizos
        x, y = al_azar_en(PELO_EL, rnd)
        circulo(x, y, rnd.uniform(1.8, 3.6), rnd.choice(((62, 46, 34), (20, 14, 10))), 0.9)
    for _ in range(22):                                     # hojas de hiedra
        x, y = al_azar_en(PELO_EL, rnd)
        c = rnd.choice(((40, 130, 70), (75, 165, 85), (30, 100, 55)))
        a = rnd.uniform(0, 6.28)
        r = rnd.uniform(4, 6.5)
        for k in range(3):                                  # hoja de tres lóbulos
            circulo(x + math.cos(a + k * 2.09) * r * 0.5, y + math.sin(a + k * 2.09) * r * 0.5, r * 0.55, c)
        circulo(x, y, r * 0.45, c)
        linea((x, y), (x + math.cos(a) * r * 0.8, y + math.sin(a) * r * 0.8), tono(c, 0.7), 0.6)
    # florecitas azules a la izquierda de la cara de ella
    for x, y in ((388, 104), (398, 116), (386, 126), (402, 132), (392, 140), (410, 100)):
        flor(x, y, rnd.uniform(3.5, 4.8), rnd.choice(((55, 70, 200), (90, 110, 220))), (240, 240, 250))
    # la mano de él sobre la cara de ella (dedos hacia arriba) y la otra bajo su mentón
    for base, ang, n, largo in (((510, 172), -2.1, 4, 28), ((474, 146), 3.08, 4, 62)):
        bx, by = base
        for k in range(n):
            a = ang + (k - (n - 1) / 2) * 0.04                # dedos casi paralelos
            off = (k - (n - 1) / 2) * 4.2
            sx, sy = bx - math.sin(ang) * off, by + math.cos(ang) * off
            ex_, ey = sx + math.cos(a) * largo * (0.85 + 0.15 * (k in (1, 2))), sy + math.sin(a) * largo * (0.85 + 0.15 * (k in (1, 2)))
            linea((sx, sy), (ex_, ey), CONTORNO_PIEL, 6)
            linea((sx, sy), (ex_, ey), PIEL, 4.4)
        elipse(bx, by, 9, 7, PIEL)

    # 9. la firma
    try:
        fuente = pygame.font.SysFont("georgia,serif", 12 * S, bold=True)
        for n, palabra in enumerate(("GVSTAV", "KLIMT")):
            s = fuente.render(palabra, True, (215, 120, 40))
            lienzo.blit(s, P(722, 700 + 14 * n))
    except Exception:
        pass
    return lienzo


# ---------------------------------------------------------------------------
# Las escenas: los puntos toman sus colores del cuadro dibujado
# ---------------------------------------------------------------------------
class Escena:
    def __init__(self, pintura, titulo, recorte, foco, ancho_max):
        self.titulo = titulo
        rx, ry, rw, rh = recorte
        cx, arriba, abajo = CAJA
        escala = min(ancho_max / rw, (abajo - arriba) / rh)
        self.w, self.h = int(rw * escala), int(rh * escala)
        self.x0 = int(cx - self.w / 2)
        self.y0 = int(arriba + (abajo - arriba - self.h) / 2)
        R = RESOLUCION
        recorte_sup = pintura.subsurface(pygame.Rect(rx * R, ry * R, rw * R, rh * R))
        self.img = pygame.transform.smoothscale(recorte_sup, (self.w, self.h))
        self.foco = (self.x0 + (foco[0] - rx) * escala, self.y0 + (foco[1] - ry) * escala)
        self.puntos = []      # (x, y, color) para las partículas
        self.fondo = None     # imagen con los puntos fijos

    def color(self, x, y):
        return tuple(self.img.get_at((int(x), int(y)))[:3])

    def contraste(self, x, y):
        """Cuánto cambia el color alrededor: los bordes y detalles reciben más puntos."""
        x, y = int(x), int(y)
        c = luminancia(self.img.get_at((x, y)))
        dx = luminancia(self.img.get_at((min(self.w - 1, x + 3), y)))
        dy = luminancia(self.img.get_at((x, min(self.h - 1, y + 3))))
        return min(1.0, (abs(c - dx) + abs(c - dy)) / 50)

    def muestrear(self, n):
        """Elige n puntos del cuadro, con más densidad donde hay detalle."""
        pts = []
        while len(pts) < n:
            x, y = random.uniform(0, self.w - 1), random.uniform(0, self.h - 1)
            if random.random() > 0.35 + 0.65 * self.contraste(x, y):
                continue
            pts.append((self.x0 + x, self.y0 + y, self.color(x, y)))
        return pts

    def hornear_fondo(self, n):
        """Puntos fijos: rellenan el cuadro como un puntillismo dorado."""
        sup = pygame.Surface((self.w + 24, self.h + 24), pygame.SRCALPHA)
        sombra = self.img.copy()                    # el cuadro tenue por debajo: deja leer los rostros
        sombra.fill((SOMBRA,) * 3, special_flags=pygame.BLEND_MULT)
        sup.blit(sombra, (12, 12))
        for _ in range(n):
            x, y = random.uniform(0, self.w - 1), random.uniform(0, self.h - 1)
            c = variar(self.color(x, y), 5)
            sup.fill((*map(int, c), 255), (int(x) + 12, int(y) + 12, 2, 2))
        # marco de puntos dorados alrededor del cuadro
        for borde in (6, 10):
            ancho, alto = self.w + 2 * borde, self.h + 2 * borde
            per = 2 * (ancho + alto)
            for k in range(int(per / 2.3)):
                s = k * 2.3
                if s < ancho:
                    x, y = s, 0
                elif s < ancho + alto:
                    x, y = ancho, s - ancho
                elif s < 2 * ancho + alto:
                    x, y = 2 * ancho + alto - s, alto
                else:
                    x, y = 0, per - s
                c = variar(ORO if borde == 6 else (150, 105, 35), 18)
                sup.fill((*map(int, c), 255), (int(x) + 12 - borde, int(y) + 12 - borde, 2, 2))
        self.fondo = sup


def ajustar(pts, n):
    """Lleva cualquier lista de puntos a exactamente n."""
    if len(pts) >= n:
        return random.sample(pts, n)
    return [random.choice(pts) for _ in range(n)]


# ---------------------------------------------------------------------------
# Sistema de partículas: primero un corazón, luego el cuadro que nace desde el beso
# ---------------------------------------------------------------------------
class Particulas:
    RESORTE = 0.024
    AMORTIGUACION = 0.86
    T_CORAZON = 1.4      # segundos que el corazón late antes de abrirse
    T_DESPLIEGUE = 3.2   # segundos que tarda el cuadro en desplegarse desde el beso

    def __init__(self, n):
        self.n = n
        self.x = [random.uniform(0, ANCHO) for _ in range(n)]
        self.y = [random.uniform(0, ALTO) for _ in range(n)]
        self.vx = [0.0] * n
        self.vy = [0.0] * n
        self.col = [list(variar(ORO, 40)) for _ in range(n)]
        self.tx, self.ty = self.x[:], self.y[:]
        self.tcol = [tuple(c) for c in self.col]
        self.brilla = [random.random() < BRILLO for _ in range(n)]
        self.fase = [random.uniform(0, 2 * math.pi) for _ in range(n)]
        self.edad = 0.0

    def nueva_forma(self, escena, explosion=True):
        n = self.n
        fx, fy = escena.foco
        pts = ajustar(escena.puntos, n)
        # los puntos más cercanos al beso se liberan primero: el cuadro "florece" desde ahí
        lejos = max(math.hypot(x - fx, y - fy) for x, y, _ in pts) or 1
        pts.sort(key=lambda p: math.hypot(p[0] - fx, p[1] - fy))
        self.destino = pts
        self.retraso = [self.T_CORAZON + self.T_DESPLIEGUE * (math.hypot(x - fx, y - fy) / lejos) ** 0.8
                        + random.uniform(0, 0.25) for x, y, _ in pts]
        self.liberados = 0
        self.edad = 0.0
        # al comienzo todos forman un corazón sobre el beso
        r = 70
        ccx, ccy = fx, min(max(fy, escena.y0 + r + 10), escena.y0 + escena.h - r)
        self.cx_corazon, self.cy_corazon = ccx, ccy
        for i in range(n):
            hx, hy = punto_corazon()
            self.tx[i], self.ty[i] = ccx + hx * r, ccy + hy * r
            self.tcol[i] = variar(mezclar(ORO, (235, 95, 120), random.random() * 0.45), 20)
            if explosion:   # pequeño estallido radial antes de reagruparse
                dx, dy = self.x[i] - ANCHO / 2, self.y[i] - ALTO / 2
                d = math.hypot(dx, dy) or 1
                f = random.uniform(4, 11)
                self.vx[i] += dx / d * f + random.uniform(-3, 3)
                self.vy[i] += dy / d * f + random.uniform(-3, 3)
        self.base_corazon = [(self.tx[i] - ccx, self.ty[i] - ccy) for i in range(n)]

    def actualizar(self, t, dt=1 / 60):
        self.edad += dt
        edad = self.edad
        # el corazón late mientras espera
        if self.liberados < self.n:
            latido = 1 + 0.08 * max(0.0, math.sin(t * 7)) ** 4
            ccx, ccy = self.cx_corazon, self.cy_corazon
            for i in range(self.liberados, self.n):
                bx, by = self.base_corazon[i]
                self.tx[i], self.ty[i] = ccx + bx * latido, ccy + by * latido
        # se sueltan los puntos cuyo turno ya llegó
        while self.liberados < self.n and self.retraso[self.liberados] <= edad:
            i = self.liberados
            x, y, c = self.destino[i]
            self.tx[i], self.ty[i], self.tcol[i] = x, y, c
            self.liberados += 1

        k, amort = self.RESORTE, self.AMORTIGUACION
        x, y, vx, vy, tx, ty = self.x, self.y, self.vx, self.vy, self.tx, self.ty
        col, tcol = self.col, self.tcol
        for i in range(self.n):
            vx[i] = (vx[i] + (tx[i] - x[i]) * k) * amort
            vy[i] = (vy[i] + (ty[i] - y[i]) * k) * amort
            x[i] += vx[i]
            y[i] += vy[i]
            c, tc = col[i], tcol[i]
            c[0] += (tc[0] - c[0]) * 0.05
            c[1] += (tc[1] - c[1]) * 0.05
            c[2] += (tc[2] - c[2]) * 0.05

    def dibujar(self, sup, t):
        fill = sup.fill
        for i in range(self.n):
            c = self.col[i]
            x, y = int(self.x[i]), int(self.y[i])
            if self.brilla[i]:
                b = 0.5 + 0.5 * math.sin(t * 3 + self.fase[i])
                if b > 0.75:   # halo suave cuando la luz está en su punto más alto
                    fill(mezclar(FONDO, c, 0.45), (x - 2, y - 2, 5, 5))
                fill(aclarar(c, 0.5 * b), (x - 1, y - 1, 3, 3))
            else:
                fill(c, (x, y, 2, 2))


# ---------------------------------------------------------------------------
# Pan de oro que cae y destellos
# ---------------------------------------------------------------------------
class PanDeOro:
    def __init__(self, n=90):
        self.hojas = [self._nueva(random.uniform(0, ALTO)) for _ in range(n)]
        self.destellos = []   # [x, y, vida]

    @staticmethod
    def _nueva(y=None):
        return [random.uniform(0, ANCHO), -10 if y is None else y,
                random.uniform(10, 28),                 # velocidad de caída
                random.uniform(0, 6.28),                # fase del vaivén
                random.choice((2, 2, 3, 4)),            # tamaño
                variar(ORO, 30)]

    def dibujar(self, sup, t, dt, escena):
        fill = sup.fill
        for h in self.hojas:
            h[1] += h[2] * dt
            if h[1] > ALTO + 10:
                h[:] = self._nueva()
            x = h[0] + math.sin(t * 0.9 + h[3]) * 14
            giro = abs(math.sin(t * 2.2 + h[3]))         # la hojita gira y cambia de ancho
            ancho = max(1, int(h[4] * giro))
            luz = 0.25 + 0.75 * giro
            fill(tuple(int(v * luz) for v in h[5]), (int(x), int(h[1]), ancho, h[4]))
        # destellos sobre las partes doradas del cuadro
        if escena is not None and random.random() < 0.12:
            x, y, c = random.choice(escena.puntos)
            if es_dorado(c):
                self.destellos.append([x, y, 1.0])
        for d in self.destellos:
            d[2] -= dt * 1.6
        self.destellos = [d for d in self.destellos if d[2] > 0]
        for x, y, vida in self.destellos:   # estrellitas de luz
            b = math.sin(vida * math.pi)
            largo = 2 + 8 * b
            pygame.draw.line(sup, (255, 250, 225), (x - largo, y), (x + largo, y))
            pygame.draw.line(sup, (255, 250, 225), (x, y - largo), (x, y + largo))
            d = largo * 0.4
            pygame.draw.line(sup, (255, 220, 140), (x - d, y - d), (x + d, y + d))
            pygame.draw.line(sup, (255, 220, 140), (x - d, y + d), (x + d, y - d))


# ---------------------------------------------------------------------------
# Programa principal
# ---------------------------------------------------------------------------
async def main():
    # audio en calidad de CD, estéreo y con un búfer amplio: evita que suene saturado o con chasquidos
    pygame.mixer.pre_init(44100, -16, 2, 4096)
    pygame.init()
    pantalla = pygame.display.set_mode((ANCHO, ALTO))
    pygame.display.set_caption("El beso de puntos")
    try:                                    # ícono de la ventana: la orquídea
        pygame.display.set_icon(pygame.image.load("favicon.png"))
    except Exception:
        pass

    musica = False
    try:
        pygame.mixer.init()
        for archivo in CANCIONES:
            try:
                pygame.mixer.music.load(archivo)
            except Exception:
                continue                    # no está o no se puede leer: probar el siguiente
            pygame.mixer.music.set_volume(VOLUMEN)
            pygame.mixer.music.play(-1)     # -1 = se repite sin fin
            musica = True
            break
        if not musica:
            print("Sin música: no encontré", " ni ".join(CANCIONES))
    except Exception as error:              # sin audio: la animación sigue igual
        print("Sin música:", error)
    musica_sonando = musica
    reloj = pygame.time.Clock()

    fuente_titulo = pygame.font.SysFont("georgia,garamond,serif", 32, italic=True)
    fuente_sub = pygame.font.SysFont("georgia,garamond,serif", 20, italic=True)

    def mensaje(texto):
        pantalla.fill(FONDO)
        s = fuente_titulo.render(texto, True, (255, 225, 160))
        pantalla.blit(s, (ANCHO / 2 - s.get_width() / 2, ALTO / 2 - 20))
        pygame.display.flip()

    mensaje("Dorando el lienzo...")
    await asyncio.sleep(0)      # deja que el navegador muestre el mensaje

    pintura = pintar_el_beso()
    escenas = []
    for titulo, recorte, foco, ancho_max in ESCENAS:
        e = Escena(pintura, titulo, recorte, foco, ancho_max)
        e.puntos = e.muestrear(N_PUNTOS)
        await asyncio.sleep(0)
        e.hornear_fondo(N_FONDO)
        await asyncio.sleep(0)
        escenas.append(e)

    velo = pygame.Surface((ANCHO, ALTO))   # deja estelas suaves
    velo.fill(FONDO)
    velo.set_alpha(60)

    estrellas = [(random.uniform(0, ANCHO), random.uniform(0, ALTO), random.uniform(0, 6.28))
                 for _ in range(120)]

    particulas = Particulas(N_PUNTOS)
    oro = PanDeOro()
    indice = 0
    particulas.nueva_forma(escenas[indice], explosion=False)
    t, t_escena = 0.0, 0.0
    pantalla.fill(FONDO)

    def cambiar(paso):
        nonlocal indice, t_escena
        indice = (indice + paso) % len(escenas)
        particulas.nueva_forma(escenas[indice])
        t_escena = 0.0

    while True:
        dt = min(reloj.tick(FPS) / 1000, 0.05)
        t += dt
        t_escena += dt

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                pygame.quit()
                sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_SPACE, pygame.K_RIGHT):
                    cambiar(1)
                elif ev.key == pygame.K_LEFT:
                    cambiar(-1)
                elif ev.key == pygame.K_m and musica:
                    if musica_sonando:
                        pygame.mixer.music.pause()
                    else:
                        pygame.mixer.music.unpause()
                    musica_sonando = not musica_sonando
                elif ev.key == pygame.K_s:
                    pygame.image.save(pantalla, "beso.png")
            if ev.type == pygame.MOUSEBUTTONDOWN:   # en el celular: tocar = siguiente escena
                cambiar(1)

        if t_escena > SEGUNDOS_POR_ESCENA:
            cambiar(1)

        escena = escenas[indice]
        pantalla.blit(velo, (0, 0))

        for ex, ey, fase in estrellas:
            b = 0.5 + 0.5 * math.sin(t * 1.5 + fase)
            v = int(50 + 110 * b)
            pantalla.fill((v, int(v * 0.82), int(v * 0.5)), (int(ex), int(ey), 1, 1))

        # cuando el cuadro ya se desplegó, aparecen los puntos fijos que lo rellenan
        fin_despliegue = Particulas.T_CORAZON + Particulas.T_DESPLIEGUE
        relleno = (t_escena - fin_despliegue + 0.6) / 2.2
        if relleno > 0:
            escena.fondo.set_alpha(int(255 * min(1.0, relleno)))
            pantalla.blit(escena.fondo, (escena.x0 - 12, escena.y0 - 12))

        particulas.actualizar(t, dt)
        particulas.dibujar(pantalla, t)
        oro.dibujar(pantalla, t, dt, escena if relleno > 0.3 else None)

        # primero aparece el mensaje y, debajo, "Te amo, yo solo te amo"
        alfa = int(255 * min(1.0, max(0.0, (t - 1.5) / 2.0)))
        for n, texto in enumerate(MENSAJE):
            s = fuente_sub.render(texto, True, (235, 200, 140))
            s.set_alpha(alfa)
            pantalla.blit(s, (ANCHO / 2 - s.get_width() / 2, 18 + 26 * n))
        alfa2 = int(255 * min(1.0, max(0.0, (t - 3.5) / 2.0)))
        y_ded = 26 + 26 * len(MENSAJE)
        for n, texto in enumerate(DEDICATORIA):
            s = fuente_titulo.render(texto, True, (255, 225, 160))
            s.set_alpha(alfa2)
            pantalla.blit(s, (ANCHO / 2 - s.get_width() / 2, y_ded + 40 * n))

        pygame.display.flip()
        await asyncio.sleep(0)  # necesario para que el navegador pueda dibujar cada cuadro


if __name__ == "__main__":
    asyncio.run(main())
