from io import BytesIO

from PIL import Image


def png(size=(1000, 500)):
    buffer = BytesIO()
    Image.new("RGB", size, "blue").save(buffer, "PNG")
    return buffer.getvalue()


def upload(client, data, name="foto.png", mime="image/png"):
    return client.put("/api/profile/avatar", files={"file": (name, data, mime)})


def test_avatar_resized_to_webp(auth_client):
    assert upload(auth_client, png()).status_code == 204
    response = auth_client.get("/api/profile/avatar")
    assert response.headers["content-type"] == "image/webp"
    assert Image.open(BytesIO(response.content)).size == (512, 256)
    assert auth_client.get("/api/auth/me").json()["has_avatar"] is True


def test_avatar_removed(auth_client):
    upload(auth_client, png())
    assert auth_client.delete("/api/profile/avatar").status_code == 204
    assert auth_client.get("/api/profile/avatar").status_code == 404


def test_svg_and_fake_png_rejected(auth_client):
    assert upload(auth_client, b"<svg xmlns='http://www.w3.org/2000/svg'/>", "a.svg", "image/svg+xml").status_code == 422
    assert upload(auth_client, b"isto nao e uma imagem").status_code == 422


def test_truncated_image_rejected(auth_client):
    assert upload(auth_client, png()[:200]).status_code == 422


def test_over_2mb_rejected(auth_client):
    assert upload(auth_client, b"x" * (2 * 1024 * 1024 + 1)).status_code == 413


def test_too_many_pixels_rejected(auth_client):
    assert upload(auth_client, png((5001, 5001))).status_code == 422


def test_theme_persists(auth_client):
    assert auth_client.patch("/api/profile", json={"theme": "light"}).json()["theme"] == "light"
    assert auth_client.get("/api/auth/me").json()["theme"] == "light"
    assert auth_client.patch("/api/profile", json={"theme": "blue"}).status_code == 422


def test_opening_balance_can_be_negative(auth_client):
    response = auth_client.patch("/api/profile", json={"opening_balance_cents": -1500})
    assert response.json()["opening_balance_cents"] == -1500


def test_null_fields_rejected(auth_client):
    assert auth_client.patch("/api/profile", json={"display_name": None}).status_code == 422
