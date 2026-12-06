"""Temáticas de temporada de Azmuth: normal, Año Nuevo, San Valentín, Primavera, Día del Niño,
Día de las Madres, Día del Padre, Verano, Regreso a clases, Fiestas Patrias, Halloween, Día de
Muertos y Navidad (casi todos los meses tienen su celebración).

La temática cambia los colores y animaciones de la ventana (azmuth.html), el saludo al
iniciar, un sonido corto de bienvenida y un toque ligero en las respuestas de la IA.

Por defecto es "auto": se pone sola según la fecha. También se puede elegir a mano
(por voz, chat o el botón 🎨) y la elección se guarda en la tabla `ajustes`.
"""
import datetime
import io
import math
import random
import struct
import wave

TEMAS = {
    "normal": {"es": "normal", "en": "normal"},
    "halloween": {"es": "Halloween", "en": "Halloween"},
    "muertos": {"es": "Día de Muertos", "en": "Day of the Dead"},
    "navidad": {"es": "Navidad", "en": "Christmas"},
    "sanvalentin": {"es": "San Valentín", "en": "Valentine's Day"},
    "anionuevo": {"es": "Año Nuevo", "en": "New Year"},
    "primavera": {"es": "Primavera", "en": "Spring"},
    "ninos": {"es": "Día del Niño", "en": "Children's Day"},
    "madres": {"es": "Día de las Madres", "en": "Mother's Day"},
    "padre": {"es": "Día del Padre", "en": "Father's Day"},
    "verano": {"es": "Vacaciones de verano", "en": "Summer break"},
    "regreso": {"es": "Regreso a clases", "en": "Back to school"},
    "patrias": {"es": "Fiestas Patrias", "en": "Mexican Independence"},
}

# (mes, día) de inicio y fin de cada temporada; gana la primera que coincida.
# Navidad cruza el año nuevo, con el Año Nuevo (31 de dic. al 2 de ene.) en medio.
# El Día del Padre cambia cada año (tercer domingo de junio): ver _es_dia_del_padre().
_TEMPORADAS = (
    ("anionuevo", (12, 31), (12, 31)),
    ("anionuevo", (1, 1), (1, 2)),
    ("halloween", (10, 1), (10, 31)),
    ("muertos", (11, 1), (11, 3)),
    ("navidad", (12, 1), (12, 31)),
    ("navidad", (1, 1), (1, 6)),
    ("sanvalentin", (2, 1), (2, 14)),
    ("primavera", (3, 20), (3, 31)),
    ("ninos", (4, 24), (4, 30)),
    ("madres", (5, 1), (5, 10)),
    ("verano", (7, 1), (7, 31)),
    ("regreso", (8, 15), (8, 31)),
    ("patrias", (9, 1), (9, 16)),
)

_SALUDOS = {
    "normal": ("Sistema iniciado. A sus órdenes.", "System online. At your service."),
    "halloween": ("Sistema iniciado... justo a tiempo para la noche más tenebrosa. ¡Feliz Halloween, {trato}! A sus órdenes.",
                  "System online... just in time for the spookiest night. Happy Halloween, {trato}! At your service."),
    "muertos": ("Sistema iniciado. Las velas están encendidas y el cempasúchil marca el camino. "
                "¡Feliz Día de Muertos, {trato}! A sus órdenes.",
                "System online. The candles are lit and the marigolds light the way. "
                "Happy Day of the Dead, {trato}! At your service."),
    "navidad": ("Sistema iniciado. Huele a ponche y a luces nuevas. ¡Felices fiestas, {trato}! A sus órdenes.",
                "System online. Smells like hot punch and fresh lights. Happy holidays, {trato}! At your service."),
    "sanvalentin": ("Sistema iniciado con el corazón a mil. ¡Feliz Día del Amor y la Amistad, {trato}! A sus órdenes.",
                    "System online with a full heart. Happy Valentine's Day, {trato}! At your service."),
    "anionuevo": ("Sistema iniciado entre fuegos artificiales. ¡Feliz Año Nuevo, {trato}! Que este año venga con todo. A sus órdenes.",
                  "System online among the fireworks. Happy New Year, {trato}! Let's make this year count. At your service."),
    "primavera": ("Sistema iniciado. Ya florecieron las jacarandas y hay mariposas en el aire. ¡Feliz primavera, {trato}! A sus órdenes.",
                  "System online. The trees are blooming and there are butterflies in the air. Happy spring, {trato}! At your service."),
    "ninos": ("Sistema iniciado con globos y confeti. ¡Feliz Día del Niño, {trato}! Que nunca se le acabe lo curioso. A sus órdenes.",
              "System online with balloons and confetti. Happy Children's Day, {trato}! Stay curious. At your service."),
    "madres": ("Sistema iniciado entre flores. ¡Feliz Día de las Madres! No olvide felicitar a mamá, {trato}. A sus órdenes.",
               "System online among the flowers. Happy Mother's Day! Don't forget to call your mom, {trato}. At your service."),
    "padre": ("Sistema iniciado. ¡Feliz Día del Padre! Buen día para una carne asada, {trato}. A sus órdenes.",
              "System online. Happy Father's Day! A great day for a cookout, {trato}. At your service."),
    "verano": ("Sistema iniciado con sol, playa y vacaciones. ¡Feliz verano, {trato}! No olvide hidratarse. A sus órdenes.",
               "System online with sun, beach and vacation vibes. Happy summer, {trato}! Stay hydrated. At your service."),
    "regreso": ("Sistema iniciado. Cuadernos listos y lápiz con punta: ¡feliz regreso a clases, {trato}! A sus órdenes.",
                "System online. Notebooks ready and pencils sharpened: happy back to school, {trato}! At your service."),
    "patrias": ("Sistema iniciado con el corazón tricolor. ¡Viva México, {trato}! Felices fiestas patrias. A sus órdenes.",
                "System online with a tricolor heart. ¡Viva México, {trato}! Happy Independence Day. At your service."),
}

