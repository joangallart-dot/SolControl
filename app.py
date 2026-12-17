import os
import json
import time
import sqlite3
import calendar
import threading
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from flask import Flask, render_template, jsonify, request
import tinytuya

try:
    from config_dispositivos import DISPOSITIVOS_SOLCONTROL as _CFG_LIST
except ImportError:
    _CFG_LIST = None

try:
    from config_dispositivos import DISPOSITIVOS as _CFG_DICT
except ImportError:
    _CFG_DICT = None

try:
    from config_dispositivos import CREDENCIALES_SMARTLIFE as _CRED_SMARTLIFE
except ImportError:
    _CRED_SMARTLIFE = {}

try:
    # Alternativa opcional: definicion completa de dispositivos SmartLife
    # en config_dispositivos.py (metadatos + credenciales).
    from config_dispositivos import DISPOSITIVOS_SMARTLIFE as _CFG_SMARTLIFE
except ImportError:
    _CFG_SMARTLIFE = {}

try:
    # Opcional: ubicacion para el tiempo actual. Si no esta en
    # config_dispositivos.py se usa Aldover por defecto.
    from config_dispositivos import UBICACION_TIEMPO as _UBICACION_TIEMPO
except ImportError:
    _UBICACION_TIEMPO = {}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "solcontrol_history.db")
REF_DPS_PATH = os.path.join(BASE_DIR, "referencia_dps.json")

TEMP_MIN = -20.0
TEMP_MAX = 75.0
MAX_DELTA_TEMP = 2.0
MAX_RECHAZOS_SEGUIDOS = 4

# Tiempo actual (Open-Meteo, gratuito y sin clave API). Por defecto
# Aldover; se puede cambiar en config_dispositivos.py con:
# UBICACION_TIEMPO = {"nombre": "Aldover", "latitud": 40.88,
#                     "longitud": 0.50}
_ubic_tiempo = _UBICACION_TIEMPO if isinstance(_UBICACION_TIEMPO, dict) else {}
TIEMPO_NOMBRE = str(_ubic_tiempo.get("nombre") or "Aldover")
try:
    TIEMPO_LATITUD = float(_ubic_tiempo.get("latitud", 40.88))
    TIEMPO_LONGITUD = float(_ubic_tiempo.get("longitud", 0.50))
except (TypeError, ValueError):
    TIEMPO_LATITUD, TIEMPO_LONGITUD = 40.88, 0.50
TIEMPO_CACHE_SEGUNDOS = 15 * 60
_cache_tiempo = {"ts": 0.0, "data": None}
_lock_tiempo = threading.Lock()

