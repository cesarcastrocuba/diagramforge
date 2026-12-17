"""Platform N 20c: a raster diagram read as a draft (R14-R16).

The picture is a DocForge export with its source left out, so the expected
answer is known. The accuracy over the whole corpus is measured by
``tests/recognition_corpus.py``; these tests pin the behaviour on one image.
"""

from __future__ import annotations


from diagramforge.recognise import with_confidence



def test_confidence_comments_follow_each_element_and_relation():
    text = "type: c4-container\nelements:\n  - id: a\n    label: A\n  - id: b\n    label: B\nrelations:\n  - from: a\n    to: b\n"
    out = with_confidence(text, {"element:a": 92.4, "element:b": 61.0, "relation:0": None})

    assert "  - id: a\n    # confidence: 92%\n" in out
    assert "  - id: b\n    # confidence: 61%\n" in out
    assert "  - from: a\n    # confidence: shape only\n" in out
