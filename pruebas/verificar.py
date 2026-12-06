"""Verifica los modelos de popusintes-spice contra sus hojas de datos.

Corre circuitos de prueba con la libngspice que trae KiCad y compara cada
medicion con el valor tipico de la hoja de datos.

uso: python3 pruebas/verificar.py [ruta a libngspice]

Por defecto busca la libngspice de KiCad en macOS; en otro sistema hay que
pasarle la ruta (por ejemplo /usr/lib/x86_64-linux-gnu/libngspice.so.0).
"""
import ctypes as C
import math
import sys
from pathlib import Path

CARPETA = Path(__file__).resolve().parent.parent
NGSPICE = sys.argv[1] if len(sys.argv) > 1 else \
    "/Applications/KiCad/KiCad.app/Contents/PlugIns/sim/libngspice.0.dylib"

mensajes = []
_IMPRIMIR = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p)
_ESTADO = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p)
_SALIR = C.CFUNCTYPE(C.c_int, C.c_int, C.c_bool, C.c_bool, C.c_int, C.c_void_p)


@_IMPRIMIR
def _imprimir(texto, ident, usuario):
    mensajes.append(texto.decode(errors="replace"))
    return 0


@_ESTADO
def _estado(texto, ident, usuario):
    return 0


@_SALIR
def _salir(estado, inmediato, salir, ident, usuario):
    return 0


class _InfoVector(C.Structure):
    _fields_ = [("vname", C.c_char_p), ("vtype", C.c_int), ("vflags", C.c_short),
                ("vrealdata", C.POINTER(C.c_double)), ("vcompdata", C.c_void_p),
                ("vlength", C.c_int)]


ng = C.CDLL(NGSPICE)
ng.ngSpice_Init(_imprimir, _estado, _salir, None, None, None, None)
ng.ngGet_Vec_Info.restype = C.POINTER(_InfoVector)


def simular(circuito):
    """Carga y corre un circuito (texto), con los .include relativos a este repositorio."""
    lineas = ["prueba"] + [l.replace("{CARPETA}", str(CARPETA)) for l in circuito.strip().splitlines()] + [".end"]
    arreglo = (C.c_char_p * (len(lineas) + 1))(*[l.encode() for l in lineas], None)
    del mensajes[:]
    ng.ngSpice_Command(b"destroy all")
    ng.ngSpice_Circ(arreglo)
    ng.ngSpice_Command(b"run")
    errores = [m for m in mensajes if "rror" in m]
    if errores:
        raise RuntimeError("\n".join(errores))


def comando(texto):
    ng.ngSpice_Command(texto.encode())


def vector(nombre):
    p = ng.ngGet_Vec_Info(nombre.encode())
    if not p:
        raise KeyError(nombre)
    v = p.contents
    return [v.vrealdata[i] for i in range(v.vlength)]


resultados = []


def comparar(nombre, medido, esperado, tolerancia, unidad):
    """tolerancia relativa (0.05 = 5 %)."""
    ok = abs(medido - esperado) <= tolerancia * abs(esperado)
    resultados.append(ok)
    print(f"  {'ok ' if ok else 'MAL'} {nombre:42} {medido:12.4g} {unidad:6} (esperado: {esperado:g}, tolerancia {tolerancia:.0%})")


