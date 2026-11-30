"""S44: file đường và kịch bản khớp bộ sinh `eval.s44`; mọi biến thể nạp được với nhãn và mã đúng."""

from eval import labels, loader, openx, s44


def test_files_match_the_generator():
    stale = [p.name for p, text in s44.files().items() if not p.is_file() or p.read_text(encoding="utf-8") != text]
    assert not stale, f"chạy python3 -m eval.s44: {stale}"


def test_every_variant_loads_with_its_id_and_label():
    assert "l" not in s44.variants()  # Mã l để trống, không dùng lại.
    anchors = openx.anchors(s44.SCENARIOS / "S44.xosc")
    assert set(anchors) == set(s44.variants())
    for letter in anchors:
        sc = loader.load("S44", letter)
        assert sc.name == f"S44{letter}" and sc.junction is not None
        assert labels.of(sc)["expected"] == "drive"
