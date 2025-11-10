import copy, json
from pathlib import Path
from typing import Any, Dict, List
from jsonschema import Draft202012Validator

# ---------- IO ----------
def load_json(path: str) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))

def save_json(path: str, data: Any) -> None:
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

# ---------- anchor indexing ----------
def build_anchor_index(schema: Any) -> Dict[str, List[str]]:
    index: Dict[str, List[str]] = {}

    def esc(s: str) -> str:
        return s.replace("~", "~0").replace("/", "~1")

    def walk(node: Any, ptr: str):
        if isinstance(node, dict):
            if isinstance(node.get("$anchor"), str):
                index.setdefault("#" + node["$anchor"], []).append(ptr or "#")
            for k, v in node.items():
                if isinstance(v, (dict, list)):
                    walk(v, f"{ptr}/{esc(k)}" if ptr else f"#{esc(k)}")
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, f"{ptr}/{i}" if ptr else f"#{i}")

    walk(schema, "")
    return index

def resolve_pointer(doc, pointer: str):
    """
    Resolve a JSON Pointer against `doc`, accepting variants:
      - '#/...'
      - '/...'
      - full URIs with fragments '...#/...'
      - '#', ''  (root)
    """
    if pointer is None:
        raise ValueError("Pointer is None")

    original = pointer

    # Extract fragment if a full URI
    if "#" in pointer and not pointer.startswith("#"):
        pointer = "#" + pointer.split("#", 1)[1]

    # Normalize to a fragment that starts with '#/'
    if pointer == "#":
        fragment = ""  # root
    elif pointer.startswith("#/"):
        fragment = pointer[2:]
    elif pointer.startswith("#"):
        # e.g. '#$defs/Thing' → treat as path (missing '/')
        fragment = pointer[1:].lstrip("/")
    elif pointer.startswith("/"):
        fragment = pointer.lstrip("/")
    else:
        # e.g. 'foo/bar' → treat as path
        fragment = pointer.lstrip("/")

    # Special case: empty means root
    if fragment == "":
        return doc

    parts = fragment.split("/")

    def unescape(token: str) -> str:
        # RFC 6901 unescaping
        return token.replace("~1", "/").replace("~0", "~")

    cur = doc
    for raw in parts:
        key = unescape(raw)
        try:
            if isinstance(cur, list):
                idx = int(key)
                cur = cur[idx]
            else:
                cur = cur[key]
        except (KeyError, IndexError, ValueError, TypeError) as e:
            raise KeyError(f"JSON Pointer not found at {original!r} -> segment {key!r}") from e

    return cur


# ---------- meta validation ----------
def validate_assist(assist_doc: Any, assist_meta: Any) -> None:
    validator = Draft202012Validator(assist_meta)
    errs = list(validator.iter_errors(assist_doc))
    if errs:
        msg = "\n".join(f"{'/'.join(map(str,e.path))}: {e.message}" for e in errs)
        raise ValueError("Assist doc failed meta-schema:\n" + msg)

def verify_anchors(assist_doc: Any, anchors: Dict[str, List[str]]) -> None:
    missing = [a for a in assist_doc.get("fields", {}) if a not in anchors]
    if missing:
        raise ValueError("Unknown anchors in assist doc: " + ", ".join(missing))

# ---------- ONLY LLM keys (no ui:*) ----------
ASSIST_TO_LLM = {
    "questions": "x-llm:questions",
    "suggestedAnswers": "x-llm:suggestedAnswers",
    "disambiguation": "x-llm:disambiguation",
    "style": "x-llm:style"
}
TOP_LEVEL_LLM = {"formIntro": "x-llm:formIntro", "formOutro": "x-llm:formOutro", "locale": "x-llm:locale"}

def merge_llm_only(base_schema: Any, assist_doc: Any, anchor_index: Dict[str, List[str]]) -> Any:
    merged = copy.deepcopy(base_schema)

    # add ONLY top-level LLM texts
    for src, dst in TOP_LEVEL_LLM.items():
        if src in assist_doc:
            merged[dst] = assist_doc[src]

    # inject LLM hints into anchored nodes
    for anchor, assist in assist_doc.get("fields", {}).items():
        for ptr in anchor_index[anchor]:
            node = resolve_pointer(merged, ptr)
            if not isinstance(node, dict):
                continue
            for src, dst in ASSIST_TO_LLM.items():
                if src in assist:
                    node[dst] = assist[src]
    return merged

# ---------- example ----------
if __name__ == "__main__":
    base = load_json("jsonschema.json")                   # base schema (with $anchor)
    meta = load_json("assist_meta_schema.json")            # meta-schema
    assist_de = load_json("./locales/de/assist-de.json")    # German assist doc

    #validate_assist(assist_de, meta)
    anchors = build_anchor_index(base)
    verify_anchors(assist_de, anchors)

    merged_llm = merge_llm_only(base, assist_de, anchors)
    save_json("fahrtkosten.merged.llm.de.json", merged_llm)
    print("Wrote LLM-only merged")
