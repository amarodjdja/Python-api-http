"""
EcoTech Solutions - Integración de Servicios Externos
ES3: Consumo de APIs, Seguridad, Manejo de Errores
"""

#SmallHelpers
def separador(titulo: str):
    print(f"\n{'-' * 45}")
    print(f"  {titulo}")
    print(f"{'-' * 45}")

import os
import json
import bcrypt
import getpass
import requests
from dotenv import load_dotenv

# Cargar variables de entorno (.env) — protege la API key
load_dotenv()

WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")
USUARIOS_FILE = "usuarios.json"

# Países disponibles con su código para la API (moneda)

MONEDAS_VALIDAS = ["USD", "EUR", "GBP", "JPY", "CLP", "BRL", "ARS", "MXN"]

#--Autenticación con credenciales encriptadas

def inicializar_usuarios():
    """Crea el archivo de usuarios con un admin por defecto si no existe."""
    if not os.path.exists(USUARIOS_FILE):
        password_hash = bcrypt.hashpw("admin123".encode(), bcrypt.gensalt())
        usuarios = {"admin": password_hash.decode()}
        with open(USUARIOS_FILE, "w") as f:
            json.dump(usuarios, f)


def verificar_credenciales(usuario: str, contrasena: str) -> bool:
    """Compara la contraseña ingresada con el hash almacenado."""
    with open(USUARIOS_FILE, "r") as f:
        usuarios = json.load(f)
    if usuario not in usuarios:
        return False
    return bcrypt.checkpw(contrasena.encode(), usuarios[usuario].encode())


def login() -> bool:
    """Control de acceso: permite 3 intentos antes de bloquear."""
    print("\n" + "/" * 45)
    print("  Inicio de Sesión — EcoTech Solutions")
    print("/" * 45)

    for intento in range(1, 4):
        usuario = input("  Usuario   : ").strip()
        # getpass oculta la contraseña mientras se escribe (dato sensible)
        print(" ---(shhh pon contraseña oculta)---")
        contrasena = getpass.getpass("  Contraseña: ")

        # Paso 2: validar que los campos no estén vacíos
        if not usuario or not contrasena:
            print("  Error: los campos no pueden estar vacíos.\n")
            continue

        if verificar_credenciales(usuario, contrasena):
            print("\n" + "/" * 50)
            print(f"    Bienvenido, {usuario}.")
            print("/" * 50)
            return True

        restantes = 3 - intento
        if restantes > 0:
            print(f"  Credenciales incorrectas. Intentos restantes: {restantes}\n")

    return False

#--apis

PAISES = {
    "chile": "CL",
    "argentina": "AR",
    "peru": "PE",
    "colombia": "CO",
    "brasil": "BR",
    "mexico": "MX",
    "españa": "ES",
    "estados unidos": "US",
    "uruguay": "UY",
    "paraguay": "PY",
    "bolivia": "BO",
    "ecuador": "EC",
    "venezuela": "VE",
}
def seleccionar_pais() -> tuple[str, str]:
    """
    El usuario escribe parte del nombre de un país.
    Si hay varias coincidencias, se le pide que elija.
    Retorna (nombre_pais, codigo_pais).
    """
    separador("Lista de paises Disponibles")
    for nombre, codigo in PAISES.items():
        print(f"  {nombre.title()}, Que escribir: ({codigo})")

    print("\n  (lee la lista de arriba) \n")
    texto = input(" Seleciona País (o parte del nombre): ").strip().lower()

    if not texto:
        raise ValueError("Debe ingresar un país.")

    coincidencias = [p for p in PAISES if texto in p]

    if not coincidencias:
        raise ValueError(f"No se encontró ningún país con '{texto}'.")

    if len(coincidencias) == 1:
        pais = coincidencias[0]
        print(f"  País seleccionado: {pais.title()}")
        return pais, PAISES[pais]

    # Varias coincidencias: mostrar lista para elegir
    print("  Se encontraron varias coincidencias:")
    for i, p in enumerate(coincidencias, 1):
        print(f"    {i}. {p.title()}")

    while True:
        try:
            idx = int(input("  Elija el número: ").strip()) - 1
            if 0 <= idx < len(coincidencias):
                pais = coincidencias[idx]
                return pais, PAISES[pais]
            print("  Número fuera de rango.")
        except ValueError:
            print("  Ingrese un número válido.")


def consultar_clima(ciudad: str, codigo_pais: str) -> dict:
    """
    Consulta el clima actual de una ciudad usando WeatherAPI.
    Retorna temperatura, humedad y estado del tiempo.
    """
    # Paso 2: validar que la ciudad no esté vacía
    if not ciudad:
        raise ValueError("Debe ingresar el nombre de la ciudad.")
    
    query = f"{ciudad},{codigo_pais}"
    url = "http://api.weatherapi.com/v1/current.json"
    params = {
        "key": WEATHER_API_KEY,
        "q": query,
        "lang": "es",
    }

    # Paso 3: manejo de errores HTTP
    respuesta = requests.get(url, params=params, timeout=10)

    if respuesta.status_code == 400:
        raise ValueError("Ciudad no encontrada. Verifique el nombre ingresado.")
    if respuesta.status_code == 401:
        raise PermissionError("API key inválida. Revise el archivo .env.")

    respuesta.raise_for_status()

    datos = respuesta.json()
    return {
        "ciudad": datos["location"]["name"],
        "pais": datos["location"]["country"],
        "temperatura_c": datos["current"]["temp_c"],
        "sensacion_c": datos["current"]["feelslike_c"],
        "humedad": datos["current"]["humidity"],
        "estado": datos["current"]["condition"]["text"],
    }