DISPOSITIVOS_SMARTLIFE_META = {
    "luz_sofa": {
        "nombre": "Luz sofa",
        "icono": "🛋️",
        "tipo": "interruptor",
        "dps_interruptor": "1",
        "confirmar_apagar": False,
    },
    "luz_cocina": {
        "nombre": "Luz cocina",
        "icono": "🍳",
        "tipo": "interruptor",
        "dps_interruptor": "1",
        "confirmar_apagar": False,
    },
    "luz_chimenea": {
        "nombre": "Luz chimenea",
        "icono": "🪵",
        "tipo": "interruptor",
        "dps_interruptor": "1",
        "confirmar_apagar": False,
    },
    "luz_comedor": {
        "nombre": "Luz comedor",
        "icono": "🍽️",
        "tipo": "interruptor",
        "dps_interruptor": "1",
        "confirmar_apagar": False,
    },
    "ordenador": {
        "nombre": "Ordenador",
        "icono": "💻",
        "tipo": "consumo",
        "dps_interruptor": "1",
        "confirmar_apagar": True,
        "dps_valor": "19",
        "escala_valor": 0.1,
        "unidad": "W",
        "dps_kwh": "17",
        "escala_kwh": 0.01,
    },
    "nevera": {
        "nombre": "Nevera",
        "icono": "🧊",
        "tipo": "consumo",
        "dps_interruptor": "1",
        "confirmar_apagar": True,
        "dps_valor": "19",
        "escala_valor": 0.1,
        "unidad": "W",
        "dps_kwh": "17",
        "escala_kwh": 0.01,
    },
    "termo": {
        "nombre": "Termo",
        "icono": "🔥",
        "tipo": "consumo",
        "dps_interruptor": "1",
        "confirmar_apagar": False,
        "dps_valor": "19",
        "escala_valor": 0.1,
        "unidad": "W",
        "dps_kwh": "17",
        "escala_kwh": 0.01,
    },
    "bomba_agua": {
        "nombre": "Bomba de agua",
        "icono": "💧",
        "tipo": "consumo",
        "dps_interruptor": "1",
        "confirmar_apagar": False,
        "dps_valor": "19",
        "escala_valor": 0.1,
        "unidad": "W",
        "dps_kwh": "17",
        "escala_kwh": 0.01,
    },
    "piscina": {
        "nombre": "Piscina",
        "icono": "🏊",
        "tipo": "consumo",
        "dps_interruptor": "1",
        "confirmar_apagar": False,
        "dps_valor": "19",
        "escala_valor": 0.1,
        "unidad": "W",
        "dps_kwh": "17",
        "escala_kwh": 0.01,
    },
    "cascada": {
        "nombre": "Cascada",
        "icono": "🌊",
        "tipo": "consumo",
        "dps_interruptor": "1",
        "confirmar_apagar": False,
        "dps_valor": "19",
        "escala_valor": 0.1,
        "unidad": "W",
        "dps_kwh": "17",
        "escala_kwh": 0.01,
    },
    "rack": {
        "nombre": "Rack",
        "icono": "🖥️",
        "tipo": "consumo",
        "dps_interruptor": "1",
        "confirmar_apagar": True,
        "dps_valor": "19",
        "escala_valor": 0.1,
        "unidad": "W",
        "dps_kwh": "17",
        "escala_kwh": 0.01,
    },
    "vhf": {
        "nombre": "VHF",
        "icono": "📻",
        "tipo": "consumo",
        "dps_interruptor": "1",
        "confirmar_apagar": False,
        "dps_valor": "19",
        "escala_valor": 0.1,
        "unidad": "W",
        "dps_kwh": "17",
        "escala_kwh": 0.01,
    },
    "calefactor": {
        "nombre": "Calefactor",
        "icono": "♨️",
        "tipo": "temperatura",
        "dps_interruptor": "1",
        "confirmar_apagar": False,
        "dps_valor": "3",
        "escala_valor": 1.0,
        "unidad": "°C",
        "dps_objetivo": "2",
        "escala_objetivo": 1.0,
        # El calefactor de Joan no informa consumo: sus DPS son
        # 1 switch, 2 temp_set, 3 temp_current, 7 lock,
        # 19 countdown_set y 20 countdown_left (comprobado
        # 2026-12-17). El 19 NO es potencia. Joan confirmo que
        # consume 2000 W encendido y 0 apagado, sin punto
        # intermedio: consumo estimado segun el interruptor.
        "potencia_nominal_w": 2000,
    },
    "porche": {
        "nombre": "Porche",
        "icono": "🌿",
        "tipo": "consumo",
        "dps_interruptor": "1",
        "confirmar_apagar": False,
        "dps_valor": "19",
        "escala_valor": 0.1,
        "unidad": "W",
        "dps_kwh": "17",
        "escala_kwh": 0.01,
    },
    "aquaservice": {
        "nombre": "Aquaservice",
        "icono": "🚰",
        "tipo": "consumo",
        "dps_interruptor": "1",
        "confirmar_apagar": False,
        "dps_valor": "19",
        "escala_valor": 0.1,
        "unidad": "W",
        "dps_kwh": "17",
        "escala_kwh": 0.01,
    },
    "ventilador_1": {
        "nombre": "Ventilador 1",
        "icono": "🌀",
        "tipo": "consumo",
            "dps_interruptor": "1",
            "confirmar_apagar": False,
            "dps_valor": "19",
            "escala_valor": 0.1,
            "unidad": "W",
            "dps_kwh": "17",
            "escala_kwh": 0.01,
    },
    "ventilador_2": {
        "nombre": "Ventilador 2",
        "icono": "🌀",
        "tipo": "consumo",
        "dps_interruptor": "1",
        "confirmar_apagar": False,
        "dps_valor": "19",
        "escala_valor": 0.1,
        "unidad": "W",
        "dps_kwh": "17",
        "escala_kwh": 0.01,
    },
}

def _construir_cfg_smartlife():
    """Une los metadatos de app.py con las credenciales de config_dispositivos.py.

    Formato recomendado en config_dispositivos.py:
        CREDENCIALES_SMARTLIFE = {
            "termo": {"ip": "...", "id": "...", "key": "...", "version": 3.4},
            ...
        }

    Tambien se acepta DISPOSITIVOS_SMARTLIFE con la definicion completa
    de cada dispositivo; en ese caso sus valores tienen prioridad.
    """
    credenciales = _CRED_SMARTLIFE if isinstance(_CRED_SMARTLIFE, dict) else {}
    completos = _CFG_SMARTLIFE if isinstance(_CFG_SMARTLIFE, dict) else {}

    cfg = {}
    # Orden de la interfaz: primero los dispositivos conocidos en app.py,
    # despues cualquier dispositivo extra definido solo en el config.
    slugs = list(DISPOSITIVOS_SMARTLIFE_META.keys())
    for slug in list(credenciales.keys()) + list(completos.keys()):
        if slug not in slugs:
            slugs.append(slug)

    for slug in slugs:
        datos = {}
        datos.update(DISPOSITIVOS_SMARTLIFE_META.get(slug, {}))
        if isinstance(credenciales.get(slug), dict):
            datos.update(credenciales[slug])
        if isinstance(completos.get(slug), dict):
            datos.update(completos[slug])
        # Valores por defecto para que la interfaz no falle si falta algo.
        datos.setdefault("nombre", slug)
        datos.setdefault("icono", "🔌")
        datos.setdefault("tipo", "consumo")
        cfg[slug] = datos

    faltan = [
        slug for slug, datos in cfg.items()
        if not (datos.get("ip") and datos.get("id") and (datos.get("key") or datos.get("local_key")))
    ]
    if faltan:
        print(
            "[SolControl] Dispositivos SmartLife sin credenciales completas "
            f"en config_dispositivos.py: {', '.join(faltan)}"
        )
    return cfg


DISPOSITIVOS_SMARTLIFE_CFG = _construir_cfg_smartlife()

app = Flask(__name__)

ultima_lectura = {
    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "temp_ext": 20.0,
    "temp_int": 20.0,
    "v_red": 230.0,
    "p_solar": 0.0,
    "p_red": 0.0,
    "p_consumo": 0.0,
    "p_export": 0.0,
    "p_autoconsumida": 0.0,
    "kwh_solar": 0.0,
    "kwh_red": 0.0,
    "kwh_consumo": 0.0,
    "dps_raw": {}
}

