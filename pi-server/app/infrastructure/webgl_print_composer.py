"""Compose kid-facing print sheets from a projector snapshot or fallback sphere."""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

from app.domain.planet import Planet
from app.i18n.catalog import print_sheet_copy
from app.infrastructure.planet_export_renderer import PillowPlanetExportRenderer
from app.infrastructure.projector_snapshot_store import ProjectorSnapshotStore


def load_print_font(size: int):
    """Use a readable bundled/system font, with old-Pillow-safe fallback."""
    try:
        return ImageFont.truetype("DejaVuSans.ttf", size=size)
    except OSError:
        try:
            return ImageFont.load_default(size=size)
        except TypeError:
            return ImageFont.load_default()


class WebglPrintComposer:
    DRAWING_GUIDE_SIZE = 620
    DRAWING_GUIDE_RADIUS_FRACTION = 0.42
    DRAWING_GUIDE_STROKE_WIDTH = 6
    DRAWING_GUIDE_COLOR = "#64B5F6"
    PRINT_BACKGROUND_THRESHOLD = 28
    PRINT_VISIBLE_THRESHOLD = 8
    PRINT_HERO_PADDING = 34
    PRINT_PDF_DPI = 150.0
    LETTER_PAGE_WIDTH = 1650
    LETTER_PAGE_HEIGHT = 1275

    def __init__(
        self,
        snapshots: ProjectorSnapshotStore,
        fallback: PillowPlanetExportRenderer,
    ) -> None:
        self._snapshots = snapshots
        self._fallback = fallback

    def render_print_sheet(
        self,
        planet: Planet,
        image_path: Path,
        *,
        locale: str = "en",
    ) -> bytes:
        """Compose a kid-friendly print sheet, preferring the projector WebGL frame."""
        source = Image.open(image_path).convert("RGB")
        hero = self._snapshots.load_image(planet)
        if hero is not None:
            variant = "webgl"
        else:
            hero = self._fallback.render_mapped_sphere_image(planet, image_path)
            variant = "preview"
        labels = print_sheet_copy(
            locale,
            variant=variant,
            style=planet.style,
            planet_id=planet.id,
        )

        hero = self._print_hero(hero)
        drawing = self._drawing_with_guide(source)
        hero.thumbnail((700, 700), Image.Resampling.LANCZOS)

        canvas = Image.new(
            "RGB",
            (self._fallback.PRINT_WIDTH, self._fallback.PRINT_HEIGHT),
            "white",
        )
        draw = ImageDraw.Draw(canvas)
        font = load_print_font(32)
        label_font = load_print_font(22)
        draw.text((70, 45), planet.display_name, fill="#111827", font=font)
        draw.text((70, 92), labels["heading"], fill="#4b5563", font=label_font)
        draw.text((895, 92), labels["kid_drawing"], fill="#4b5563", font=label_font)

        hero_x = 60 + (700 - hero.width) // 2
        hero_y = 145 + (700 - hero.height) // 2
        canvas.paste(hero, (hero_x, hero_y))

        x = 895 + (620 - drawing.width) // 2
        y = 145 + (620 - drawing.height) // 2
        canvas.paste(drawing, (x, y))
        draw.rounded_rectangle((875, 130, 1535, 790), radius=24, outline="#d1d5db", width=3)
        draw.text((70, 870), labels["meta"], fill="#6b7280", font=label_font)
        draw.text((70, 915), labels["footer"], fill="#9ca3af", font=label_font)

        output = io.BytesIO()
        canvas.save(output, format="PNG", compress_level=4)
        return output.getvalue()

    def render_print_pdf(
        self,
        planet: Planet,
        image_path: Path,
        *,
        locale: str = "en",
    ) -> bytes:
        """Return the print sheet on a standard US/Canada Letter landscape page."""
        png = self.render_print_sheet(planet, image_path, locale=locale)
        sheet = Image.open(io.BytesIO(png)).convert("RGB")

        # Pillow derives PDF physical size from image pixels and resolution. The
        # old 1600x1000 sheet at 150 dpi therefore became a non-standard
        # 10.67x6.67-inch page. Place that established sheet, unchanged, in the
        # middle of a 1650x1275 canvas so the PDF MediaBox is exactly 11x8.5 in
        # (Letter landscape) and common printers can print it without page-size
        # substitution or unexpected clipping.
        page = Image.new(
            "RGB",
            (self.LETTER_PAGE_WIDTH, self.LETTER_PAGE_HEIGHT),
            "white",
        )
        x = (self.LETTER_PAGE_WIDTH - sheet.width) // 2
        y = (self.LETTER_PAGE_HEIGHT - sheet.height) // 2
        page.paste(sheet, (x, y))

        output = io.BytesIO()
        page.save(output, format="PDF", resolution=self.PRINT_PDF_DPI)
        return output.getvalue()

    def _visible_mask(self, image: Image.Image) -> Image.Image:
        white = Image.new("RGB", image.size, "white")
        difference = ImageChops.difference(image.convert("RGB"), white).convert("L")
        return difference.point(lambda value: 255 if value >= self.PRINT_VISIBLE_THRESHOLD else 0)

    @staticmethod
    def _mask_centroid(mask: Image.Image) -> tuple[float, float] | None:
        width, _ = mask.size
        total = 0
        x_total = 0
        y_total = 0
        for index, value in enumerate(mask.getdata()):
            if not value:
                continue
            x = index % width
            y = index // width
            total += 1
            x_total += x
            y_total += y
        if not total:
            return None
        return x_total / total, y_total / total

    def _print_hero(self, hero: Image.Image) -> Image.Image:
        """Put the isolated planet on white paper and centre it with safe margins."""
        rgba = hero.convert("RGBA")
        prepared = Image.new("RGB", rgba.size, "white")
        prepared.paste(rgba, (0, 0), rgba)

        # Snapshots created before transparent capture used the projector's dark
        # sky as an opaque background. Remove only the connected corner colour so
        # the planet's genuine dark strokes and shadows remain untouched.
        corner = prepared.getpixel((0, 0))
        channels = corner[:3] if isinstance(corner, tuple) else (int(corner or 0),) * 3
        if any(abs(channel - 255) > 8 for channel in channels):
            ImageDraw.floodfill(
                prepared,
                (0, 0),
                (255, 255, 255),
                thresh=self.PRINT_BACKGROUND_THRESHOLD,
            )

        mask = self._visible_mask(prepared)
        bounds = mask.getbbox()
        if bounds is None:
            return Image.new("RGB", prepared.size, "white")

        visible = prepared.crop(bounds)
        snapshot_size = self._snapshots.SNAPSHOT_SIZE
        max_edge = snapshot_size - self.PRINT_HERO_PADDING * 2
        visible.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)

        visible_mask = self._visible_mask(visible)
        centroid = self._mask_centroid(visible_mask)
        centre = (snapshot_size - 1) / 2.0
        if centroid is None:
            x = (snapshot_size - visible.width) // 2
            y = (snapshot_size - visible.height) // 2
        else:
            x = round(centre - centroid[0])
            y = round(centre - centroid[1])

        min_x = self.PRINT_HERO_PADDING
        min_y = self.PRINT_HERO_PADDING
        max_x = snapshot_size - self.PRINT_HERO_PADDING - visible.width
        max_y = snapshot_size - self.PRINT_HERO_PADDING - visible.height
        x = min(max(x, min_x), max_x) if max_x >= min_x else (snapshot_size - visible.width) // 2
        y = min(max(y, min_y), max_y) if max_y >= min_y else (snapshot_size - visible.height) // 2

        centred = Image.new("RGB", (snapshot_size, snapshot_size), "white")
        centred.paste(visible, (x, y))
        return centred

    def _drawing_with_guide(self, source: Image.Image) -> Image.Image:
        """Show the child's real drawing inside the same circle used on the tablet."""
        size = self.DRAWING_GUIDE_SIZE
        radius = round(size * self.DRAWING_GUIDE_RADIUS_FRACTION)
        centre = size // 2
        bounds = (
            centre - radius,
            centre - radius,
            centre + radius,
            centre + radius,
        )

        artwork = source.convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).ellipse(bounds, fill=255)

        drawing = Image.new("RGB", (size, size), "white")
        drawing.paste(artwork, (0, 0), mask)
        ImageDraw.Draw(drawing).ellipse(
            bounds,
            outline=self.DRAWING_GUIDE_COLOR,
            width=self.DRAWING_GUIDE_STROKE_WIDTH,
        )
        return drawing
