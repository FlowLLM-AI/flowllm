"""Update the checked-in badge with GitHub's aggregate 14-day clone count."""

import json
import subprocess
from pathlib import Path
from xml.etree import ElementTree

PROJECT = "FlowLLM-AI/flowllm"
SVG = "http://www.w3.org/2000/svg"


def update(count: int):
    if type(count) is not int or count < 0:
        raise ValueError("Invalid GitHub clone count")

    # Keep the logo and style local. Only the number comes from the network.
    path = Path(__file__).resolve().parents[2] / "docs/figure/clones.svg"
    ElementTree.register_namespace("", SVG)
    root = ElementTree.parse(path).getroot()
    label = f"clones/14d: {count}"
    original = ElementTree.tostring(root, encoding="utf-8")

    (title,) = root.iter(f"{{{SVG}}}title")
    _, background = root.iter(f"{{{SVG}}}rect")
    _, number = root.iter(f"{{{SVG}}}text")
    left = int(background.attrib["x"])
    width = 10 + 7 * len(str(count))
    root.set("aria-label", label)
    title.text = label
    root.set("width", str(left + width))
    background.set("width", str(width))
    # The text uses scale(.1) to match the other Shields badges.
    number.set("x", str(10 * left + 5 * width - 10))
    number.set("textLength", str(10 * (width - 10)))
    number.text = str(count)
    updated = ElementTree.tostring(root, encoding="utf-8")
    if updated != original:
        path.write_bytes(updated + b"\n")


if __name__ == "__main__":
    traffic = subprocess.check_output(["gh", "api", f"repos/{PROJECT}/traffic/clones"])
    update(json.loads(traffic)["count"])
