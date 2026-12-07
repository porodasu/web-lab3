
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


def change_rgb(image, rgb):
    r, g, b = image.convert("RGB").split()

    r = r.point(lambda x: int(x * rgb[0] / 255))
    g = g.point(lambda x: int(x * rgb[1] / 255))
    b = b.point(lambda x: int(x * rgb[2] / 255))

    return Image.merge("RGB", (r, g, b))


# Создание дополнительных изображений с заданными RGB
MAX_RGB_IMAGES = 10


def create_rgb_images(original, form):
    n = int(form.get("n", "0"))
    if not 0 <= n <= MAX_RGB_IMAGES:
        raise ValueError(f"Количество изображений должно быть от 0 до {MAX_RGB_IMAGES}")

    reds = form.getlist("r")
    greens = form.getlist("g")
    blues = form.getlist("b")

    if not len(reds) == len(greens) == len(blues) == n:
        raise ValueError("Введите RGB для каждого изображения")

    images = []
    for r, g, b in zip(reds, greens, blues):
        rgb = (int(r), int(g), int(b))
        if not all(0 <= value <= 255 for value in rgb):
            raise ValueError("Значения RGB должны быть от 0 до 255")

        # Изменяем интенсивность RGB-каналов исходного изображения.
        with change_rgb(original, rgb) as image:
            images.append({"rgb": rgb, "image": image_to_base64(image)})

    return images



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
    rgb_images = []
    rgb_error = None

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
        else:
            # Дополнительное задание не изменяет основной результат.
            try:
                rgb_images = create_rgb_images(original, request.form)
            except (ValueError, OSError) as exc:
                rgb_error = str(exc)

    return render_template(
        "index.html",
        captcha=create_captcha(),
        result=result,
        error=error,
        rgb_images=rgb_images,
        rgb_error=rgb_error,
        max_rgb_images=MAX_RGB_IMAGES
    )


if __name__ == "__main__":
    app.run(debug=True)
