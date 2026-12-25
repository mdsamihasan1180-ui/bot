"""Tools 31-40: unit converters. Each factor is the size in the base unit."""
from .common import Result, ToolError, fmt, num

LENGTH = {"mm": .001, "cm": .01, "m": 1, "km": 1000, "inch": .0254, "ft": .3048, "yd": .9144, "mile": 1609.344}
WEIGHT = {"mg": 1e-6, "g": .001, "kg": 1, "tonne": 1000, "oz": .028349523125, "lb": .45359237,
          "tola": .0116638038, "maund": 37.3242}
AREA = {"cm²": 1e-4, "m²": 1, "km²": 1e6, "ft²": .09290304, "acre": 4046.8564224, "hectare": 1e4,
        "shotok": 40.468564224, "katha": 66.89018880}
VOLUME = {"ml": .001, "L": 1, "m³": 1000, "tsp(US)": .00492892159375, "tbsp(US)": .01478676478125,
          "cup(US)": .2365882365, "gal(US)": 3.785411784, "gal(UK)": 4.54609}
SPEED = {"m/s": 1, "km/h": 1 / 3.6, "mph": .44704, "knot": 1852 / 3600, "ft/s": .3048}
TIME = {"ms": .001, "sec": 1, "min": 60, "hour": 3600, "day": 86400, "week": 604800,
        "month(avg)": 2629746, "year(avg)": 31556952}
DATA = {"bit": .125, "B": 1, "KB": 1e3, "MB": 1e6, "GB": 1e9, "TB": 1e12,
        "KiB": 1024, "MiB": 1024 ** 2, "GiB": 1024 ** 3, "TiB": 1024 ** 4}
PRESSURE = {"Pa": 1, "kPa": 1000, "bar": 1e5, "atm": 101325, "psi": 6894.757293168,
            "mmHg": 133.322387415}
ENERGY = {"J": 1, "kJ": 1000, "cal": 4.184, "kcal": 4184, "Wh": 3600, "kWh": 3.6e6, "BTU": 1055.05585262}
TEMP = ["°C", "°F", "K"]


def _convert(v, table):
    x = num(v["value"])
    a, b = v["from"], v["to"]
    if a not in table or b not in table:
        raise ToolError("অজানা একক।", "Unknown unit.")
    return Result(f"{fmt(x)} {a} = <b>{fmt(x * table[a] / table[b], 8)}</b> {b}")


def length(v):
    return _convert(v, LENGTH)


def weight(v):
    return _convert(v, WEIGHT)


def temperature(v):
    x, a, b = num(v["value"]), v["from"], v["to"]
    k = {"°C": x + 273.15, "°F": (x - 32) * 5 / 9 + 273.15, "K": x}[a]
    if k < -1e-9:
        raise ToolError("পরম শূন্যের নিচে তাপমাত্রা হয় না।", "Below absolute zero.")
    r = {"°C": k - 273.15, "°F": (k - 273.15) * 9 / 5 + 32, "K": k}[b]
    return Result(f"{fmt(x)} {a} = <b>{fmt(r, 4)}</b> {b}")


def area(v):
    return _convert(v, AREA)


def volume(v):
    return _convert(v, VOLUME)


def speed(v):
    return _convert(v, SPEED)


def time_unit(v):
    return _convert(v, TIME)


def data_storage(v):
    return _convert(v, DATA)


def pressure(v):
    return _convert(v, PRESSURE)


def energy(v):
    return _convert(v, ENERGY)