def consultar_tipo_cambio(moneda_base: str) -> dict:
    """
    Consulta tipo de cambio desde open.er-api.com (gratuita, sin key).
    Retorna tasas respecto a las principales monedas.
    """
    # Paso 2: validar que la moneda sea reconocida
    moneda_base = moneda_base.upper().strip()
    if moneda_base not in MONEDAS_VALIDAS:
        raise ValueError(
            f"Moneda '{moneda_base}' no soportada. "
            f"Válidas: {', '.join(MONEDAS_VALIDAS)}"
        )

    url = f"https://open.er-api.com/v6/latest/{moneda_base}"

    # Paso 3: manejo de errores HTTP
    respuesta = requests.get(url, timeout=10)

    if respuesta.status_code == 404:
        raise ValueError("Moneda no encontrada en el servicio de cambio.")

    respuesta.raise_for_status()

    datos = respuesta.json()
    tasas_filtradas = {
        m: datos["rates"][m]
        for m in MONEDAS_VALIDAS
        if m in datos["rates"] and m != moneda_base
    }
    return {
        "base": datos["base_code"],
        "fecha_actualizacion": datos["time_last_update_utc"],
        "tasas": tasas_filtradas,
    }

#Menu Funcionalidades

#esto lo hizo la ia pero en parte yo tambien

def menu_clima():
    separador("Selecciona Ciudad y Pais")
    pais_nombre, codigo_pais = seleccionar_pais()
    ciudad = input("  Ciudad: ").strip()
    datos = consultar_clima(ciudad, codigo_pais)

    print(f"\n  Ciudad     : {datos['ciudad']}, {datos['pais']}")
    print(f"  Estado     : {datos['estado']}")
    print(f"  Temperatura: {datos['temperatura_c']}°C  (sensación {datos['sensacion_c']}°C)")
    print(f"  Humedad    : {datos['humedad']}%")

    # Recomendación operativa para EcoTech
    estado_lower = datos["estado"].lower()
    if datos["temperatura_c"] > 35:
        print("\n  AVISO: Temperatura extrema. Evitar trabajo al aire libre.")
    elif "lluvia" in estado_lower or "tormenta" in estado_lower:
        print("\n  AVISO: Condición adversa. Reprogramar actividades externas.")
    else:
        print("\n  Condiciones climáticas aptas para actividades externas.")

#--esto lo hizo la ia

def menu_tipo_cambio():
    separador("Tipo de Cambio y Calculador de Salario")
    print(f"  Monedas disponibles: {', '.join(MONEDAS_VALIDAS)}")
    moneda = input("  Moneda base (ej: CLP): ").strip()
    datos = consultar_tipo_cambio(moneda)

    print(f"\n  Base              : {datos['base']}")
    print(f"  Última actualiz.  : {datos['fecha_actualizacion']}")
    print("\n  Tasas de cambio:")
    for moneda_dest, tasa in datos["tasas"].items():
        print(f"    1 {datos['base']} = {tasa:>12.4f} {moneda_dest}")

    # Calculador de salario para pagos internacionales
    print("\n  ── Calculador de salario ──")
    try:
        monto = float(input(f"  Ingrese monto en {datos['base']}: ").strip())
        moneda_dest = input("  Convertir a moneda: ").strip().upper()
        if moneda_dest not in datos["tasas"]:
            print(f"  Moneda '{moneda_dest}' no disponible en las tasas.")
        else:
            resultado = monto * datos["tasas"][moneda_dest]
            print(f"\n  {monto:,.2f} {datos['base']} = {resultado:,.2f} {moneda_dest}")
    except ValueError:
        print("  Monto inválido.")


#----Menu main:

#--parte ia y yo

def main():
    print("\n" + "=" * 45)
    print("  EcoTech Solutions — Servicios Externos")
    print("=" * 45)

    inicializar_usuarios()

    # Paso 2: solo usuarios autenticados acceden al sistema
    if not login():
        print("\n  Acceso denegado. Demasiados intentos fallidos.")
        return

    while True:
        print("\n  1. Consultar clima de una ciudad")
        print("  2. Consultar tipo de cambio y calcular salario")
        print("  0. Salir")

        opcion = input("\n  Opción: ").strip()

        # Paso 3: manejo de errores en consumo de APIs
        try:
            if opcion == "1":
                menu_clima()
            elif opcion == "2":
                menu_tipo_cambio()
            elif opcion == "0":
                print("\n  Hasta luego.")
                break
            else:
                print("  Opción inválida. Ingrese 0, 1 o 2.")

        except requests.exceptions.ConnectionError:
            print("  [ERROR] Sin conexión a internet. Verifique su red.")
        except requests.exceptions.Timeout:
            print("  [ERROR] El servicio tardó demasiado. Intente nuevamente.")
        except requests.exceptions.HTTPError as e:
            print(f"  [ERROR] Servicio no disponible (código {e.response.status_code}).")
        except (ValueError, PermissionError) as e:
            print(f"  [ERROR] {e}")
        except Exception:
            # Sin exponer detalles internos en producción
            print("  [ERROR INESPERADO] Contacte al administrador del sistema.")


if __name__ == "__main__":
    main()
