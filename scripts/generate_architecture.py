"""Generate the architecture diagram for the project deliverables."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "architecture.png"


def get_font(size: int, bold: bool = False):
    path = Path("C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf")
    return ImageFont.truetype(str(path), size) if path.exists() else ImageFont.load_default()


def centered(draw, box, text, font, fill):
    x1, y1, x2, y2 = box
    bounds = draw.multiline_textbbox((0, 0), text, font=font, align="center")
    x = (x1 + x2 - bounds[2]) / 2
    y = (y1 + y2 - bounds[3]) / 2 - 4
    draw.multiline_text((x, y), text, font=font, fill=fill, align="center", spacing=5)


def down_arrow(draw, start, end, fill="#91a4c2"):
    draw.line([start, end], fill=fill, width=5)
    x, y = end
    draw.polygon([(x, y), (x - 12, y - 20), (x + 12, y - 20)], fill=fill)


def main():
    image = Image.new("RGB", (1600, 1000), "#0f1117")
    draw = ImageDraw.Draw(image)
    title = get_font(38, True)
    heading = get_font(25, True)
    body = get_font(21)
    small = get_font(18)
    white, muted = "#f5f7fb", "#b8c2d1"

    centered(draw, (0, 25, 1600, 85), "Diabetes Risk Assessment Agent — LangGraph Architecture", title, white)
    centered(draw, (0, 75, 1600, 115), "Streamlit UI • ReAct orchestration • grounded tools • five-iteration cap", small, muted)

    def node(box, text, fill, outline, text_font=heading):
        draw.rounded_rectangle(box, radius=18, fill=fill, outline=outline, width=4)
        centered(draw, box, text, text_font, white)

    node((570, 145, 1030, 235), "User question\n(Streamlit chat)", "#202735", "#6f87aa")
    node((520, 300, 1080, 410), "Decision LLM / agent node\nSelect next tool", "#241735", "#8d43e8")
    node((625, 485, 975, 585), "Tool call needed?", "#33230e", "#e99a13", body)
    node((80, 690, 490, 830), "Tool 1 — ML model\nRandom Forest prediction", "#102b31", "#00b5d8", body)
    node((555, 690, 965, 830), "Tool 2 — ChromaDB\nADA / CDC vector RAG", "#102b31", "#00b5d8", body)
    node((1030, 690, 1440, 830), "Tool 3 — Neo4j AuraDB\nMedical graph RAG", "#2d2110", "#e99a13", body)
    node((540, 900, 1060, 970), "Generation LLM — final grounded response", "#10301e", "#1fb65d", body)

    down_arrow(draw, (800, 235), (800, 300))
    down_arrow(draw, (800, 410), (800, 485))
    draw.text((995, 500), "No / done", font=small, fill=muted)
    draw.line([(975, 535), (1320, 535), (1320, 900), (1060, 900)], fill="#91a4c2", width=5)
    draw.text((815, 605), "Yes", font=small, fill=muted)
    draw.line([(800, 585), (800, 650)], fill="#91a4c2", width=5)
    draw.line([(285, 650), (1235, 650)], fill="#91a4c2", width=5)
    for x in (285, 760, 1235):
        down_arrow(draw, (x, 650), (x, 690))
    draw.line([(285, 830), (285, 865), (410, 865), (410, 450), (520, 450)], fill="#91a4c2", width=5)
    down_arrow(draw, (410, 450), (520, 450))
    draw.text((80, 850), "ToolNode executes selected calls", font=small, fill=muted)
    draw.text((80, 885), "Observe results → retry / next tool", font=small, fill=muted)
    draw.text((1130, 850), "Loop cap: 5 iterations", font=small, fill="#ffcc75")
    image.save(OUTPUT, format="PNG", optimize=True)
    print(f"Wrote {OUTPUT} ({OUTPUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
