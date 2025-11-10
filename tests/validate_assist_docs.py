import json
from pathlib import Path
from typing import Dict, Any, Tuple, List

from jsonschema import Draft202012Validator

# ---------- load helpers ----------
def load_json(path: str) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))

# ---------- anchor indexing ----------
def build_anchor_index(schema: Any) -> Dict[str, str]:
    """
    Traverse the base schema and map '#anchorName' -> JSON Pointer
    so we can verify/resolve anchors from assist docs.
    """
    anchors = {}

    def walk(node: Any, ptr: str):
        if isinstance(node, dict):
            # record anchor at this node
            anchor = node.get("$anchor")
            if anchor and isinstance(anchor, str):
                anchors[f"#{anchor}"] = ptr or "#"
            # descend
            for k, v in node.items():
                # JSON Pointers escape ~ and / per spec; here we only create pointers for structural keys
                if k in ("properties", "patternProperties", "items", "oneOf", "anyOf", "allOf", "prefixItems", "definitions", "$defs"):
                    if isinstance(v, dict):
                        for kk, vv in v.items():
                            walk(vv, f"{ptr}/{k}/{kk}" if ptr else f"#{k}/{kk}")
                    elif isinstance(v, list):
                        for i, vv in enumerate(v):
                            walk(vv, f"{ptr}/{k}/{i}" if ptr else f"#{k}/{i}")
                else:
                    # still traverse nested dicts/arrays for anchors
                    if isinstance(v, dict):
                        walk(v, f"{ptr}/{k}" if ptr else f"#{k}")
                    elif isinstance(v, list):
                        for i, vv in enumerate(v):
                            walk(vv, f"{ptr}/{k}/{i}" if ptr else f"#{k}/{i}")
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, f"{ptr}/{i}" if ptr else f"#{i}")

    walk(schema, "")
    return anchors

# ---------- validation ----------
def validate_assist(assist_doc: Any, assist_meta: Any) -> List[str]:
    """Validate assist_doc shape against the meta-schema and return a list of errors (empty if ok)."""
    validator = Draft202012Validator(assist_meta)
    return [f"{e.path}: {e.message}" for e in validator.iter_errors(assist_doc)]

def verify_anchors(assist_doc: Any, anchor_index: Dict[str, str]) -> List[str]:
    """Ensure all anchors referenced in fields exist in the base schema."""
    errs = []
    for anchor in assist_doc.get("fields", {}).keys():
        if anchor not in anchor_index:
            errs.append(f"Unknown anchor in assist doc: {anchor}")
    return errs

# ---------- prompt helper ----------
def pick_question(assist_doc: Any, anchor: str) -> str:
    field = assist_doc["fields"][anchor]
    # Simple strategy: pick the first question; you could randomize or A/B-test
    return field["questions"][0]

# ---------- example usage ----------
if __name__ == "__main__":
    base = load_json("trip.json")                       # base schema
    meta = load_json("assist-meta.json")                # assist meta-schema
    assist_en = load_json("trip.assist.en.json")        # localized assist doc (switch to .de for German)

    # 1) Validate assist doc against meta-schema
    shape_errors = validate_assist(assist_en, meta)
    if shape_errors:
        raise SystemExit("Assist doc failed meta-schema:\n" + "\n".join(shape_errors))

    # 2) Verify anchors exist in base schema
    anchor_index = build_anchor_index(base)
    anchor_errors = verify_anchors(assist_en, anchor_index)
    if anchor_errors:
        raise SystemExit("Anchor check failed:\n" + "\n".join(anchor_errors))

    # 3) Use the assist data at runtime
    q = pick_question(assist_en, "#startLocation")
    placeholder = assist_en["fields"]["#startLocation"].get("placeholder", "")
    hint = assist_en["fields"]["#startLocation"].get("hint", "")

    print("FORM INTRO:", assist_en.get("formIntro", ""))
    print("QUESTION:", f"{q} (e.g., {placeholder})" if placeholder else q)
    print("HINT:", hint)