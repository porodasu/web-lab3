
import os
import random
import base64

from io import BytesIO
from flask import Flask, render_template, request, session
from PIL import Image, ImageEnhance
from matplotlib.figure import Figure

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(32)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024


# Изменение яркости изображения
def change_brightness(image, factor):
    return ImageEnhance.Brightness(image).enhance(factor)


# Преобразование изображения для отображения в HTML
def image_to_base64(image):
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("utf-8")


# Построение графика распределения цветов
def create_histogram(image):
    fig = Figure(figsize=(6, 3))
    ax = fig.subplots()

    channels = image.convert("RGB").split()
    colors = ["red", "green", "blue"]
    labels = ["Red", "Green", "Blue"]

    for channel, color, label in zip(channels, colors, labels):
        ax.plot(
            range(256),
            channel.histogram(),
            color=color,
            label=label
        )

    ax.set_xlabel("Интенсивность цвета")
    ax.set_ylabel("Количество пикселей")
    ax.set_title("Распределение RGB")
    ax.set_xlim(0, 255)
    ax.legend()
    ax.grid(alpha=0.3)

    fig.tight_layout()

    buffer = BytesIO()
    fig.savefig(buffer, format="png")

    return base64.b64encode(buffer.getvalue()).decode("utf-8")


# Создание CAPTCHA
def create_captcha():
    a = random.randint(1, 9)
    b = random.randint(1, 9)

    session["captcha_answer"] = a + b

    return f"{a} + {b}"


@app.route("/", methods=["GET", "POST"])
def index():
    result = {}
    error = None

    if request.method == "POST":
        try:
            answer = request.form.get("captcha", "")
            expected = session.pop("captcha_answer", None)

            if expected is None or answer != str(expected):
                raise ValueError("Неверный ответ CAPTCHA")

            factor = float(request.form["brightness"])

            if not 0 <= factor <= 2:
                raise ValueError("Яркость должна быть от 0 до 2")

            file = request.files.get("image")

            if not file or not file.filename:
                raise ValueError("Выберите изображение")

            # Загрузка исходного изображения
            with Image.open(file.stream) as image:
                if image.width * image.height > 10_000_000:
                    raise ValueError("Слишком большое изображение")

                original = image.convert("RGB")

            # Изменение яркости
            modified = change_brightness(original, factor)

            # Подготовка результатов
            result = {
                "original": image_to_base64(original),
                "modified": image_to_base64(modified),
                "original_hist": create_histogram(original),
                "modified_hist": create_histogram(modified),
                "factor": factor
            }

        except (ValueError, OSError) as exc:
            error = str(exc)

    return render_template(
        "index.html",
        captcha=create_captcha(),
        result=result,
        error=error
    )


if __name__ == "__main__":
    app.run(debug=True)
