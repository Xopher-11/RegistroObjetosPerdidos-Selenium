from uuid import uuid4

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


def registrar_reporte(driver, base_url):
    nombre = "Objeto Selenium " + uuid4().hex[:6]

    driver.get(base_url + "/Reportes/Create")

    formulario = driver.find_element(
        By.ID, "NombreObjeto"
    ).find_element(By.XPATH, "ancestor::form")

    driver.find_element(By.ID, "NombreObjeto").send_keys(nombre)
    driver.find_element(By.ID, "Descripcion").send_keys(
        "Objeto creado mediante prueba automatizada"
    )
    Select(driver.find_element(By.ID, "Tipo")).select_by_value("Perdido")
    driver.find_element(By.ID, "Ubicacion").send_keys("Biblioteca")

    formulario.find_element(
        By.CSS_SELECTOR, "button[type='submit']"
    ).click()

    WebDriverWait(driver, 10).until(
        EC.text_to_be_present_in_element(
            (By.TAG_NAME, "body"), nombre
        )
    )

    return nombre


def abrir_opcion_reporte(driver, nombre, opcion):
    tarjeta = driver.find_element(
        By.XPATH,
        f"//div[contains(@class,'report-card')][.//h5[normalize-space()='{nombre}']]"
    )

    enlace = tarjeta.find_element(
        By.XPATH,
        f".//a[contains(@class,'dropdown-item') and normalize-space()='{opcion}']"
    )

    url = enlace.get_attribute("href")

    assert url is not None

    driver.get(url)


def test_registrar_objeto_correctamente(iniciar_sesion, base_url):
    driver = iniciar_sesion

    nombre = registrar_reporte(driver, base_url)

    assert nombre in driver.find_element(By.TAG_NAME, "body").text


def test_registrar_objeto_con_campos_vacios(iniciar_sesion, base_url):
    driver = iniciar_sesion
    driver.get(base_url + "/Reportes/Create")

    campo = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, "NombreObjeto"))
    )

    assert campo.get_attribute("data-val-required") is not None

    formulario = campo.find_element(By.XPATH, "ancestor::form")

    formulario.find_element(
        By.CSS_SELECTOR, "button[type='submit']"
    ).click()

    WebDriverWait(driver, 10).until(
        lambda navegador: navegador.execute_script(
            "return document.getElementById('NombreObjeto') !== null"
        )
    )

    assert "/Reportes/Create" in driver.current_url


def test_consultar_reportes(iniciar_sesion, base_url):
    driver = iniciar_sesion
    driver.get(base_url + "/Reportes")

    WebDriverWait(driver, 10).until(
        EC.title_contains("Reportes")
    )

    contenido = driver.find_element(By.TAG_NAME, "body").text

    assert "Objetos perdidos y encontrados" in contenido
    assert "Registrar objeto" in contenido


def test_editar_reporte(iniciar_sesion, base_url):
    driver = iniciar_sesion
    nombre = registrar_reporte(driver, base_url)

    abrir_opcion_reporte(driver, nombre, "Editar")

    campo = driver.find_element(By.ID, "NombreObjeto")
    campo.clear()
    campo.send_keys(nombre + " Editado")

    formulario = campo.find_element(By.XPATH, "ancestor::form")
    formulario.find_element(
        By.CSS_SELECTOR, "button[type='submit']"
    ).click()

    WebDriverWait(driver, 10).until(
        lambda navegador: nombre + " Editado" in
        navegador.find_element(By.TAG_NAME, "body").text
    )

    assert nombre + " Editado" in driver.find_element(
        By.TAG_NAME, "body"
    ).text


def test_actualizar_estado_reporte(iniciar_sesion, base_url):
    driver = iniciar_sesion
    nombre = registrar_reporte(driver, base_url)

    abrir_opcion_reporte(driver, nombre, "Cambiar estado")

    Select(driver.find_element(By.ID, "Estado")).select_by_value(
        "Reclamado"
    )

    formulario = driver.find_element(
        By.ID, "Estado"
    ).find_element(By.XPATH, "ancestor::form")

    formulario.find_element(
        By.CSS_SELECTOR, "button[type='submit']"
    ).click()

    WebDriverWait(driver, 10).until(
        lambda navegador: any(
            "Reclamado" in tarjeta.text
            for tarjeta in navegador.find_elements(
                By.CLASS_NAME, "report-card"
            )
            if nombre in tarjeta.text
        )
    )

    assert "Reclamado" in driver.find_element(
        By.TAG_NAME, "body"
    ).text


def test_eliminar_reporte(iniciar_sesion, base_url):
    driver = iniciar_sesion
    nombre = registrar_reporte(driver, base_url)

    abrir_opcion_reporte(driver, nombre, "Eliminar")

    formulario = driver.find_element(By.TAG_NAME, "form")
    formulario.find_element(
        By.CSS_SELECTOR, "button[type='submit']"
    ).click()

    WebDriverWait(driver, 10).until(
        lambda navegador: len([
            tarjeta for tarjeta in navegador.find_elements(
                By.CLASS_NAME, "report-card"
            )
            if nombre in tarjeta.text
        ]) == 0
    )

    assert nombre not in driver.find_element(
        By.TAG_NAME, "body"
    ).text