lock_lectura = threading.Lock()
_ultimo_timestamp_guardado = None
_cache_ref_dps = {"mtime": None, "data": {}}

_estado_temp = {
    "temp_ext": {"valor": None, "rechazos": 0},
    "temp_int": {"valor": None, "rechazos": 0},
}


def _conectar_db():
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    return conn


def init_db():
    conn = _conectar_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL UNIQUE,
            p_solar REAL DEFAULT 0,
            p_red REAL DEFAULT 0,
            p_consumo REAL DEFAULT 0,
            p_export REAL DEFAULT 0,
            kwh_solar REAL DEFAULT 0,
            kwh_red REAL DEFAULT 0,
            kwh_consumo REAL DEFAULT 0,
            v_red REAL DEFAULT 0,
            temp_ext REAL DEFAULT 0,
            temp_int REAL DEFAULT 0
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_history_ts ON history(timestamp)")
    conn.commit()
    conn.close()


def _obtener_par_dispositivos():
    if isinstance(_CFG_LIST, (list, tuple)) and len(_CFG_LIST) >= 2:
        return _CFG_LIST[0], _CFG_LIST[1]
    if isinstance(_CFG_DICT, dict) and _CFG_DICT:
        valores = list(_CFG_DICT.values())
        d_sol = _CFG_DICT.get("kws_solar") or _CFG_DICT.get("solar") or (valores[0] if len(valores) > 0 else {})
        d_con = _CFG_DICT.get("kws_consumo") or _CFG_DICT.get("consumo") or (valores[1] if len(valores) > 1 else {})
        return d_sol, d_con
    return {}, {}


def _crear_cliente_tuya(cfg):
    dev_id = cfg.get("id", "")
    ip = cfg.get("ip", "")
    local_key = cfg.get("key") or cfg.get("local_key") or ""
    version = float(cfg.get("version", 3.4))

    dev = tinytuya.Device(dev_id, ip, local_key)
    dev.set_version(version)
    dev.set_socketTimeout(2.0)
    return dev


def _leer_dps_unicos(cfg, etiqueta):
    if not cfg:
        return {}
    ip = cfg.get("ip", "")
    dev = _crear_cliente_tuya(cfg)

    resp = dev.status()
    if isinstance(resp, dict) and isinstance(resp.get("dps"), dict):
        return resp["dps"]
    if isinstance(resp, dict) and "Error" in resp:
        print(f"[SolControl] Error TinyTuya en {etiqueta} ({ip}): {resp.get('Error')}")
    return {}


def _cambiar_interruptor_smartlife(cfg, encender: bool):
    dps_sw = str(cfg.get("dps_interruptor", "1"))
    dev = _crear_cliente_tuya(cfg)
    resp = dev.set_value(dps_sw, bool(encender))
    if isinstance(resp, dict) and "Error" in resp:
        raise RuntimeError(resp.get("Error"))

    if isinstance(resp, dict) and isinstance(resp.get("dps"), dict) and dps_sw in resp["dps"]:
        return bool(resp["dps"][dps_sw])

    dps = _leer_dps_unicos(cfg, cfg.get("nombre", "SmartLife"))
    if dps_sw in dps:
        return bool(dps[dps_sw])
    return bool(encender)


def _construir_item_dispositivo(dev_id_slug, cfg, lectura):
    tipo = cfg.get("tipo", "consumo")
    unidad = cfg.get("unidad", "°C" if tipo == "temperatura" else "W")
    etiqueta = "TEMPERATURA" if tipo == "temperatura" else ("INTERRUPTOR" if tipo == "interruptor" else "CONSUMO")
    return {
        "id": dev_id_slug,
        "nombre": cfg["nombre"],
        "icono": cfg["icono"],
        "tipo": tipo,
        "etiqueta": etiqueta,
        "unidad": unidad,
        "valor": lectura["valor"],
        # En consumo el valor ya es la potencia; en temperatura
        # (calefactor) viene aparte si el dispositivo la informa.
        "potencia_w": lectura["valor"] if tipo == "consumo" else lectura.get("potencia_w"),
        "consumo_estimado": bool(lectura.get("consumo_estimado")),
        "kwh": lectura["kwh"],
        "pie_etiqueta": lectura["pie_etiqueta"],
        "pie_valor": lectura["pie_valor"],
        "encendido": lectura["encendido"],
        "controlable": lectura["controlable"],
        "confirmar_apagar": lectura["confirmar_apagar"],
        "estado": lectura["estado"],
    }


