"""Persistent storage for clipboard history (JSON + PNG files)."""
import hashlib
import json
import os
import re
import time
import uuid
from pathlib import Path

URL_RE = re.compile(r"^(https?://|www\.)\S+$", re.IGNORECASE)
MAX_ITEMS = 200  # unpinned items kept; pinned items never expire


def data_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home() / ".local" / "share")
    return Path(base) / "ClipStash"


class Store:
    def __init__(self, root=None, max_items=MAX_ITEMS):
        self.root = Path(root) if root else data_dir()
        self.images = self.root / "images"
        self.images.mkdir(parents=True, exist_ok=True)
        self.file = self.root / "history.json"
        self.max_items = max_items
        self.items = []  # newest first
        self.load()

    # ---- persistence -------------------------------------------------
    def load(self):
        try:
            self.items = json.loads(self.file.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            self.items = []

    def save(self):
        tmp = self.file.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.items, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(self.file)

    # ---- adding ------------------------------------------------------
    def _add(self, item):
        for i, existing in enumerate(self.items):
            if existing["hash"] == item["hash"]:
                if i == 0:
                    return existing
                existing["created"] = item["created"]
                self.items.insert(0, self.items.pop(i))
                self.save()
                return existing
        self.items.insert(0, item)
        self._trim()
        self.save()
        return item

    def add_text(self, text):
        if not text or not text.strip():
            return None
        kind = "link" if URL_RE.match(text.strip()) else "text"
        return self._add({
            "id": uuid.uuid4().hex, "kind": kind, "content": text,
            "hash": hashlib.sha1(text.encode("utf-8")).hexdigest(),
            "created": time.time(), "pinned": False,
        })

    def add_image(self, img):
        digest = hashlib.sha1(img.tobytes() + str(img.size).encode()).hexdigest()
        for existing in self.items:
            if existing["hash"] == digest:
                return self._add({"hash": digest, "created": time.time()})
        name = f"{uuid.uuid4().hex}.png"
        img.save(self.images / name, "PNG")
        return self._add({
            "id": uuid.uuid4().hex, "kind": "image", "content": name,
            "size": list(img.size), "hash": digest,
            "created": time.time(), "pinned": False,
        })

    # ---- editing -----------------------------------------------------
    def get(self, item_id):
        return next((i for i in self.items if i["id"] == item_id), None)

    def image_path(self, item):
        return self.images / item["content"]

    def _remove_files(self, item):
        if item["kind"] == "image":
            try:
                self.image_path(item).unlink()
            except FileNotFoundError:
                pass

    def delete(self, item_id):
        item = self.get(item_id)
        if item:
            self.items.remove(item)
            self._remove_files(item)
            self.save()

    def toggle_pin(self, item_id):
        item = self.get(item_id)
        if item:
            item["pinned"] = not item["pinned"]
            self.save()

    def clear_unpinned(self):
        for item in [i for i in self.items if not i["pinned"]]:
            self.items.remove(item)
            self._remove_files(item)
        self.save()

    def _trim(self):
        unpinned = [i for i in self.items if not i["pinned"]]
        for item in unpinned[self.max_items:]:
            self.items.remove(item)
            self._remove_files(item)

    # ---- querying ----------------------------------------------------
    def search(self, kind="all", query=""):
        q = query.strip().lower()
        out = []
        for item in self.items:
            if kind == "pinned" and not item["pinned"]:
                continue
            if kind in ("text", "link", "image") and item["kind"] != kind:
                continue
            if q and (item["kind"] == "image" or q not in item["content"].lower()):
                continue
            out.append(item)
        return out