def probar_tl072():
    print("tl072.lib: TL072_UNO con +-15 V (TI SLOS080W, valores tipicos del TL07xC)")
    inc = '.include "{CARPETA}/tl072.lib"\nVP vp 0 15\nVN vn 0 -15\n'

    # lazo abierto: realimentacion en DC por un filtro muy lento, carga de 2k
    simular(inc + """
X1 0 inv vp vn sal TL072_UNO
RL sal 0 2k
RFB sal inv 1Meg
CFB inv 0 1
VAC ent 0 DC 0 AC 1
CIN ent inv 1
.ac dec 50 1 100Meg""")
    comando("let g = db(v(sal)/v(inv))")
    comando("let p = 180/pi*cph(v(sal)/v(inv))")
    g, p = vector("g"), vector("p")
    comparar("ganancia en lazo abierto, RL = 2k", 10 ** (g[0] / 20) / 1e3, 200, 0.05, "V/mV")
    k = next(i for i in range(len(g)) if g[i] < 0)
    comparar("margen de fase", p[k], 56, 0.05, "grados")

    # slew rate y excursion: seguidor con un escalon de -14 a 14 V, RL = 10k
    simular(inc + """
X1 ent sal vp vn sal TL072_UNO
RL sal 0 10k
VE ent 0 PULSE(-14 14 1u 1n 1n 5u 10u)
.tran 1n 8u""")
    t, v = vector("time"), vector("sal")
    i1 = next(i for i in range(len(t)) if v[i] > -8)
    i2 = next(i for i in range(len(t)) if v[i] > 8)
    comparar("slew rate", 16 / (t[i2] - t[i1]) / 1e6, 20, 0.05, "V/us")
    comparar("excursion maxima de salida, RL = 10k", max(v), 13.5, 0.03, "V")

    # consumo en reposo por amplificador (Fig. 5-49) y con +-1.5 V (calibrado con la
    # placa suma rev-a medida con los diodos al reves: no es un dato de la hoja)
    for vs, esperado, tol in [(15, 1.33, 0.03), (3.5, 1.29, 0.05), (1.5, 0.004, 0.25)]:
        simular(f"""
.include "{{CARPETA}}/tl072.lib"
VP vp 0 {vs}
VN vn 0 -{vs}
X1 0 sal vp vn sal TL072_UNO
.op""")
        comparar(f"consumo en reposo con +-{vs} V", -vector("vp#branch")[0] * 1e3, esperado, tol, "mA")


def probar_1n5817():
    print("1n5817.lib: 1N5817 (hoja de datos del 1N5817W de Shandong Jingdao, curvas tipicas a 25 C)")
    simular("""
.include "{CARPETA}/1n5817.lib"
V1 a 0 0
D1 a 0 1N5817
.dc V1 -20 0.8 0.001""")
    v, i = vector("v-sweep"), [-x for x in vector("v1#branch")]

    def tension_con(corriente):
        k = next(j for j in range(len(i)) if i[j] >= corriente)
        return v[k]

    # curva directa tipica (Fig. 3)
    for corriente, tension in [(0.2, 0.357), (1, 0.416), (3, 0.497)]:
        comparar(f"tension directa con {corriente} A", tension_con(corriente), tension, 0.03, "V")
    # fuga en inverso con 10 V (Fig. 2, 50 % de 20 V)
    k = min(range(len(v)), key=lambda j: abs(v[j] + 10))
    comparar("fuga en inverso con 10 V", -i[k] * 1e6, 8, 0.1, "uA")

    # capacidad de juntura (Fig. 4): C = CJO / (1 + V/VJ)^M con los parametros del modelo
    texto = (CARPETA / "1n5817.lib").read_text()
    modelo = texto[texto.index(".MODEL"):]
    par = {k.upper(): v for k, v in (x.split("=") for x in modelo[modelo.index("(") + 1:modelo.index(")")].split())}
    cjo, vj, m = float(par["CJO"].rstrip("p")) * 1e-12, float(par["VJ"]), float(par["M"])
    for tension, capacidad in [(1, 155), (10, 85), (20, 68)]:
        comparar(f"capacidad de juntura con {tension} V en inverso", cjo / (1 + tension / vj) ** m * 1e12, capacidad, 0.05, "pF")


def probar_eurorack():
    print("eurorack.lib: conectores")
    simular("""
.include "{CARPETA}/eurorack.lib"
X1 n12 n12 g g g g g g p12 p12 FUENTE_EURORACK
R0 g 0 1
RP p12 g 10k
RN n12 g 10k
X2 g g ent JACK_ENTRADA amplitud=2.5 frecuencia=220
X3 g g ent JACK_SALIDA
.tran 10u 10m""")
    comparar("+12 V", vector("p12")[-1] - vector("g")[-1], 12, 0.001, "V")
    comparar("-12 V", vector("n12")[-1] - vector("g")[-1], -12, 0.001, "V")
    e = vector("ent")
    comparar("JACK_ENTRADA con amplitud=2.5, pico a pico", max(e) - min(e), 5, 0.01, "Vpp")


probar_tl072()
probar_1n5817()
probar_eurorack()
print(f"\n{sum(resultados)} de {len(resultados)} pruebas bien")
sys.exit(0 if all(resultados) else 1)