def _leer_dispositivo_smartlife(cfg):
    dps = _leer_dps_unicos(cfg, cfg.get("nombre", "SmartLife"))
    dps_sw = str(cfg.get("dps_interruptor", "1"))
    confirmar_apagar = bool(cfg.get("confirmar_apagar", False))
    tipo = cfg.get("tipo", "consumo")

    if not dps:
        return {
            "valor": None,
            "kwh": None,
            "pie_etiqueta": None if tipo == "interruptor" else ("Consigna" if tipo == "temperatura" else "Energía acumulada"),
            "pie_valor": None,
            "encendido": None,
            "controlable": False,
            "confirmar_apagar": confirmar_apagar,
            "estado": "Sin conexión",
        }

    encendido = bool(dps[dps_sw]) if dps_sw in dps else None

    if tipo == "interruptor":
        return {
            "valor": None,
            "kwh": None,
            "pie_etiqueta": None,
            "pie_valor": None,
            "encendido": encendido,
            "controlable": encendido is not None,
            "confirmar_apagar": confirmar_apagar,
            "estado": "Online",
        }

    dps_key = str(cfg.get("dps_valor", "19"))
    escala = float(cfg.get("escala_valor", 0.1))

    valor = None
    if dps_key in dps:
        try:
            raw = float(dps[dps_key])
            valor = round(raw * escala, 1) if tipo == "temperatura" else round(max(0.0, raw * escala), 1)
        except (TypeError, ValueError):
            valor = None

    if tipo == "temperatura":
        dps_obj = str(cfg.get("dps_objetivo", "2"))
        escala_obj = float(cfg.get("escala_objetivo", 1.0))
        pie_valor = None
        if dps_obj in dps:
            try:
                pie_valor = f"{round(float(dps[dps_obj]) * escala_obj, 1):.1f} °C"
            except (TypeError, ValueError):
                pie_valor = None
        # Sin DPS de consumo: consumo estimado por la potencia
        # nominal si esta definida (calefactor: 2000 W encendido,
        # 0 apagado, sin punto intermedio, segun Joan).
        potencia_nominal = cfg.get("potencia_nominal_w")
        if potencia_nominal is not None and encendido is not None:
            potencia_w = float(potencia_nominal) if encendido else 0.0
            consumo_estimado = True
        else:
            potencia_w = None
            consumo_estimado = False
        return {
            "valor": valor,
            "potencia_w": potencia_w,
            "consumo_estimado": consumo_estimado,
            "kwh": None,
            "pie_etiqueta": "Consigna",
            "pie_valor": pie_valor,
            "encendido": encendido,
            "controlable": encendido is not None,
            "confirmar_apagar": confirmar_apagar,
            "estado": "Online",
        }

    dps_kwh = str(cfg.get("dps_kwh", "17"))
    escala_kwh = float(cfg.get("escala_kwh", 0.01))
    kwh = 0.0
    if dps_kwh in dps:
        try:
            kwh = round(max(0.0, float(dps[dps_kwh]) * escala_kwh), 2)
        except (TypeError, ValueError):
            kwh = 0.0

    return {
        "valor": valor if valor is not None else 0.0,
        "kwh": kwh,
        "pie_etiqueta": "Energía acumulada",
        "pie_valor": f"{kwh:.2f} kWh",
        "encendido": encendido,
        "controlable": encendido is not None,
        "confirmar_apagar": confirmar_apagar,
        "estado": "Online",
    }


def _consultar_un_dispositivo(dev_id_slug, cfg):
    tipo = cfg.get("tipo", "consumo")
    confirmar_apagar = bool(cfg.get("confirmar_apagar", False))
    pie_defecto = None if tipo == "interruptor" else ("Consigna" if tipo == "temperatura" else "Energía acumulada")

    if not (cfg.get("ip") and cfg.get("id") and cfg.get("key")):
        return _construir_item_dispositivo(dev_id_slug, cfg, {
            "valor": None,
            "kwh": None,
            "pie_etiqueta": pie_defecto,
            "pie_valor": None,
            "encendido": None,
            "controlable": False,
            "confirmar_apagar": confirmar_apagar,
            "estado": "Pendiente configurar",
        })

    try:
        lectura = _leer_dispositivo_smartlife(cfg)
    except Exception as e:
        print(f"[SolControl] Error leyendo {cfg.get('nombre')}: {e}")
        lectura = {
            "valor": None,
            "kwh": None,
            "pie_etiqueta": pie_defecto,
            "pie_valor": None,
            "encendido": None,
            "controlable": False,
            "confirmar_apagar": confirmar_apagar,
            "estado": "Sin conexión",
        }

    return _construir_item_dispositivo(dev_id_slug, cfg, lectura)


def _sanear_temperatura(raw_val, clave_estado):
    estado = _estado_temp[clave_estado]
    ultimo_valido = estado["valor"]
    base = ultimo_valido if ultimo_valido is not None else 20.0

    if raw_val is None:
        return base

    try:
        val = round(float(raw_val), 1)
    except (TypeError, ValueError):
        return base

    if not (TEMP_MIN <= val <= TEMP_MAX):
        estado["rechazos"] += 1
        return base

    if ultimo_valido is None:
        estado["valor"] = val
        estado["rechazos"] = 0
        return val

    if abs(val - ultimo_valido) <= MAX_DELTA_TEMP:
        estado["valor"] = val
        estado["rechazos"] = 0
        return val

    estado["rechazos"] += 1
    if estado["rechazos"] >= MAX_RECHAZOS_SEGUIDOS:
        estado["valor"] = val
        estado["rechazos"] = 0
        return val

    return ultimo_valido


