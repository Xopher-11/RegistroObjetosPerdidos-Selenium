
import os
import platform
import re
import sys
import base64
from datetime import datetime
from html import escape
from pathlib import Path
import pytest
import pytest_html
import selenium
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

BASE_URL = "https://localhost:7114"

CARPETA = Path(__file__).parent
EVIDENCIAS = CARPETA / "evidencias"
CHROMEDRIVER = CARPETA / "chromedriver.exe"

# Nombre y descripción de cada escenario de prueba.
DETALLES_PRUEBAS = {
    "test_login_correcto": (
        "Inicio de sesión correcto",
        "Comprueba que el usuario pueda acceder al sistema "
        "utilizando credenciales válidas."
    ),
    "test_login_incorrecto": (
        "Inicio de sesión con datos incorrectos",
        "Verifica que el sistema rechace las credenciales "
        "que no son válidas."
    ),
    "test_login_campos_vacios": (
        "Inicio de sesión con campos vacíos",
        "Comprueba que se soliciten los datos obligatorios "
        "antes de permitir el acceso."
    ),
    "test_registrar_objeto_correctamente": (
        "Registro de objeto",
        "Verifica que se pueda registrar un objeto "
        "cuando se proporcionan todos los datos correctos."
    ),
    "test_registrar_objeto_con_campos_vacios": (
        "Registro con campos vacíos",
        "Comprueba que el sistema valide los campos "
        "obligatorios al registrar un objeto."
    ),
    "test_consultar_reportes": (
        "Consulta de reportes",
        "Verifica que el usuario pueda visualizar "
        "los reportes registrados en el sistema."
    ),
    "test_editar_reporte": (
        "Edición de reporte",
        "Comprueba que sea posible modificar "
        "la información de un reporte existente."
    ),
    "test_actualizar_estado_reporte": (
        "Actualización del estado",
        "Verifica que el estado de un reporte "
        "pueda ser actualizado correctamente."
    ),
    "test_eliminar_reporte": (
        "Eliminación de reporte",
        "Comprueba que un reporte pueda eliminarse "
        "del sistema correctamente."
    ),
    "test_registrar_objeto_en_limites_de_longitud": (
        "Registro con valores límite",
        "Verifica el comportamiento del formulario "
        "al utilizar valores cercanos a los límites permitidos."
    ),
    "test_consultar_reportes_sin_iniciar_sesion": (
        "Consulta sin iniciar sesión",
        "Comprueba que una persona sin autenticar "
        "no pueda acceder a los reportes."
    ),
    "test_editar_reporte_con_campos_vacios": (
        "Edición con campos vacíos",
        "Verifica que el sistema valide los campos "
        "obligatorios al modificar un reporte."
    ),
    "test_editar_reporte_en_limite_maximo": (
        "Edición con longitud máxima",
        "Comprueba que se puedan utilizar valores "
        "que respeten la longitud máxima permitida."
    ),
    "test_eliminar_reporte_con_identificadores_fuera_de_rango": (
        "Eliminación con identificadores no válidos",
        "Verifica el comportamiento del sistema "
        "cuando se intenta utilizar un identificador inexistente."
    )
}

@pytest.fixture
def driver(request):
    EVIDENCIAS.mkdir(parents=True, exist_ok=True)

    opciones = webdriver.ChromeOptions()
    opciones.accept_insecure_certs = True

    servicio = Service(executable_path=str(CHROMEDRIVER))

    navegador = webdriver.Chrome(
        service=servicio,
        options=opciones
    )

    navegador.maximize_window()

    # Guardamos el navegador para tomar la captura
    # cuando termine el escenario de prueba.
    request.node._navegador_selenium = navegador

    nombre_navegador = navegador.capabilities.get(
        "browserName", "Navegador"
    ).capitalize()

    version_navegador = navegador.capabilities.get(
        "browserVersion", "No disponible"
    )

    request.node._info_navegador = (
        f"{nombre_navegador} {version_navegador}"
    )

    try:
        yield navegador
    finally:
        navegador.quit()

