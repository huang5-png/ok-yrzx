"""Author named visual features and export runtime split templates.

Run with the project interpreter from the project root:
    .venv\\Scripts\\python.exe tools\\build_templates.py

Original full screenshots stay in ``ok_templates`` with their COCO annotations.
The task code consumes only the exported assets in ``assets/templates``.
"""
from __future__ import annotations

import json
from pathlib import Path

import cv2

from ok.core.template_store import CocoTemplateStore
from ok.feature.FeatureSet import generate_templates

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_ROOT = ROOT / "ok_templates"
EXPORT_ROOT = ROOT / "assets" / "templates"

# The six character portraits available on the reference account. Rectangles
# cover the face/hair/clothing interior, excluding the role badge, element
# badge and level number so selection-state overlays do not break matching.
AVATAR_BOXES = {
    "avatar_fengbaobao": [300, 305, 155, 175],
    "avatar_ruhua": [560, 305, 155, 175],
    "avatar_zhangchulan": [825, 315, 155, 175],
    "avatar_zhugeqing": [1085, 315, 155, 175],
    "avatar_zhangchulan_lei": [1350, 315, 155, 175],
    "avatar_xiahe": [1608, 315, 155, 175],
}


def main():
    coco_path = TEMPLATE_ROOT / "coco_annotations.json"
    if coco_path.exists():
        with coco_path.open(encoding="utf-8") as stream:
            json.load(stream)  # Refuse to overwrite corrupt metadata silently.
    store = CocoTemplateStore(str(TEMPLATE_ROOT))
    specs = {
        "roster_empty.png": AVATAR_BOXES,
        # Locked entries in the difficulty menu draw this icon left of the text.
        "difficulty_dropdown_locked.png": {"difficulty_lock": [2272, 334, 24, 25]},
    }
    preview = ROOT / "logs" / "template-preview"
    preview.mkdir(parents=True, exist_ok=True)
    for image_name, features in specs.items():
        path = store.image_path(image_name)
        source = cv2.imread(str(path))
        assert source is not None, f"unreadable source screenshot: {path}"
        height, width = source.shape[:2]
        existing = store.annotations_for(image_name)["annotations"]
        if not coco_path.exists():
            existing = []
        kept = [a for a in existing if a["category"] not in features]
        for name, (x, y, w, h) in features.items():
            assert all(isinstance(v, int) for v in (x, y, w, h)), name
            assert 0 <= x < x + w <= width and 0 <= y < y + h <= height, name
            kept.append({"category": name, "bbox": [x, y, w, h]})
            assert cv2.imwrite(str(preview / f"{name}.png"), source[y:y + h, x:x + w])
        store.replace_annotations(image_name, kept)
    EXPORT_ROOT.mkdir(parents=True, exist_ok=True)
    exported = generate_templates(
        coco_json=str(coco_path),
        target_folder=str(EXPORT_ROOT),
        image_folder=str(store.folder),
        generate_label_enmu=None,
    )
    print("exported", exported)


if __name__ == "__main__":
    main()