_TOQUES = {
    "halloween": "Halloween (calabazas, murciélagos, fantasmas) 🎃",
    "muertos": "Día de Muertos (cempasúchil, ofrendas, pan de muerto, calaveritas) 🌼",
    "navidad": "Navidad y fin de año (luces, ponche, posadas, regalos) 🎄",
    "sanvalentin": "San Valentín, Día del Amor y la Amistad (corazones, rosas, chocolates, cartas) 💘",
    "anionuevo": "Año Nuevo (fuegos artificiales, uvas, propósitos, cuenta regresiva) 🎆",
    "primavera": "Primavera (flores, jacarandas, mariposas, días soleados) 🌸",
    "ninos": "Día del Niño (globos, juegos, dulces, rehiletes) 🎈",
    "madres": "Día de las Madres, 10 de mayo (flores, cariño, serenata) 💐",
    "padre": "Día del Padre (carne asada, convivencia, agradecimiento) 👔",
    "verano": "vacaciones de verano (sol, playa, alberca, descanso) 🏖️",
    "regreso": "regreso a clases (cuadernos, útiles, horarios, ánimo para estudiar) 📚",
    "patrias": "Fiestas Patrias de México (verde, blanco y rojo, el Grito, pozole, ¡viva México!) 🇲🇽",
}

_preferencia = None  # "auto" o el nombre de una temática; None = aún no se lee de la BD


def _hoy() -> datetime.date:
    return datetime.date.today()


def tercer_domingo_de_junio(anio: int) -> datetime.date:
    primero = datetime.date(anio, 6, 1)
    return primero + datetime.timedelta(days=(6 - primero.weekday()) % 7 + 14)


def _es_dia_del_padre(fecha: datetime.date) -> bool:
    """Los 3 días antes del tercer domingo de junio y el domingo mismo."""
    return 0 <= (tercer_domingo_de_junio(fecha.year) - fecha).days <= 3


def por_fecha(fecha: datetime.date = None) -> str:
    """Temática que toca en esa fecha (la de hoy si no se indica)."""
    fecha = fecha or _hoy()
    dia = (fecha.month, fecha.day)
    for nombre, inicio, fin in _TEMPORADAS:
        if inicio <= dia <= fin:
            return nombre
    if _es_dia_del_padre(fecha):
        return "padre"
    return "normal"


def preferencia() -> str:
    """Lo que eligió el usuario: "auto" o el nombre de una temática."""
    global _preferencia
    if _preferencia is None:
        try:
            import chats
            valor = chats.obtener_ajuste("tematica", "auto")
        except Exception:
            valor = "auto"
        _preferencia = valor if valor == "auto" or valor in TEMAS else "auto"
    return _preferencia


def obtener() -> str:
    """Temática que se ve ahora mismo."""
    pref = preferencia()
    return por_fecha() if pref == "auto" else pref


