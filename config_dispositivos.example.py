# config_dispositivos.py
# Credenciales locales de SolControl.
#
# IMPORTANTE:
# - Rellena ip, id y key con los valores reales de cada dispositivo.
# - No subas este archivo a GitHub ni lo compartas.
# - Si ya tenias un config_dispositivos.py con los KWS, conserva
#   tus valores actuales y anade CREDENCIALES_SMARTLIFE.

# Medidores KWS: kws_solar = placas, kws_consumo = vivienda.
DISPOSITIVOS = {
    "kws_solar": {
        "nombre": "KWS Placas",
        "ip": "192.168.1.XXX",
        "id": "PON_AQUI_EL_ID",
        "key": "PON_AQUI_LA_LOCAL_KEY",
        "version": 3.4,
    },
    "kws_consumo": {
        "nombre": "KWS Consumo",
        "ip": "192.168.1.XXX",
        "id": "PON_AQUI_EL_ID",
        "key": "PON_AQUI_LA_LOCAL_KEY",
        "version": 3.4,
    },
}

# Dispositivos SmartLife. La clave de cada entrada debe coincidir
# con el slug usado en app.py (termo, piscina, luz_sofa, etc.).
CREDENCIALES_SMARTLIFE = {
    # Luz sofa
    "luz_sofa": {
        "ip": "192.168.1.XXX",
        "id": "PON_AQUI_EL_ID",
        "key": "PON_AQUI_LA_LOCAL_KEY",
        "version": 3.4,
    },
    # Luz cocina
    "luz_cocina": {
        "ip": "192.168.1.XXX",
        "id": "PON_AQUI_EL_ID",
        "key": "PON_AQUI_LA_LOCAL_KEY",
        "version": 3.4,
    },
    # Luz chimenea
    "luz_chimenea": {
        "ip": "192.168.1.XXX",
        "id": "PON_AQUI_EL_ID",
        "key": "PON_AQUI_LA_LOCAL_KEY",
        "version": 3.4,
    },
    # Luz comedor
    "luz_comedor": {
        "ip": "192.168.1.XXX",
        "id": "PON_AQUI_EL_ID",
        "key": "PON_AQUI_LA_LOCAL_KEY",
        "version": 3.4,
    },
    # Ordenador
    "ordenador": {
        "ip": "192.168.1.XXX",
        "id": "PON_AQUI_EL_ID",
        "key": "PON_AQUI_LA_LOCAL_KEY",
        "version": 3.4,
    },
    # Nevera
    "nevera": {
        "ip": "192.168.1.XXX",
        "id": "PON_AQUI_EL_ID",
        "key": "PON_AQUI_LA_LOCAL_KEY",
        "version": 3.4,
    },
    # Termo
    "termo": {
        "ip": "192.168.1.XXX",
        "id": "PON_AQUI_EL_ID",
        "key": "PON_AQUI_LA_LOCAL_KEY",
        "version": 3.4,
    },
    # Bomba de agua
    "bomba_agua": {
        "ip": "192.168.1.XXX",
        "id": "PON_AQUI_EL_ID",
        "key": "PON_AQUI_LA_LOCAL_KEY",
        "version": 3.4,
    },
    # Piscina
    "piscina": {
        "ip": "192.168.1.XXX",
        "id": "PON_AQUI_EL_ID",
        "key": "PON_AQUI_LA_LOCAL_KEY",
        "version": 3.4,
    },
    # Cascada
    "cascada": {
        "ip": "192.168.1.XXX",
        "id": "PON_AQUI_EL_ID",
        "key": "PON_AQUI_LA_LOCAL_KEY",
        "version": 3.4,
    },
    # Rack
    "rack": {
        "ip": "192.168.1.XXX",
        "id": "PON_AQUI_EL_ID",
        "key": "PON_AQUI_LA_LOCAL_KEY",
        "version": 3.4,
    },
    # VHF
    "vhf": {
        "ip": "192.168.1.XXX",
        "id": "PON_AQUI_EL_ID",
        "key": "PON_AQUI_LA_LOCAL_KEY",
        "version": 3.4,
    },
    # Calefactor
    "calefactor": {
        "ip": "192.168.1.XXX",
        "id": "PON_AQUI_EL_ID",
        "key": "PON_AQUI_LA_LOCAL_KEY",
        "version": 3.4,
    },
    # Porche
    "porche": {
        "ip": "192.168.1.XXX",
        "id": "PON_AQUI_EL_ID",
        "key": "PON_AQUI_LA_LOCAL_KEY",
        "version": 3.4,
    },
    # Aquaservice
    "aquaservice": {
        "ip": "192.168.1.XXX",
        "id": "PON_AQUI_EL_ID",
        "key": "PON_AQUI_LA_LOCAL_KEY",
        "version": 3.4,
    },
    # Ventilador 1
    "ventilador_1": {
        "ip": "192.168.1.XXX",
        "id": "PON_AQUI_EL_ID",
        "key": "PON_AQUI_LA_LOCAL_KEY",
        "version": 3.4,
    },
    # Ventilador 2
    "ventilador_2": {
        "ip": "192.168.1.XXX",
        "id": "PON_AQUI_EL_ID",
        "key": "PON_AQUI_LA_LOCAL_KEY",
        "version": 3.4,
    },
}

# Opcional: ubicacion para el tiempo actual de la pagina principal.
# Si no se pone, SolControl usa Aldover por defecto.
# UBICACION_TIEMPO = {"nombre": "Aldover", "latitud": 40.88, "longitud": 0.50}