def leer_dispositivos_kws():
    cfg1, cfg2 = _obtener_par_dispositivos()
    st1 = {}
    st2 = {}

    try:
        st1 = _leer_dps_unicos(cfg1, "KWS_1")
    except Exception as e:
        print(f"[SolControl] Excepcion leyendo KWS_1 ({cfg1.get('ip')}): {e}")

    try:
        st2 = _leer_dps_unicos(cfg2, "KWS_2")
    except Exception as e:
        print(f"[SolControl] Excepcion leyendo KWS_2 ({cfg2.get('ip')}): {e}")

    with lock_lectura:
        prev_v = ultima_lectura.get("v_red", 230.0)
        prev_solar = ultima_lectura.get("p_solar", 0.0)
        prev_consumo = ultima_lectura.get("p_consumo", 0.0)
        prev_kwh_solar = ultima_lectura.get("kwh_solar", 0.0)
        prev_kwh_consumo = ultima_lectura.get("kwh_consumo", 0.0)

    try:
        if "101" in st1:
            v_red = round(float(st1["101"]) / 10.0, 1)
        elif "101" in st2:
            v_red = round(float(st2["101"]) / 10.0, 1)
        else:
            v_red = prev_v
    except (TypeError, ValueError):
        v_red = prev_v

    try:
        p_solar = round(max(0.0, float(st1["103"]) / 10.0), 1) if "103" in st1 else prev_solar
    except (TypeError, ValueError):
        p_solar = prev_solar

    try:
        p_consumo = round(max(0.0, float(st2["103"]) / 10.0), 1) if "103" in st2 else prev_consumo
    except (TypeError, ValueError):
        p_consumo = prev_consumo

    temp_ext = _sanear_temperatura(st1.get("108"), "temp_ext")
    temp_int = _sanear_temperatura(st2.get("108"), "temp_int")

    # DPS 105 viene en Wh: hay que dividir entre 1000 para obtener kWh.
    # Con /100 el acumulado crecía 10 veces más rápido que la energía real
    # (comprobado el 2026-12-15: +18,28 kWh en 4 h con picos de ~1 kW).
    try:
        kwh_solar = round(float(st1["105"]) / 1000.0, 3) if "105" in st1 else prev_kwh_solar
    except (TypeError, ValueError):
        kwh_solar = prev_kwh_solar

    try:
        kwh_consumo = round(float(st2["105"]) / 1000.0, 3) if "105" in st2 else prev_kwh_consumo
    except (TypeError, ValueError):
        kwh_consumo = prev_kwh_consumo

    balance_red = p_consumo - p_solar
    p_red = round(max(0.0, balance_red), 1)
    p_export = round(max(0.0, -balance_red), 1)
    p_autoconsumida = round(min(p_solar, p_consumo), 1)
    kwh_red = round(max(0.0, kwh_consumo - kwh_solar), 3)

    return {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "temp_ext": temp_ext,
        "temp_int": temp_int,
        "v_red": v_red,
        "p_solar": p_solar,
        "p_red": p_red,
        "p_consumo": p_consumo,
        "p_export": p_export,
        "p_autoconsumida": p_autoconsumida,
        "kwh_solar": kwh_solar,
        "kwh_red": kwh_red,
        "kwh_consumo": kwh_consumo,
        "dps_raw": {
            "kws_1": st1,
            "kws_2": st2
        }
    }


def guardar_lectura_db(datos):
    global _ultimo_timestamp_guardado
    ts = datos["timestamp"]
    if ts == _ultimo_timestamp_guardado:
        return

    conn = _conectar_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT OR IGNORE INTO history (
            timestamp, p_solar, p_red, p_consumo, p_export,
            kwh_solar, kwh_red, kwh_consumo, v_red, temp_ext, temp_int
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        ts,
        datos["p_solar"],
        datos["p_red"],
        datos["p_consumo"],
        datos["p_export"],
        datos["kwh_solar"],
        datos["kwh_red"],
        datos["kwh_consumo"],
        datos["v_red"],
        datos["temp_ext"],
        datos["temp_int"]
    ))
    conn.commit()
    conn.close()
    _ultimo_timestamp_guardado = ts


def bucle_recoleccion(intervalo_guardado=10):
    ultimo_guardado = 0.0
    while True:
        try:
            lectura = leer_dispositivos_kws()
            with lock_lectura:
                ultima_lectura.clear()
                ultima_lectura.update(lectura)

            ahora = time.monotonic()
            if ahora - ultimo_guardado >= intervalo_guardado:
                guardar_lectura_db(lectura)
                ultimo_guardado = ahora
        except Exception as e:
            print(f"[SolControl] Error en bucle principal: {e}")

        time.sleep(10)


def _leer_referencia_dps():
    if not os.path.exists(REF_DPS_PATH):
        return {}
    try:
        mtime = os.path.getmtime(REF_DPS_PATH)
        if _cache_ref_dps["mtime"] != mtime:
            with open(REF_DPS_PATH, "r", encoding="utf-8") as f:
                _cache_ref_dps["data"] = json.load(f)
            _cache_ref_dps["mtime"] = mtime
        return _cache_ref_dps["data"]
    except Exception:
        return {}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/estadisticas")
def estadisticas():
    return render_template("estadisticas.html")


@app.route("/dispositivos")
def dispositivos():
    return render_template("dispositivos.html")


@app.route("/api/dispositivos")
def api_dispositivos():
    orden = list(DISPOSITIVOS_SMARTLIFE_CFG.keys())
    resultados = {}
    with ThreadPoolExecutor(max_workers=17) as pool:
        futuros = {
            pool.submit(_consultar_un_dispositivo, slug, cfg): slug
            for slug, cfg in DISPOSITIVOS_SMARTLIFE_CFG.items()
        }
        for fut in as_completed(futuros):
            slug = futuros[fut]
            resultados[slug] = fut.result()

    items = [resultados[slug] for slug in orden if slug in resultados]
    return jsonify({"dispositivos": items})


@app.route("/api/dispositivos/<dev_id>/interruptor", methods=["POST"])
def api_dispositivo_interruptor(dev_id):
    cfg = DISPOSITIVOS_SMARTLIFE_CFG.get(dev_id)
    if not cfg:
        return jsonify({"ok": False, "error": "Dispositivo no encontrado"}), 404

    if not (cfg.get("ip") and cfg.get("id") and cfg.get("key")):
        return jsonify({"ok": False, "error": "Dispositivo sin configurar"}), 400

    payload = request.get_json(silent=True) or {}
    if "encendido" not in payload:
        return jsonify({"ok": False, "error": "Falta el parámetro 'encendido'"}), 400

    encender = bool(payload["encendido"])
    try:
        estado_real = _cambiar_interruptor_smartlife(cfg, encender)
        return jsonify({"ok": True, "id": dev_id, "encendido": estado_real})
    except Exception as e:
        print(f"[SolControl] Error cambiando interruptor de {cfg.get('nombre')}: {e}")
        return jsonify({"ok": False, "error": str(e)}), 502