def cambiar(nombre: str, guardar: bool = True) -> str:
    """Elige una temática ("auto" = según la fecha). Regresa la que queda activa."""
    global _preferencia
    nombre = (nombre or "").lower().strip()
    if nombre != "auto" and nombre not in TEMAS:
        return obtener()
    _preferencia = nombre
    if guardar:
        try:
            import chats
            chats.guardar_ajuste("tematica", nombre)
        except Exception:
            pass
    return obtener()


def nombre_visible(tema: str = None) -> str:
    import idioma
    return TEMAS[tema or obtener()][idioma.obtener()]


def saludo() -> str:
    import idioma
    es, en = _SALUDOS[obtener()]
    return idioma.bienvenida() + idioma.t(es, en).format(trato=idioma.trato())


def extra_prompt() -> str:
    """Toque de temporada para la IA (vacío en la temática normal)."""
    toque = _TOQUES.get(obtener())
    if not toque:
        return ""
    return (f"\n\nTEMPORADA: la temática activa es {toque}. Puedes darle de vez en cuando un toque ligero "
            "de esa temporada a tus respuestas (una referencia breve o un emoji), sin exagerar y sin "
            "cambiar ni inventar información.")


# ----------------------------------------------------------------------------
# Sonido de bienvenida: se sintetiza en memoria (sin archivos) y se toca con
# winsound, que viene con Python en Windows. En otros sistemas no suena.
# ----------------------------------------------------------------------------
_TASA = 22050


def _nota(muestras, inicio, dur, frec, vol=0.4, decaimiento=3.0, parciales=((1, 1.0),), vibrato=0.0, glide_a=None):
    i0 = int(inicio * _TASA)
    n = int(dur * _TASA)
    fase = 0.0
    for k in range(n):
        t = k / _TASA
        f = frec if glide_a is None else frec + (glide_a - frec) * (t / dur)
        if vibrato:
            f *= 1 + vibrato * math.sin(2 * math.pi * 5.5 * t)
        fase += 2 * math.pi * f / _TASA
        ataque = min(1.0, t / 0.01)
        env = ataque * math.exp(-decaimiento * t) * min(1.0, (dur - t) / 0.03)
        valor = sum(a * math.sin(fase * m) for m, a in parciales)
        if 0 <= i0 + k < len(muestras):
            muestras[i0 + k] += vol * env * valor


def _cascabeles(muestras, inicio, dur, vol=0.12):
    rnd = random.Random(7)
    i0 = int(inicio * _TASA)
    previo = 0.0
    for k in range(int(dur * _TASA)):
        t = k / _TASA
        ruido = rnd.uniform(-1, 1)
        agudo = ruido - previo  # filtro sencillo: deja pasar lo agudo (cascabel)
        previo = ruido
        if 0 <= i0 + k < len(muestras):
            muestras[i0 + k] += vol * agudo * math.exp(-14 * (t % 0.12))


# --- Voz sintetizada por formantes (risa de bruja y "¡jo, jo, jo!" de Santa) ---
# Fuente: pulso glotal de Rosenberg (como las cuerdas vocales) + ruido para la "j";
# filtro: resonadores en las frecuencias de cada vocal ("a", "i", "o").
_VOCAL_A_AGUDA = ((1000, 110, 1.0), (1650, 140, 0.7), (2900, 200, 0.35), (3700, 260, 0.2))
_VOCAL_I_AGUDA = ((420, 90, 1.0), (2600, 160, 0.8), (3300, 220, 0.4))
_VOCAL_O_GRAVE = ((480, 80, 1.0), (820, 90, 0.7), (2450, 160, 0.12), (3100, 200, 0.06))


def _resonador(x, frec, ancho):
    r = math.exp(-math.pi * ancho / _TASA)
    c, d, g = 2 * r * math.cos(2 * math.pi * frec / _TASA), -r * r, 1 - r
    y1 = y2 = 0.0
    salida = []
    for v in x:
        y = g * v + c * y1 + d * y2
        salida.append(y)
        y2, y1 = y1, y
    return salida


