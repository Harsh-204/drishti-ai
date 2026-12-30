"""Regenerate labeled display cards and a machine-readable work order."""

from pathlib import Path
import pymupdf
from PIL import Image, ImageDraw, ImageFont, ImageFilter

root = Path(__file__).resolve().parents[1] / "sample_data"


def card(name, device, value, blur=False):
    im = Image.new("RGB", (1080, 640), "#e1eaee")
    d = ImageDraw.Draw(im)

    def label(x, y, text, size, ink="#12324a"):
        d.text(
            (x, y), text, font=ImageFont.truetype("DejaVuSansMono.ttf", size), fill=ink
        )

    d.rounded_rectangle((22, 22, 1058, 618), 38, fill="#103b5e")
    d.rounded_rectangle((52, 52, 1028, 588), 24, fill="#fffefd")
    label(100, 94, "WATER METER", 46)
    label(100, 195, "Meter ID: " + device, 70)
    d.rounded_rectangle((86, 308, 994, 470), 15, fill="#d1e4d7")
    label(105, 337, "Reading: " + str(value), 88, "#121a14")
    label(106, 515, "SYNTHETIC DISPLAY    /    DEMO", 28)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(13))
    im.save(root / "images" / (name + ".png"))


if __name__ == "__main__":
    for args in [
        ("clear", "WM1024", 4580),
        ("conflict", "WM1024", 4850),
        ("mismatch", "WM1029", 4580),
        ("blur", "WM1024", 4580, True),
        ("east", "WM3916", 7362),
        ("north", "WM8062", 9128),
    ]:
        card(*args)
    pdf = pymupdf.open()
    page = pdf.new_page()
    page.insert_text(
        (52, 80),
        "Drishti AI   /   Fictional work order",
        fontsize=24,
        color=(0, 0.4, 0.36),
    )
    page.insert_text(
        (52, 160),
        "Work order ID: WO-1024\n\nAssigned task: Water meter verification\n\nMeter ID: WM1024\n\nPrevious reading: 4450\n\nRequired evidence: Meter ID and display photo\n\nInstructions: Compare notes with the meter display.",
        fontsize=16,
    )
    pdf.save(root / "documents/order.pdf", no_new_id=True)
