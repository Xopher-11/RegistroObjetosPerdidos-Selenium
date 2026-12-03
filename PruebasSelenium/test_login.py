from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


def test_login_correcto(driver, base_url, credenciales):
    driver.get(base_url + "/Login/Index")

    driver.find_element(By.ID, "username").send_keys(credenciales["usuario"])
    driver.find_element(By.ID, "password").send_keys(credenciales["contrasena"])
    driver.find_element(By.ID, "btnLogin").click()

    WebDriverWait(driver, 10).until(
        lambda navegador: "Reportes" in navegador.title
    )

    assert "Reportes" in driver.title
    assert "Registrar objeto" in driver.find_element(
        By.TAG_NAME, "body"
    ).text


def test_login_incorrecto(driver, base_url):
    driver.get(base_url + "/Login/Index")

    driver.find_element(By.ID, "username").send_keys("usuario_incorrecto")
    driver.find_element(By.ID, "password").send_keys("clave_incorrecta")
    driver.find_element(By.ID, "btnLogin").click()

    mensaje = WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located(
            (By.CLASS_NAME, "alert-danger")
        )
    )

    assert mensaje.is_displayed()
    assert driver.current_url.endswith("/Login")


def test_login_campos_vacios(driver, base_url):
    driver.get(base_url + "/Login/Index")

    boton = driver.find_element(By.ID, "btnLogin")
    boton.click()

    usuario = driver.find_element(By.ID, "username")
    contrasena = driver.find_element(By.ID, "password")

    assert usuario.get_attribute("required") is not None
    assert contrasena.get_attribute("required") is not None
    assert "/Login/Index" in driver.current_url