def _silaba(dur, f0_ini, f0_fin, vocal, rnd, aire=0.03, vibrato=0.0, ronco=0.0):
    """Una sílaba: aire al inicio (la "j") y luego la vocal, con el tono de f0_ini a f0_fin."""
    n = int(dur * _TASA)
    fuente, fase, previo = [], 0.0, 0.0
    for k in range(n):
        t = k / _TASA
        f0 = (f0_ini + (f0_fin - f0_ini) * t / dur) * (1 + vibrato * math.sin(2 * math.pi * 6.5 * t)
                                                         + 0.012 * rnd.uniform(-1, 1))
        fase = (fase + f0 / _TASA) % 1.0
        if fase < 0.6:
            flujo = 0.5 * (1 - math.cos(math.pi * fase / 0.6))
        elif fase < 0.75:
            flujo = math.cos(math.pi * (fase - 0.6) / 0.3)
        else:
            flujo = 0.0
        pulso = (flujo - previo) * _TASA / max(f0, 1) * 0.15
        previo = flujo
        ruido = rnd.uniform(-1, 1)
        fuente.append(ruido * 0.6 * t / aire if t < aire else pulso + ronco * ruido)
    voz = [0.0] * n
    for frec, ancho, ganancia in vocal:
        for i, v in enumerate(_resonador(fuente, frec, ancho)):
            voz[i] += ganancia * v
    return [v * min(1.0, k / _TASA / 0.012) * min(1.0, (dur - k / _TASA) / 0.04) for k, v in enumerate(voz)]


def _mezclar(muestras, inicio, sonido, vol):
    i0 = int(inicio * _TASA)
    pico = max((abs(v) for v in sonido), default=1.0) or 1.0
    for k, v in enumerate(sonido):
        if 0 <= i0 + k < len(muestras):
            muestras[i0 + k] += vol * v / pico


def _risa_de_bruja(muestras, inicio):
    """ "Jiiii... ja-ja-ja-ja-jaaa": chillona, rasposa y bajando de tono."""
    rnd = random.Random(3)
    _mezclar(muestras, inicio, _silaba(0.45, 520, 1150, _VOCAL_I_AGUDA, rnd, aire=0.05, vibrato=0.04, ronco=0.25), 0.6)
    t = inicio + 0.5
    for i in range(13):
        f = 980 - i * 32 + rnd.uniform(-25, 25)
        ultima = i == 12
        _mezclar(muestras, t, _silaba(0.42 if ultima else 0.095, f * 1.05, f * (0.7 if ultima else 0.92), _VOCAL_A_AGUDA, rnd,
                                      aire=0.028, vibrato=0.06 if ultima else 0.03, ronco=0.3), 0.8 - i * 0.025)
        t += 0.125


def _jo_jo_jo(muestras, inicio):
    """ "¡Jo, jo, jo!" grave y alegre, cada "jo" un poco más bajo."""
    rnd = random.Random(5)
    for t, dur, f_ini, f_fin in ((0.0, 0.42, 128, 104), (0.55, 0.42, 124, 100), (1.1, 0.75, 120, 88)):
        _mezclar(muestras, inicio + t, _silaba(dur, f_ini, f_fin, _VOCAL_O_GRAVE, rnd, aire=0.09, vibrato=0.02, ronco=0.02), 0.85)


def _ruido(muestras, inicio, dur, vol=0.3, decaimiento=12.0, semilla=1, agudo=False):
    """Ráfaga de ruido (estallido de cohete, oleaje, aplauso)."""
    rnd = random.Random(semilla)
    i0, previo = int(inicio * _TASA), 0.0
    for k in range(int(dur * _TASA)):
        t = k / _TASA
        r = rnd.uniform(-1, 1)
        valor = (r - previo) if agudo else (r + previo) / 2
        previo = r
        if 0 <= i0 + k < len(muestras):
            muestras[i0 + k] += vol * valor * math.exp(-decaimiento * t) * min(1.0, t / 0.004)


_METAL = ((1, 1.0), (2, 0.6), (3, 0.45), (4, 0.25), (5, 0.12))       # trompeta / metales
_CAJITA = ((1, 1.0), (3.0, 0.22), (5.4, 0.08))                         # cajita de música
_XILOFONO = ((1, 1.0), (3.9, 0.3), (9.2, 0.08))
_STEEL = ((1, 1.0), (2.0, 0.5), (3.01, 0.25), (4.2, 0.1))              # tambor metálico caribeño
_CAMPANA = ((1, 1.0), (2.76, 0.4), (5.4, 0.2))


def _son_anionuevo(m: list):
    for i in range(3):                                   # 3... 2... 1...
        _nota(m, i * 0.45, 0.18, 880, vol=0.25, decaimiento=10)
    _nota(m, 1.35, 0.35, 1760, vol=0.3, decaimiento=6)
    for i, t in enumerate((1.5, 1.75, 2.0, 2.3, 2.55)):  # cohetes: silbido y estallido
        _nota(m, t - 0.3, 0.3, 600 + i * 90, vol=0.05, decaimiento=1, glide_a=1900 + i * 120)
        _ruido(m, t, 0.7, vol=0.45, decaimiento=7, semilla=i + 1)
        _ruido(m, t + 0.05, 0.6, vol=0.12, decaimiento=5, semilla=i + 9, agudo=True)
    for f in (523.25, 659.25, 783.99, 1046.5):
        _nota(m, 1.5, 1.4, f, vol=0.12, decaimiento=2, parciales=_CAMPANA)


