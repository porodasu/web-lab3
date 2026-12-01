
from PIL import Image
from app import app, change_brightness


# Проверка доступности главной страницы
def test_index():
    with app.test_client() as client:
        response = client.get("/")
        assert response.status_code == 200


# Проверка уменьшения яркости
def test_brightness_decrease():
    image = Image.new("RGB", (10, 10), (100, 100, 100))

    result = change_brightness(image, 0.5)

    assert result.getpixel((0, 0)) == (50, 50, 50)


# Проверка сохранения яркости
def test_brightness_same():
    image = Image.new("RGB", (10, 10), (100, 100, 100))

    result = change_brightness(image, 1.0)

    assert result.getpixel((0, 0)) == (100, 100, 100)


# Проверка увеличения яркости
def test_brightness_increase():
    image = Image.new("RGB", (10, 10), (100, 100, 100))

    result = change_brightness(image, 1.5)

    assert result.getpixel((0, 0)) == (150, 150, 150)


# Проверка ограничения интенсивности
def test_brightness_limit():
    image = Image.new("RGB", (10, 10), (200, 200, 200))

    result = change_brightness(image, 2.0)

    assert result.getpixel((0, 0)) == (255, 255, 255)


# Проверка неверной CAPTCHA
def test_wrong_captcha():
    with app.test_client() as client:
        client.get("/")

        response = client.post("/", data={
            "captcha": "-1",
            "brightness": "1.5"
        })

        assert "Неверный ответ CAPTCHA" in response.get_data(as_text=True)