_cache_acumulados = {"ts": 0.0, "data": {}}


def _acumulados_brutos():
    """kWh acumulados brutos de importada, exportada y autoconsumida.

    Se integran las muestras de potencia del historico (cada muestra
    cuenta hasta la siguiente; huecos de mas de 30 s cuentan 10 s).
    A diferencia de kwh_red (neto), estos tres solo suman en su sentido.
    """
    import time as _time
    ahora = _time.time()
    if ahora - _cache_acumulados["ts"] < 60 and _cache_acumulados["data"]:
        return _cache_acumulados["data"]
    datos = {
        "kwh_importada": 0.0,
        "kwh_exportada": 0.0,
        "kwh_autoconsumida": 0.0,
    }
    try:
        conn = _conectar_db()
        fila = conn.execute("""
            WITH muestras AS (
                SELECT p_solar, p_consumo, p_red, p_export,
                       CAST(strftime('%s', timestamp) AS INTEGER) AS ts
                FROM history
            ), con_dt AS (
                SELECT *,
                       CASE
                           WHEN LEAD(ts) OVER (ORDER BY ts) IS NULL THEN 10
                           WHEN LEAD(ts) OVER (ORDER BY ts) - ts > 30 THEN 10
                           ELSE LEAD(ts) OVER (ORDER BY ts) - ts
                       END AS dt
                FROM muestras
            )
            SELECT
                COALESCE(SUM(p_red * dt), 0) / 3600000.0,
                COALESCE(SUM(p_export * dt), 0) / 3600000.0,
                COALESCE(SUM(MIN(p_solar, p_consumo) * dt), 0) / 3600000.0
            FROM con_dt
        """).fetchone()
        conn.close()
        if fila:
            datos = {
                "kwh_importada": round(fila[0], 3),
                "kwh_exportada": round(fila[1], 3),
                "kwh_autoconsumida": round(fila[2], 3),
            }
    except Exception as e:
        print(f"[SolControl] Error calculando acumulados brutos: {e}")
    _cache_acumulados["ts"] = ahora
    _cache_acumulados["data"] = datos
    return datos

def _icono_descripcion_tiempo(codigo, es_dia=True):
    """Codigo WMO de Open-Meteo -> (icono, descripcion)."""
    try:
        codigo = int(codigo)
    except (TypeError, ValueError):
        return "🌤️", "Sin datos"
    if codigo == 0:
        return ("☀️" if es_dia else "🌙"), "Despejado"
    if codigo == 1:
        return ("🌤️" if es_dia else "🌙"), "Casi despejado"
    if codigo == 2:
        return ("⛅" if es_dia else "☁️"), "Intervalos nubosos"
    if codigo == 3:
        return "☁️", "Nublado"
    if codigo in (45, 48):
        return "🌫️", "Niebla"
    if codigo in (51, 53, 55):
        return "🌦️", "Llovizna"
    if codigo in (56, 57, 66, 67):
        return "🌧️", "Lluvia helada"
    if codigo == 61:
        return "🌧️", "Lluvia débil"
    if codigo == 63:
        return "🌧️", "Lluvia"
    if codigo == 65:
        return "🌧️", "Lluvia fuerte"
    if codigo in (71, 73, 75, 77):
        return "🌨️", "Nieve"
    if codigo in (80, 81):
        return "🌦️", "Chubascos"
    if codigo == 82:
        return "🌧️", "Chubascos fuertes"
    if codigo in (85, 86):
        return "🌨️", "Chubascos de nieve"
    if codigo == 95:
        return "⛈️", "Tormenta"
    if codigo in (96, 99):
        return "⛈️", "Tormenta con granizo"
    return "🌤️", "Tiempo variable"


def _obtener_tiempo_actual():
    """Tiempo actual de Open-Meteo, con cache de 15 minutos.

    Si la consulta falla se devuelve el ultimo dato bueno aunque sea
    antiguo; si nunca ha funcionado, ok=False y la pagina muestra --.
    """
    ahora = time.time()
    with _lock_tiempo:
        if (_cache_tiempo["data"]
                and ahora - _cache_tiempo["ts"] < TIEMPO_CACHE_SEGUNDOS):
            return _cache_tiempo["data"]
        parametros = urllib.parse.urlencode({
            "latitude": TIEMPO_LATITUD,
            "longitude": TIEMPO_LONGITUD,
            "current": "temperature_2m,weather_code,is_day,wind_speed_10m",
            "timezone": "Europe/Madrid",
        })
        url = "https://api.open-meteo.com/v1/forecast?" + parametros
        try:
            peticion = urllib.request.Request(
                url, headers={"User-Agent": "SolControl/1.0"})
            with urllib.request.urlopen(peticion, timeout=5) as respuesta:
                payload = json.load(respuesta)
            actual = payload.get("current") or {}
            icono, descripcion = _icono_descripcion_tiempo(
                actual.get("weather_code"), bool(actual.get("is_day", 1)))
            datos = {
                "ok": True,
                "lugar": TIEMPO_NOMBRE,
                "icono": icono,
                "descripcion": descripcion,
                "codigo": actual.get("weather_code"),
                "temperatura": actual.get("temperature_2m"),
                "viento_kmh": actual.get("wind_speed_10m"),
                "actualizado": actual.get("time"),
            }
            _cache_tiempo["ts"] = ahora
            _cache_tiempo["data"] = datos
            return datos
        except Exception as e:
            print(f"[SolControl] Error consultando el tiempo actual: {e}")
            if _cache_tiempo["data"]:
                return _cache_tiempo["data"]
            return {
                "ok": False,
                "lugar": TIEMPO_NOMBRE,
                "icono": "🌤️",
                "descripcion": "Sin datos",
            }