@pytest.fixture
def base_url():
    return BASE_URL

@pytest.fixture
def credenciales():
    return {
        "usuario": os.environ.get("TEST_USERNAME", ""),
        "contrasena": os.environ.get("TEST_PASSWORD", "")
    }

@pytest.fixture
def iniciar_sesion(driver, base_url, credenciales):
    driver.get(base_url + "/Login/Index")

    driver.find_element(By.ID, "username").send_keys(
        credenciales["usuario"]
    )

    driver.find_element(By.ID, "password").send_keys(
        credenciales["contrasena"]
    )

    driver.find_element(By.ID, "btnLogin").click()

    WebDriverWait(driver, 10).until(
        lambda navegador: "Reportes" in navegador.title
    )

    driver.get(base_url + "/Reportes")

    return driver

# Captura automáticamente la pantalla cuando termina cada prueba.
@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    resultado = yield
    reporte = resultado.get_result()

    setattr(item, f"_reporte_{reporte.when}", reporte)

    if reporte.when != "call":
        return

    navegador = getattr(
        item, "_navegador_selenium", None
    )

    if navegador is None:
        return

    try:
        imagen = navegador.get_screenshot_as_png()

        nombre_archivo = re.sub(
            r"[^A-Za-z0-9_.-]",
            "_",
            item.name
        ) + ".png"

        EVIDENCIAS.mkdir(parents=True, exist_ok=True)

        ruta_captura = EVIDENCIAS / nombre_archivo
        ruta_captura.write_bytes(imagen)

        # Guardamos la imagen en formato Base64
        # para incluirla directamente en el informe HTML.
        item._captura_base64 = base64.b64encode(
            imagen
        ).decode("ascii")

    except Exception as error:
        # Un error al generar una captura no debe
        # interrumpir la ejecución de las pruebas.
        item._error_captura = str(error)

def pytest_html_report_title(report):
    report.title = (
        "Informe de pruebas automatizadas - "
        "Registro de Objetos Perdidos"
    )

def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "selenium: pruebas automatizadas con Selenium"
    )

