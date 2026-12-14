"""Static checks verifying JS DOM construction safety and CSS accessibility."""

from __future__ import annotations

import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_js_files_do_not_assign_raw_innerhtml():
    for fname in ("bug_form.js", "reproduction_steps.js", "evidence_preview.js"):
        src = (ROOT / "static" / "js" / fname).read_text(encoding="utf-8")
        assert ".innerHTML =" not in src

def test_style_css_defines_focus_visible_and_base_csrf():
    css = (ROOT / 'static' / 'css' / 'style.css').read_text(encoding='utf-8')
    assert ':focus-visible' in css
    base = (ROOT / 'templates' / 'base.html').read_text(encoding='utf-8')
    assert 'csrf_token' in base
