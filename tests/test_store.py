import tempfile
from PIL import Image
from clipstash.store import Store


def make():
    return Store(root=tempfile.mkdtemp(), max_items=3)


def test_text_and_link_kinds():
    s = make()
    assert s.add_text("hello")["kind"] == "text"
    assert s.add_text("https://example.com")["kind"] == "link"
    assert s.add_text("   ") is None


def test_dedup_moves_to_top():
    s = make()
    s.add_text("a"); s.add_text("b"); s.add_text("a")
    assert [i["content"] for i in s.items] == ["a", "b"]


def test_trim_keeps_pinned():
    s = make()
    first = s.add_text("keep")
    s.toggle_pin(first["id"])
    for n in range(6):
        s.add_text(f"x{n}")
    texts = [i["content"] for i in s.items]
    assert "keep" in texts and len([i for i in s.items if not i["pinned"]]) == 3


def test_images_and_persistence():
    s = make()
    item = s.add_image(Image.new("RGB", (4, 4), "red"))
    assert s.image_path(item).exists()
    again = Store(root=s.root)
    assert again.items[0]["kind"] == "image"
    s.delete(item["id"])
    assert not s.image_path(item).exists()


def test_search_and_filters():
    s = make()
    s.add_text("Python rocks"); s.add_text("https://a.com")
    assert len(s.search("link")) == 1
    assert len(s.search("all", "python")) == 1