def _son_patrias(m: list):
    for i, (t, f, d) in enumerate(((0, 392.0, .18), (.2, 523.25, .18), (.4, 659.25, .18), (.6, 783.99, .5),
                                   (1.15, 659.25, .18), (1.35, 783.99, .9))):  # fanfarria
        _nota(m, t, d + 0.15, f, vol=0.3, decaimiento=2.5, parciales=_METAL, vibrato=0.006 if d > .4 else 0)
    for f in (261.63, 329.63, 392.0):
        _nota(m, 1.35, 1.0, f, vol=0.14, decaimiento=2, parciales=_METAL)
    _nota(m, 2.0, 1.4, 196.0, vol=0.35, decaimiento=1.6, parciales=((1, 1.0), (2.4, .5), (3.9, .3), (5.2, .2)))  # campana


def _son_madres(m: list):
    for i, f in enumerate((349.23, 440.0, 523.25, 698.46, 659.25, 523.25, 587.33, 698.46)):
        _nota(m, i * 0.2, 1.0, f, vol=0.24, decaimiento=3, parciales=_CAJITA)
    for f in (349.23, 440.0, 523.25):
        _nota(m, 1.65, 1.0, f, vol=0.13, decaimiento=2.5, parciales=_CAJITA)


def _son_ninos(m: list):
    for i, f in enumerate((523.25, 587.33, 659.25, 698.46, 783.99, 880.0, 987.77, 1046.5)):
        _nota(m, i * 0.1, 0.4, f, vol=0.28, decaimiento=8, parciales=_XILOFONO)
    _nota(m, 0.95, 0.45, 180, vol=0.3, decaimiento=4, glide_a=520, vibrato=0.05)    # "boing"
    for f in (523.25, 659.25, 783.99):
        _nota(m, 1.45, 0.7, f, vol=0.16, decaimiento=4, parciales=_XILOFONO)


def _son_primavera(m: list):
    for i, t in enumerate((0.0, 0.18, 0.55, 0.7, 1.2, 1.32, 1.44)):  # pajaritos
        base = 2600 + (i % 3) * 300
        _nota(m, t, 0.12, base, vol=0.13, decaimiento=8, glide_a=base * 1.35, vibrato=0.03)
    for i, f in enumerate((659.25, 783.99, 987.77, 1174.66)):
        _nota(m, 0.3 + i * 0.25, 1.0, f, vol=0.1, decaimiento=2.5, parciales=_CAMPANA)


def _son_padre(m: list):
    for t, acorde in ((0.0, (196.0, 246.94, 293.66)), (0.6, (220.0, 261.63, 329.63)), (1.2, (196.0, 246.94, 293.66, 392.0))):
        for f in acorde:
            _nota(m, t, 0.9 if t < 1 else 1.2, f, vol=0.15, decaimiento=2.2, parciales=_METAL)


def _son_verano(m: list):
    _ruido(m, 0.0, 2.6, vol=0.1, decaimiento=0.8, semilla=4)      # olas
    ritmo = ((0.2, 587.33), (0.4, 659.25), (0.6, 783.99), (0.9, 659.25), (1.1, 783.99), (1.3, 880.0), (1.6, 783.99))
    for t, f in ritmo:
        _nota(m, t, 0.5, f, vol=0.24, decaimiento=5, parciales=_STEEL)


def _son_regreso(m: list):
    for k in range(16):                                    # timbre de la escuela
        _nota(m, k * 0.07, 0.09, 1318.5, vol=0.22, decaimiento=20, parciales=_CAMPANA)
    for i, f in enumerate((523.25, 659.25, 783.99, 1046.5)):
        _nota(m, 1.3 + i * 0.12, 0.6, f, vol=0.18, decaimiento=5, parciales=_XILOFONO)


_SONIDOS_NUEVOS = {"anionuevo": _son_anionuevo, "patrias": _son_patrias, "madres": _son_madres, "ninos": _son_ninos,
                   "primavera": _son_primavera, "padre": _son_padre, "verano": _son_verano, "regreso": _son_regreso}