def test_registrar_objeto_en_limites_de_longitud(iniciar_sesion, base_url):
    driver = iniciar_sesion

    # Comprueba los máximos permitidos por el modelo.
    nombre_maximo = "N" * 100
    descripcion_maxima = "D" * 500
    ubicacion_maxima = "U" * 100

    driver.get(base_url + "/Reportes/Create")

    driver.find_element(By.ID, "NombreObjeto").send_keys(nombre_maximo)
    driver.find_element(By.ID, "Descripcion").send_keys(descripcion_maxima)
    Select(driver.find_element(By.ID, "Tipo")).select_by_value("Perdido")
    driver.find_element(By.ID, "Ubicacion").send_keys(ubicacion_maxima)

    formulario = driver.find_element(
        By.ID, "NombreObjeto"
    ).find_element(By.XPATH, "ancestor::form")

    formulario.find_element(
        By.CSS_SELECTOR, "button[type='submit']"
    ).click()

    WebDriverWait(driver, 10).until(
        EC.text_to_be_present_in_element(
            (By.TAG_NAME, "body"), nombre_maximo
        )
    )

    # Comprueba que el servidor rechace un nombre de 101 caracteres.
    driver.get(base_url + "/Reportes/Create")

    campo = driver.find_element(By.ID, "NombreObjeto")
    nombre_excedido = "X" * 101

    driver.execute_script(
        "arguments[0].value = arguments[1];",
        campo,
        nombre_excedido
    )

    formulario = campo.find_element(By.XPATH, "ancestor::form")

    campo_anterior = campo

    driver.find_element(By.ID, "Descripcion").send_keys("D" * 500)
    Select(driver.find_element(By.ID, "Tipo")).select_by_value("Perdido")
    driver.find_element(By.ID, "Ubicacion").send_keys("U" * 100)

    # Envía el formulario para que se compruebe también en el servidor.
    driver.execute_script("arguments[0].submit();", formulario)

    WebDriverWait(driver, 10).until(
        EC.staleness_of(campo_anterior)
    )

    campo_nuevo = driver.find_element(By.ID, "NombreObjeto")

    assert len(campo_nuevo.get_attribute("value")) == 101
    assert "/Reportes/Create" in driver.current_url


def test_consultar_reportes_sin_iniciar_sesion(driver, base_url):
    driver.get(base_url + "/Reportes")

    WebDriverWait(driver, 10).until(
        lambda navegador: "/Login/Index" in navegador.current_url
    )

    assert driver.find_element(By.ID, "username").is_displayed()


def test_editar_reporte_con_campos_vacios(iniciar_sesion, base_url):
    driver = iniciar_sesion
    nombre = registrar_reporte(driver, base_url)

    abrir_opcion_reporte(driver, nombre, "Editar")

    campo = driver.find_element(By.ID, "NombreObjeto")
    campo.clear()

    formulario = campo.find_element(By.XPATH, "ancestor::form")
    campo_anterior = campo

    # Envía el formulario para comprobar la validación del servidor.
    driver.execute_script("arguments[0].submit();", formulario)

    WebDriverWait(driver, 10).until(
        EC.staleness_of(campo_anterior)
    )

    campo_nuevo = driver.find_element(By.ID, "NombreObjeto")

    assert campo_nuevo.get_attribute("value") == ""
    assert "/Reportes/Edit/" in driver.current_url


def test_editar_reporte_en_limite_maximo(iniciar_sesion, base_url):
    driver = iniciar_sesion
    nombre = registrar_reporte(driver, base_url)

    abrir_opcion_reporte(driver, nombre, "Editar")

    nombre_maximo = "E" * 100
    descripcion_maxima = "D" * 500
    ubicacion_maxima = "U" * 100

    campo = driver.find_element(By.ID, "NombreObjeto")
    campo.clear()
    campo.send_keys(nombre_maximo)

    campo = driver.find_element(By.ID, "Descripcion")
    campo.clear()
    campo.send_keys(descripcion_maxima)

    Select(driver.find_element(By.ID, "Tipo")).select_by_value("Perdido")

    campo = driver.find_element(By.ID, "Ubicacion")
    campo.clear()
    campo.send_keys(ubicacion_maxima)

    formulario = driver.find_element(
        By.ID, "NombreObjeto"
    ).find_element(By.XPATH, "ancestor::form")

    formulario.find_element(
        By.CSS_SELECTOR, "button[type='submit']"
    ).click()

    WebDriverWait(driver, 10).until(
        EC.text_to_be_present_in_element(
            (By.TAG_NAME, "body"), nombre_maximo
        )
    )

    assert nombre_maximo in driver.find_element(
        By.TAG_NAME, "body"
    ).text


def test_eliminar_reporte_con_identificadores_fuera_de_rango(
    iniciar_sesion, base_url
):
    driver = iniciar_sesion

    # Comprueba los extremos de un identificador entero positivo.
    for identificador in (0, 2147483647):
        driver.get(
            base_url + f"/Reportes/Delete/{identificador}"
        )

        WebDriverWait(driver, 10).until(
            lambda navegador: navegador.execute_script(
                "return document.readyState"
            ) == "complete"
        )

        # No debe mostrarse el formulario de confirmación.
        assert not driver.find_elements(
            By.CSS_SELECTOR, "form input[name='Id']"
        )