from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import tempfile


def _find_node() -> str:
    executable = shutil.which("node") or shutil.which("node.exe")
    if not executable:
        raise RuntimeError("Node.js is required to run the bundled Chromium PDF renderer")
    return executable


def render_pdf(html: str, output_path: Path, assets_dir: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    renderer = Path(__file__).with_name("render_pdf.mjs")
    with tempfile.TemporaryDirectory(prefix="xlsx-to-receipt-") as temporary_dir:
        work_dir = Path(temporary_dir)
        html_path = work_dir / "receipt.html"
        html_path.write_text(html, encoding="utf-8")
        shutil.copy2(assets_dir / "source-receipt-logo.png", work_dir / "source-receipt-logo.png")
        result = subprocess.run(
            [_find_node(), str(renderer), str(html_path), str(output_path)],
            capture_output=True, text=True, timeout=60, check=False,
        )
        if result.returncode != 0 or not output_path.exists():
            message = (result.stderr or result.stdout or "No PDF was produced").strip()
            raise RuntimeError(f"Chromium failed to render {output_path.name}: {message}")