def _sintetizar_nuevas(tema: str, m: list):
    """Sonido de las temáticas nuevas: cada una en su propia función (antes era un
    solo if/elif con complejidad ciclomática 27, rango D, que rompía el gate de radon)."""
    sonido = _SONIDOS_NUEVOS.get(tema)
    if sonido:
        sonido(m)

_DURACIONES = {"halloween": 3.0, "muertos": 1.9, "navidad": 3.8, "sanvalentin": 2.9, "anionuevo": 3.2, "patrias": 3.4,
               "madres": 2.8, "ninos": 2.3, "primavera": 2.2, "padre": 2.5, "verano": 2.6, "regreso": 2.0}


def _sintetizar(tema: str) -> bytes:
    dur = _DURACIONES.get(tema)
    if not dur:
        return b""
    m = [0.0] * int(dur * _TASA)
    if tema == "halloween":
        organo = ((1, 1.0), (2, 0.5), (3, 0.3), (4, 0.15))
        for f in (73.42, 87.31, 110.0):  # acorde de órgano grave y bajito, de fondo
            _nota(m, 0.0, 3.0, f, vol=0.05, decaimiento=0.5, parciales=organo)
        _risa_de_bruja(m, 0.05)
    elif tema == "muertos":
        marimba = ((1, 1.0), (4, 0.25), (10, 0.05))
        for i, f in enumerate((523.25, 659.25, 783.99, 1046.5, 783.99, 1046.5, 1318.5)):
            _nota(m, i * 0.14, 0.6, f, vol=0.32, decaimiento=7, parciales=marimba)
        for f in (523.25, 659.25, 783.99):
            _nota(m, 1.0, 0.9, f, vol=0.2, decaimiento=4, parciales=marimba)
    elif tema == "sanvalentin":
        for latido in (0.0, 0.75):  # dos latidos de corazón: "pum-pum"
            _nota(m, latido, 0.25, 58, vol=0.55, decaimiento=18, parciales=((1, 1.0), (2, 0.35)))
            _nota(m, latido + 0.19, 0.25, 52, vol=0.42, decaimiento=20, parciales=((1, 1.0), (2, 0.3)))
        cajita = ((1, 1.0), (3.0, 0.22), (5.4, 0.08))  # cajita de música
        for i, f in enumerate((523.25, 659.25, 783.99, 987.77, 1046.5, 1318.5)):
            _nota(m, 1.35 + i * 0.13, 1.1, f, vol=0.24, decaimiento=3.2, parciales=cajita)
        for f in (523.25, 659.25, 783.99, 987.77):
            _nota(m, 2.15, 0.75, f, vol=0.12, decaimiento=3.5, parciales=cajita)
    elif tema == "navidad":
        _jo_jo_jo(m, 0.0)
        campana = ((1, 1.0), (2.76, 0.4), (5.4, 0.2))
        ritmo = ((0, .22), (.25, .22), (.5, .45), (1.0, .22), (1.25, .22), (1.5, .6))
        for inicio, d in ritmo:  # luego "jingle bells, jingle bells" con cascabeles
            _nota(m, 2.0 + inicio * 0.8, d + 0.3, 659.25, vol=0.22, decaimiento=5, parciales=campana)
        _cascabeles(m, 1.9, dur - 1.9, vol=0.08)
    else:
        _sintetizar_nuevas(tema, m)
    pico = max(abs(x) for x in m) or 1.0
    salida = io.BytesIO()
    with wave.open(salida, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(_TASA)
        w.writeframes(b"".join(struct.pack("<h", int(32767 * 0.8 * x / pico)) for x in m))
    return salida.getvalue()


def _reproducir(datos: bytes):
    import winsound
    winsound.PlaySound(datos, winsound.SND_MEMORY)


def archivo_propio(tema: str):
    """Si el usuario puso su propio sonido en datos/sonidos/<tema>.wav, se usa ese."""
    import os
    import rutas
    ruta = os.path.join(rutas.CARPETA_DATOS, "sonidos", f"{tema}.wav")
    return ruta if os.path.isfile(ruta) else None


def reproducir_sonido(tema: str = None) -> bool:
    """Toca el sonido de la temática (espera a que termine). False si no hay o no se pudo."""
    tema = tema or obtener()
    try:
        propio = archivo_propio(tema)
        datos = open(propio, "rb").read() if propio else _sintetizar(tema)
        if not datos:
            return False
        _reproducir(datos)
        return True
    except Exception:
        return False
