import base64
import pytest

from PIL import Image
from io import BytesIO
from werkzeug.datastructures import MultiDict
from app import app, change_brightness, create_rgb_images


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


# Проверка основного и дополнительного заданий вместе

def test_rgb_images():
    original = Image.new("RGB", (2, 2), (100, 150, 200))

    form = MultiDict([
        ("n", "2"),
        ("r", "255"), ("g", "0"), ("b", "0"),
        ("r", "0"), ("g", "255"), ("b", "0")
    ])

    results = create_rgb_images(original, form)

    assert len(results) == 2

    expected = [(100, 0, 0), (0, 150, 0)]

    for result, color in zip(results, expected):
        data = base64.b64decode(result["image"])

        with Image.open(BytesIO(data)) as image:
            assert image.size == original.size
            assert image.getpixel((0, 0)) == color

    assert original.getpixel((0, 0)) == (100, 150, 200)


def test_rgb_zero():
    original = Image.new("RGB", (2, 2))
    form = MultiDict({"n": "0"})

    assert create_rgb_images(original, form) == []


def test_rgb_invalid_value():
    original = Image.new("RGB", (2, 2))

    form = MultiDict({
        "n": "1",
        "r": "256",
        "g": "0",
        "b": "0"
    })

    with pytest.raises(ValueError):
        create_rgb_images(original, form)


def test_rgb_invalid_count():
    original = Image.new("RGB", (2, 2))
    form = MultiDict({"n": "11"})

    with pytest.raises(ValueError):
        create_rgb_images(original, form)


def test_rgb_missing_fields():
    original = Image.new("RGB", (2, 2))
    form = MultiDict({"n": "2"})

    with pytest.raises(ValueError):
        create_rgb_images(original, form)