def pytest_html_results_summary(
    prefix, summary, postfix, session
):
    resultados = []

    # Recuperamos el resultado de cada escenario.
    for item in session.items:
        reporte_llamada = getattr(
            item, "_reporte_call", None
        )

        reporte_inicio = getattr(
            item, "_reporte_setup", None
        )

        reporte_final = getattr(
            item, "_reporte_teardown", None
        )

        posibles_reportes = [
            reporte_inicio,
            reporte_llamada,
            reporte_final
        ]

        # Una falla en cualquier fase cuenta como fallo.
        reporte = next(
            (
                r for r in posibles_reportes
                if r is not None and r.failed
            ),
            None
        )

        if reporte is None:
            reporte = (
                reporte_llamada
                or reporte_inicio
                or reporte_final
            )

        if reporte is not None:
            resultados.append((item, reporte))

    # Contabilizamos los resultados.
    aprobadas = sum(
        1 for _, r in resultados if r.outcome == "passed"
    )

    fallidas = sum(
        1 for _, r in resultados if r.outcome == "failed"
    )

    omitidas = sum(
        1 for _, r in resultados if r.outcome == "skipped"
    )

    total = len(resultados)

    # Obtenemos la información del navegador.
    navegadores = sorted({
        getattr(item, "_info_navegador", "")
        for item in session.items
        if getattr(item, "_info_navegador", "")
    })

    navegador_info = (
        ", ".join(navegadores)
        if navegadores else "No disponible"
    )

    fecha = datetime.now().strftime(
        "%d/%m/%Y - %H:%M:%S"
    )

    sistema = platform.system()

    version_python = sys.version.split()[0]

    # Creamos los paneles individuales de las pruebas.
    tarjetas = []

    for numero, (item, reporte) in enumerate(
        resultados, start=1
    ):
        titulo, descripcion = DETALLES_PRUEBAS.get(
            item.name,
            (
                item.name,
                "Escenario de prueba automatizado."
            )
        )

        estados = {
            "passed": ("Aprobada", "aprobada"),
            "failed": ("Fallida", "fallida"),
            "skipped": ("Omitida", "omitida")
        }

        texto_estado, clase_estado = estados.get(
            reporte.outcome,
            ("No ejecutada", "no-ejecutada")
        )

        duracion = f"{reporte.duration:.2f} segundos"

        captura = getattr(
            item, "_captura_base64", None
        )

        if captura:
            evidencia = f"""
                <img
                    class="captura-prueba"
                    src="data:image/png;base64,{captura}"
                    alt="Captura del escenario {numero}"
                >
            """
        else:
            evidencia = """
                <div class="captura-no-disponible">
                    No se pudo generar la captura de este escenario.
                </div>
            """

        tarjetas.append(f"""
            <article class="tarjeta-prueba">

                <div class="tarjeta-encabezado">

                    <div class="titulo-prueba">
                        <span class="numero-prueba">
                            Prueba {numero:02d}
                        </span>

                        <h3>{escape(titulo)}</h3>
                    </div>

                    <span class="estado {clase_estado}">
                        {texto_estado}
                    </span>

                </div>

                <p class="nombre-tecnico">
                    {escape(item.name)}
                </p>

                <p class="descripcion-prueba">
                    {escape(descripcion)}
                </p>

                <div class="duracion-prueba">
                    <strong>Duración:</strong>
                    {duracion}
                </div>

                <div class="titulo-captura">
                    Captura del escenario
                </div>

                <div class="contenedor-captura">
                    {evidencia}
                </div>

            </article>
        """)

    # Resumen descriptivo de la ejecución.
    resumen_texto = f"""
        Se ejecutaron <strong>{total}</strong> escenarios de prueba:
        <strong>{aprobadas} aprobados</strong>,
        <strong>{fallidas} fallidos</strong> y
        <strong>{omitidas} omitidos</strong>.

        Las pruebas abarcan el inicio de sesión y la gestión
        de reportes, incluyendo el registro, la consulta,
        la edición, la actualización de estados y la eliminación.
        También se verifican campos obligatorios y valores límite.
    """

    contenido = f"""
        <section class="panel-informacion">

            <h2>INFORME DE PRUEBAS AUTOMATIZADAS</h2>

            <p class="nombre-proyecto">
                Registro de Objetos Perdidos
            </p>

            <div class="datos-generales">

                <div class="dato">
                    <span class="dato-label">
                        Fecha de ejecución
                    </span>
                    <strong>{fecha}</strong>
                </div>

                <div class="dato">
                    <span class="dato-label">
                        Sistema operativo
                    </span>
                    <strong>{escape(sistema)}</strong>
                </div>

                <div class="dato">
                    <span class="dato-label">
                        Navegador
                    </span>
                    <strong>{escape(navegador_info)}</strong>
                </div>

                <div class="dato">
                    <span class="dato-label">
                        Lenguaje
                    </span>
                    <strong>Python {version_python}</strong>
                </div>

                <div class="dato">
                    <span class="dato-label">
                        Herramientas
                    </span>
                    <strong>
                        Selenium {selenium.__version__} ·
                        Pytest {pytest.__version__}
                    </strong>
                </div>

                <div class="dato">
                    <span class="dato-label">
                        Dirección de la aplicación
                    </span>
                    <strong>{escape(BASE_URL)}</strong>
                </div>

            </div>

        </section>

        <section class="seccion-resultados">

            <h2>Resultados y detalle de las pruebas</h2>

            <p class="resumen-texto">
                {resumen_texto}
            </p>

            <div class="pruebas-grid">
                {''.join(tarjetas)}
            </div>

        </section>
    """

    # Sustituimos el resumen predeterminado por nuestro diseño.
    prefix[:] = [contenido]
    summary[:] = []
    postfix[:] = []