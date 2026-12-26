"""Integration coverage for manager-app planet exports."""

import io
import math
import struct

from PIL import Image, ImageDraw

from app.factory import create_app


def _designed_planet_png() -> bytes:
    image = Image.new("RGB", (256, 256), "#4FC3F7")
    draw = ImageDraw.Draw(image)
    draw.line((55, 70, 205, 185), fill="#E53935", width=18)
    draw.ellipse((100, 90, 145, 135), outline="#FFFFFF", width=9)
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def _projector_snapshot_png(*, ringed: bool = False) -> bytes:
    """Distinctive stand-in for a PNG already rendered by the projector browser."""
    image = Image.new("RGBA", (700, 700), "#050818")
    draw = ImageDraw.Draw(image)
    if ringed:
        # Draw a broad unmistakable ring behind/in front of the body. The export
        # layer must preserve these projector pixels rather than reconstruct it.
        draw.ellipse((60, 205, 640, 495), outline="#F4C95D", width=26)
    draw.ellipse((180, 180, 520, 520), fill="#4FC3F7", outline="#9BE4FF", width=8)
    draw.line((220, 250, 470, 440), fill="#E53935", width=28)
    if ringed:
        draw.arc((60, 205, 640, 495), 0, 180, fill="#F4C95D", width=26)
    # Marker proves the exact WebGL image, not a visual approximation, was used.
    draw.rectangle((18, 18, 58, 58), fill="#00FF7F")
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def _upload_designed_planet(
    client,
    name="Mapped Planet",
    style="classic",
    ring_color="#F4C95D",
):
    response = client.post(
        "/api/upload",
        files={"file": ("planet.png", _designed_planet_png(), "image/png")},
        data={
            "name": name,
            "style": style,
            "body_color": "#4FC3F7",
            "ring_color": ring_color,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def _store_projector_snapshot(client, planet_id: str, *, ringed: bool = False) -> bytes:
    content = _projector_snapshot_png(ringed=ringed)
    response = client.put(
        f"/api/admin/planets/{planet_id}/rendered-preview.png",
        content=content,
        headers={"Content-Type": "image/png"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["source"] == "projector-webgl"
    return content


def test_server_preview_falls_back_until_projector_snapshot_arrives(client):
    planet = _upload_designed_planet(client)
    url = f"/api/admin/planets/{planet['planet_id']}/preview.png"

    fallback = client.get(url)

    assert fallback.status_code == 200
    assert fallback.headers["content-type"] == "image/png"
    assert fallback.headers["x-kids-galaxy-render-source"] == "fallback"
    assert fallback.content.startswith(b"\x89PNG\r\n\x1a\n")

    snapshot = _store_projector_snapshot(client, planet["planet_id"])
    authoritative = client.get(url)

    assert authoritative.status_code == 200
    assert authoritative.headers["x-kids-galaxy-render-source"] == "webgl"
    assert authoritative.content == snapshot


def test_print_upgrades_to_webgl_but_never_dead_ends(client, upload_planet):
    """
    Printing used to answer 409 until the projector browser published a WebGL
    frame for this exact planet. Three ordinary situations make that never
    happen: nobody has the projector page open, the planet sits past the
    twelfth in the projector's gallery while the manager lists thirty, or the
    parent prints in the second between upload and capture. A parent printing
    their child's planet must not be told "409" in any of them.
    """
    planet = upload_planet(name="Print Me")
    url = f"/api/admin/planets/{planet['planet_id']}/print.png"

    before = client.get(url)

    assert before.status_code == 200
    assert before.headers["content-type"] == "image/png"
    assert before.headers["x-kids-galaxy-render-source"] == "fallback"
    assert before.content.startswith(b"\x89PNG\r\n\x1a\n")
    assert len(before.content) > 1_000

    _store_projector_snapshot(client, planet["planet_id"])
    response = client.get(url)

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.headers["x-kids-galaxy-render-source"] == "webgl"
    assert response.content.startswith(b"\x89PNG\r\n\x1a\n")
    assert len(response.content) > 1_000
    # The authoritative render is a different picture, not the same fallback
    # relabelled - otherwise the header would be the only thing that changed.
    assert response.content != before.content


def test_fallback_print_sheet_says_which_render_it_is(client, upload_planet):
    """
    The two sheets must be tellable apart on paper. Handing someone an
    approximation captioned as the projector's own render is worse than
    handing them the approximation.
    """
    planet = upload_planet(name="Honest Sheet")
    url = f"/api/admin/planets/{planet['planet_id']}/print.png"

    fallback = Image.open(io.BytesIO(client.get(url).content)).convert("RGB")
    _store_projector_snapshot(client, planet["planet_id"])
    authoritative = Image.open(io.BytesIO(client.get(url).content)).convert("RGB")

    # The provenance line sits under the hero at y=870. Different text means
    # different ink in that band; identical text would mean a silent swap.
    band = (70, 860, 900, 900)
    assert list(fallback.crop(band).getdata()) != list(authoritative.crop(band).getdata())


def test_print_pdf_also_falls_back_rather_than_failing(client, upload_planet):
    planet = upload_planet(name="PDF Fallback")

    response = client.get(f"/api/admin/planets/{planet['planet_id']}/print.pdf")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["x-kids-galaxy-render-source"] == "fallback"
    assert response.content.startswith(b"%PDF")


def test_ringed_print_preserves_projector_render_including_ring(client):
    planet = _upload_designed_planet(
        client,
        name="Ring Hero",
        style="ringed",
        ring_color="#F4C95D",
    )
    _store_projector_snapshot(client, planet["planet_id"], ringed=True)

    response = client.get(f"/api/admin/planets/{planet['planet_id']}/print.png")

    assert response.status_code == 200
    sheet = Image.open(io.BytesIO(response.content)).convert("RGB")
    hero = sheet.crop((60, 145, 760, 845))

    # The keepsake compositor is now allowed to move/scale the captured WebGL
    # pixels so the planet cannot remain stuck in a corner. Verify the distinctive
    # marker and Saturn ring survive that framing rather than requiring their old
    # absolute coordinates.
    marker_pixels = sum(
        1 for red, green, blue in hero.getdata() if red < 40 and green > 220 and 80 < blue < 190
    )
    ring_pixels = sum(
        1 for red, green, blue in hero.getdata() if red > 220 and 160 < green < 230 and blue < 140
    )
    assert marker_pixels > 500
    assert ring_pixels > 2_000


def test_print_sheet_uses_white_paper_and_kid_drawing_guide(client):
    planet = _upload_designed_planet(client, name="Kid Keepsake")
    _store_projector_snapshot(client, planet["planet_id"])

    response = client.get(f"/api/admin/planets/{planet['planet_id']}/print.png")

    assert response.status_code == 200
    sheet = Image.open(io.BytesIO(response.content)).convert("RGB")
    # Older stored WebGL snapshots had an opaque #050818 sky. The print path
    # must lift that connected background to paper-white instead of spending ink.
    assert sheet.getpixel((60 + 5, 145 + 5)) == (255, 255, 255)

    # The right side contains the child's actual drawing, clipped by and wrapped
    # in the same soft-blue circular guide used on the tablet.
    drawing = sheet.crop((895, 145, 1515, 765))
    red_pixels = sum(
        1 for red, green, blue in drawing.getdata() if red > 190 and green < 110 and blue < 110
    )
    assert red_pixels > 1_000
    assert drawing.getpixel((310, 50)) == (100, 181, 246)


def test_print_sheet_is_available_as_server_pdf(client):
    planet = _upload_designed_planet(client, name="Print PDF")
    _store_projector_snapshot(client, planet["planet_id"])

    response = client.get(f"/api/admin/planets/{planet['planet_id']}/print.pdf")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["x-kids-galaxy-render-source"] == "webgl"
    assert response.content.startswith(b"%PDF")
    assert len(response.content) > 2_000


def test_projector_snapshot_rejects_invalid_dimensions(client):
    planet = _upload_designed_planet(client, name="Bad Snapshot")
    small = io.BytesIO()
    Image.new("RGB", (64, 64), "red").save(small, format="PNG")

    response = client.put(
        f"/api/admin/planets/{planet['planet_id']}/rendered-preview.png",
        content=small.getvalue(),
        headers={"Content-Type": "image/png"},
    )

    assert response.status_code == 400
    assert "700x700" in response.json()["detail"]


def test_stl_export_is_spherical_lithophane(client):
    planet = _upload_designed_planet(client, name="Lithophane")

    response = client.get(
        f"/api/admin/planets/{planet['planet_id']}/model.stl",
        params={"diameter_mm": 80.0},
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/sla")
    assert b"spherical lithophane" in response.content[:80]
    assert len(response.content) >= 84
    triangle_count = struct.unpack_from("<I", response.content, 80)[0]
    assert triangle_count > 1_000
    assert len(response.content) == 84 + triangle_count * 50

    radii = []
    minimum_y = math.inf
    maximum_y = -math.inf
    for triangle in range(triangle_count):
        offset = 84 + triangle * 50 + 12
        values = struct.unpack_from("<9f", response.content, offset)
        for vertex in range(3):
            x, y, z = values[vertex * 3 : vertex * 3 + 3]
            radii.append(math.sqrt(x * x + y * y + z * z))
            minimum_y = min(minimum_y, y)
            maximum_y = max(maximum_y, y)

    # 80 mm is the maximum outside diameter. The constant inner surface and
    # variable outer wall prove this is a hollow thickness lithophane rather
    # than the old single radial relief sphere.
    assert max(radii) <= 40.01
    assert min(radii) < 37.0
    assert max(radii) - min(radii) > 2.5
    # The south pole is intentionally omitted to make the hollow globe printable.
    assert minimum_y > -38.5
    assert maximum_y > 37.5


def test_stl_signed_volume_is_positive(client, upload_planet):
    """
    A mesh wound inside-out passes every other check in this file: the triangle
    count, the radii, the pole clipping and the manifold edge pairing are all
    blind to winding. Slicers are not - they read the normals, decide the solid
    is the infinite space *outside* the globe, and either refuse the file or
    print it hollowed inside out.

    Signed volume via the divergence theorem (sum of tetrahedra with the
    origin) is the one measurement that cannot come out right on a backwards
    mesh: flip every triangle and the sign flips with it.
    """
    planet = upload_planet(name="Wound Right")

    response = client.get(
        f"/api/admin/planets/{planet['planet_id']}/model.stl",
        params={"diameter_mm": 80.0},
    )

    assert response.status_code == 200
    triangle_count = struct.unpack_from("<I", response.content, 80)[0]

    signed_volume = 0.0
    for triangle in range(triangle_count):
        offset = 84 + triangle * 50
        nx, ny, nz = struct.unpack_from("<3f", response.content, offset)
        ax, ay, az, bx, by, bz, cx, cy, cz = struct.unpack_from(
            "<9f", response.content, offset + 12
        )
        signed_volume += (
            ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx)
        ) / 6.0
        # The cached facet normal must agree with the vertex winding, or
        # slicers that trust the header disagree with slicers that recompute.
        ux, uy, uz = bx - ax, by - ay, bz - az
        vx, vy, vz = cx - ax, cy - ay, cz - az
        wound = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
        assert nx * wound[0] + ny * wound[1] + nz * wound[2] >= 0.0

    # A hollow 80 mm globe: the enclosed solid is the wall between the outer
    # relief surface and the inner cavity, so this is far below a full sphere.
    assert signed_volume > 1_000.0


def test_export_rejects_unknown_planet(client):
    preview_response = client.get("/api/admin/planets/missing/preview.png")
    print_response = client.get("/api/admin/planets/missing/print.png")
    pdf_response = client.get("/api/admin/planets/missing/print.pdf")
    stl_response = client.get("/api/admin/planets/missing/model.stl")
    snapshot_response = client.put(
        "/api/admin/planets/missing/rendered-preview.png",
        content=_projector_snapshot_png(),
        headers={"Content-Type": "image/png"},
    )

    assert preview_response.status_code == 404
    assert print_response.status_code == 404
    assert pdf_response.status_code == 404
    assert stl_response.status_code == 404
    assert snapshot_response.status_code == 404


def test_stl_diameter_is_bounded_by_api(client, upload_planet):
    planet = upload_planet(name="Sized Model")
    url = f"/api/admin/planets/{planet['planet_id']}/model.stl"

    too_small = client.get(url, params={"diameter_mm": 20.0})
    too_large = client.get(url, params={"diameter_mm": 250.0})

    assert too_small.status_code == 422
    assert too_large.status_code == 422


def test_the_wall_picture_of_a_planet_leaves_with_it(client, tmp_path):
    """Children's drawings stayed in the room memory after "clear all"."""
    pictures = client.app.state.export_renderer.snapshot_dir
    planets = [
        _upload_designed_planet(client, name)["planet_id"] for name in ("One", "Two", "Three")
    ]
    for planet_id in planets:
        _store_projector_snapshot(client, planet_id)
    assert len(list(pictures.glob("*.png"))) == 3

    assert client.delete(f"/api/planets/{planets[0]}").status_code == 200
    assert {path.stem for path in pictures.glob("*.png")} == set(planets[1:])

    assert client.delete("/api/planets").status_code == 200
    assert list(pictures.iterdir()) == []


def test_a_start_forgets_pictures_without_a_planet(client):
    """They come from versions that never removed them."""
    kept = _upload_designed_planet(client, "Kept")["planet_id"]
    _store_projector_snapshot(client, kept)
    pictures = client.app.state.export_renderer.snapshot_dir
    (pictures / "0ld0ld0ld0.png").write_bytes(b"a drawing from last month")
    earlier = pictures.parent / "projector-snapshots"
    earlier.mkdir()
    (earlier / "0ld0ld0ld0.png").write_bytes(b"a drawing from last year")

    create_app(client.app.state.settings)

    assert [path.stem for path in pictures.iterdir()] == [kept]
    assert not earlier.exists()