@app.route("/api/tiempo")
def api_tiempo():
    return jsonify(_obtener_tiempo_actual())


@app.route("/api/live")
def api_live():
    with lock_lectura:
        datos = dict(ultima_lectura)
    datos.update(_acumulados_brutos())
    return jsonify(datos)


@app.route("/api/dps")
def api_dps():
    ref = _leer_referencia_dps()
    with lock_lectura:
        actual = ultima_lectura.get("dps_raw", {})
    cfg1, cfg2 = _obtener_par_dispositivos()
    # Nunca devolver cfg1/cfg2 completos: contienen ip, id y local key.
    def _info_publica(cfg, nombre_defecto):
        cfg = cfg if isinstance(cfg, dict) else {}
        return {
            "nombre": cfg.get("nombre", nombre_defecto),
            "configurado": bool(
                cfg.get("ip") and cfg.get("id")
                and (cfg.get("key") or cfg.get("local_key"))
            ),
        }

    return jsonify({
        "dps": actual,
        "referencia": ref,
        "dispositivos": {
            "kws_1": _info_publica(cfg1, "KWS Placas"),
            "kws_2": _info_publica(cfg2, "KWS Consumo"),
        }
    })


@app.route("/api/history")
def api_history():
    conn = _conectar_db()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("""
        SELECT timestamp, p_solar, p_red, p_consumo, p_export, temp_ext, temp_int
        FROM history
        ORDER BY id DESC
        LIMIT 720
    """)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    rows.reverse()
    return jsonify(rows)


@app.route("/api/stats")
def api_stats():
    """Estadisticas por periodo.

    - diario:  lineas de potencia media (W) por hora.
    - semanal: barras de energia (kWh) por dia, de lunes a domingo.
    - mensual: barras de energia (kWh) por mes, de enero a diciembre
               del ano indicado por offset (0 = ano actual).
    - anual:   barras de energia (kWh) por ano (ventana de 10 anos
               que termina en el ano actual + offset).

    En las barras, el segmento solar es la energia solar autoconsumida,
    de modo que solar autoconsumida + comprada = consumida. La generacion
    total y la exportada se devuelven aparte para el tooltip, porque
    generacion total + comprada seria mayor que el consumo cuando hay
    exportacion a red.
    """
    periodo = request.args.get("periodo", request.args.get("period", "diario"))
    try:
        offset = int(request.args.get("offset", 0))
    except ValueError:
        offset = 0

    hoy = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    nombres_mes = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
                   "Julio", "Agosto", "Septiembre", "Octubre",
                   "Noviembre", "Diciembre"]

    if periodo in ("diario", "daily"):
        periodo = "diario"
        inicio = hoy + timedelta(days=offset)
        fin = inicio + timedelta(days=1)
        etiqueta_rango = inicio.strftime("%d/%m/%Y")
        formato_clave_sql = "%H"
        tramos = [(f"{hora:02d}", f"{hora:02d}:00", f"{hora:02d}:00")
                  for hora in range(24)]
        tipo_grafica = "lineas"
        unidad = "W"
    elif periodo in ("semanal", "weekly"):
        periodo = "semanal"
        lunes = hoy - timedelta(days=hoy.weekday()) + timedelta(weeks=offset)
        inicio = lunes
        fin = inicio + timedelta(days=7)
        etiqueta_rango = (
            f"{inicio.strftime('%d/%m/%Y')} - "
            f"{(fin - timedelta(days=1)).strftime('%d/%m/%Y')}"
        )
        formato_clave_sql = "%Y-%m-%d"
        dias = ["Lunes", "Martes", "Miércoles", "Jueves",
                "Viernes", "Sábado", "Domingo"]
        tramos = []
        for d in range(7):
            fecha = inicio + timedelta(days=d)
            tramos.append((
                fecha.strftime("%Y-%m-%d"),
                dias[d],
                f"{dias[d]} {fecha.strftime('%d/%m/%Y')}",
            ))
        tipo_grafica = "barras"
        unidad = "kWh"
    elif periodo in ("mensual", "monthly"):
        # Mensual = los 12 meses del ano (offset mueve el ano).
        periodo = "mensual"
        year = hoy.year + offset
        inicio = datetime(year, 1, 1)
        fin = datetime(year + 1, 1, 1)
        etiqueta_rango = str(year)
        formato_clave_sql = "%m"
        tramos = [(f"{mes:02d}", nombres_mes[mes - 1],
                   f"{nombres_mes[mes - 1]} {year}")
                  for mes in range(1, 13)]
        tipo_grafica = "barras"
        unidad = "kWh"
    else:
        # Anual = un tramo por ano, ventana de 10 anos.
        periodo = "anual"
        year_fin = hoy.year + offset
        year_inicio = year_fin - 9
        inicio = datetime(year_inicio, 1, 1)
        fin = datetime(year_fin + 1, 1, 1)
        etiqueta_rango = f"{year_inicio} - {year_fin}"
        formato_clave_sql = "%Y"
        tramos = [(str(year), str(year), f"Año {year}")
                  for year in range(year_inicio, year_fin + 1)]
        tipo_grafica = "barras"
        unidad = "kWh"

    conn = _conectar_db()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    if tipo_grafica == "lineas":
        # Potencia media por hora. El segmento solar apilado es la
        # autoconsumida media, MIN(solar, consumo) muestra a muestra:
        # si se apilara la generacion total, solar + importacion
        # superaria al consumo en las horas con exportacion, porque
        # dentro de una hora puede haber ratos importando y ratos
        # exportando y ambas medias salen positivas.
        cur.execute(f"""
            SELECT strftime('{formato_clave_sql}', timestamp) AS clave,
                   AVG(MIN(p_solar, p_consumo)) AS solar,
                   AVG(p_red)     AS red,
                   AVG(p_consumo) AS consumo,
                   AVG(p_solar)   AS generada,
                   AVG(p_export)  AS exportada,
                   AVG(temp_ext)  AS temp_ext,
                   MAX(temp_ext)  AS temp_ext_max,
                   MIN(temp_ext)  AS temp_ext_min,
                   AVG(temp_int)  AS temp_int,
                   MAX(temp_int)  AS temp_int_max,
                   MIN(temp_int)  AS temp_int_min
            FROM history
            WHERE timestamp >= ? AND timestamp < ?
            GROUP BY clave
        """, (inicio.strftime("%Y-%m-%d %H:%M:%S"),
              fin.strftime("%Y-%m-%d %H:%M:%S")))
    else:
        # Energia integrando la potencia de cada muestra durante el
        # tiempo hasta la siguiente. Si hay un hueco largo sin datos
        # (app parada, etc.) solo se cuenta el intervalo nominal de
        # 10 s, para no inventar energia durante el hueco.
        # kWh = W * segundos / 3.600.000
        cur.execute(f"""
            WITH muestras AS (
                SELECT timestamp, p_solar, p_red, p_consumo, p_export,
                       temp_ext, temp_int,
                       LEAD(timestamp) OVER (ORDER BY timestamp) AS siguiente
                FROM history
                WHERE timestamp >= ? AND timestamp < ?
            ),
            con_dt AS (
                SELECT *,
                       CASE
                           WHEN siguiente IS NULL THEN 10.0
                           WHEN (julianday(siguiente) - julianday(timestamp)) * 86400.0 <= 0 THEN 0.0
                           WHEN (julianday(siguiente) - julianday(timestamp)) * 86400.0 > 30.0 THEN 10.0
                           ELSE (julianday(siguiente) - julianday(timestamp)) * 86400.0
                       END AS dt
                FROM muestras
            )
            SELECT strftime('{formato_clave_sql}', timestamp) AS clave,
                   SUM(MIN(p_solar, p_consumo) * dt) / 3600000.0 AS solar,
                   SUM(p_red * dt) / 3600000.0                   AS red,
                   SUM(p_consumo * dt) / 3600000.0               AS consumo,
                   SUM(p_solar * dt) / 3600000.0                 AS generada,
                   SUM(p_export * dt) / 3600000.0                AS exportada,
                   AVG(temp_ext) AS temp_ext,
                   MAX(temp_ext) AS temp_ext_max,
                   MIN(temp_ext) AS temp_ext_min,
                   AVG(temp_int) AS temp_int,
                   MAX(temp_int) AS temp_int_max,
                   MIN(temp_int) AS temp_int_min
            FROM con_dt
            GROUP BY clave
        """, (inicio.strftime("%Y-%m-%d %H:%M:%S"),
              fin.strftime("%Y-%m-%d %H:%M:%S")))

    por_clave = {r["clave"]: dict(r) for r in cur.fetchall()}
    conn.close()

    def serie(campo, decimales=1):
        # None en los tramos sin datos para dejar hueco en la grafica.
        valores = []
        for clave, _etiqueta, _detalle in tramos:
            fila = por_clave.get(clave)
            valor = fila.get(campo) if fila else None
            valores.append(
                round(float(valor), decimales) if valor is not None else None
            )
        return valores

    decimales = 1 if tipo_grafica == "lineas" else 3
    return jsonify({
        "periodo": periodo,
        "offset": offset,
        "rango": etiqueta_rango,
        "tipo_grafica": tipo_grafica,
        "unidad": unidad,
        "labels": [etiqueta for _c, etiqueta, _d in tramos],
        "labels_detalle": [detalle for _c, _e, detalle in tramos],
        # solar: solar autoconsumida media (W) en diario;
        #        solar autoconsumida (kWh) en barras.
        # generada/exportada: totales, para el tooltip.
        "solar": serie("solar", decimales),
        # red: importacion media (W) en diario; comprada (kWh) en barras.
        "red": serie("red", decimales),
        "consumo": serie("consumo", decimales),
        "generada": serie("generada", decimales),
        "exportada": serie("exportada", decimales),
        "temp_ext": serie("temp_ext", 1),
        "temp_ext_max": serie("temp_ext_max", 1),
        "temp_ext_min": serie("temp_ext_min", 1),
        "temp_int": serie("temp_int", 1),
        "temp_int_max": serie("temp_int_max", 1),
        "temp_int_min": serie("temp_int_min", 1)
    })

init_db()
hilo = threading.Thread(target=bucle_recoleccion, args=(10,), daemon=True)
hilo.start()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=3333, debug=False)


