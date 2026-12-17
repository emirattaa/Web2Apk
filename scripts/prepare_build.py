#!/usr/bin/env python3
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

MIPMAPS = {
    "mipmap-mdpi": 48,
    "mipmap-hdpi": 72,
    "mipmap-xhdpi": 96,
    "mipmap-xxhdpi": 144,
    "mipmap-xxxhdpi": 192,
}

ALLOWED_ORIENTATIONS = {"unspecified", "portrait", "landscape"}


def sanitize_package_name(raw: str) -> str:
    pkg = (raw or "").strip().lower()
    if re.fullmatch(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+", pkg):
        return pkg
    cleaned = re.sub(r"[^a-z0-9]", "", pkg)
    if not cleaned or not cleaned[0].isalpha():
        cleaned = "app" + cleaned
    return f"com.html2apk.{cleaned[:32]}"


def sanitize_hex_color(raw: str) -> str:
    val = (raw or "").strip()
    if re.fullmatch(r"#[0-9a-fA-F]{6}", val):
        return val.upper()
    return "#0C0F0E"


def sanitize_version_name(raw: str) -> str:
    val = re.sub(r"[^0-9A-Za-z._-]", "", (raw or "").strip())
    return val[:24] if val else "1.0.0"


def sanitize_filename(raw: str) -> str:
    tr_map = str.maketrans("çğıöşüÇĞİÖŞÜ ", "cgiosuCGIOSU-")
    val = (raw or "uygulama").translate(tr_map)
    val = re.sub(r"[^a-zA-Z0-9_-]", "", val)
    val = re.sub(r"-+", "-", val).strip("-_")
    return (val or "uygulama").lower()[:40]


def xml_escape_android(text: str) -> str:
    escaped = escape(text)
    escaped = escaped.replace("'", "\\'").replace('"', '\\"')
    return escaped


def generate_icons(icon_src: Path, res_dir: Path) -> None:
    if not icon_src.exists():
        print("Ozel ikon yok, varsayilan ikon kullanilacak.")
        return

    # Try Pillow first
    try:
        from PIL import Image, ImageDraw

        with Image.open(icon_src) as im:
            im = im.convert("RGBA")
            w, h = im.size
            side = min(w, h)
            left = (w - side) // 2
            top = (h - side) // 2
            square = im.crop((left, top, left + side, top + side))

            for folder, sz in MIPMAPS.items():
                out_dir = res_dir / folder
                out_dir.mkdir(parents=True, exist_ok=True)
                resized = square.resize((sz, sz), Image.Resampling.LANCZOS)
                resized.save(out_dir / "ic_launcher.png", "PNG")

                mask = Image.new("L", (sz, sz), 0)
                draw = ImageDraw.Draw(mask)
                draw.ellipse((0, 0, sz - 1, sz - 1), fill=255)
                round_img = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
                round_img.paste(resized, (0, 0), mask)
                round_img.save(out_dir / "ic_launcher_round.png", "PNG")
        print("Ikonlar Pillow ile olusturuldu.")
        return
    except Exception as exc:
        print(f"Pillow kullanilamadi ({exc}), ImageMagick deneniyor...")

    # Fallback to ImageMagick (preinstalled on ubuntu-latest)
    convert_bin = shutil.which("convert") or shutil.which("magick")
    if convert_bin:
        for folder, sz in MIPMAPS.items():
            out_dir = res_dir / folder
            out_dir.mkdir(parents=True, exist_ok=True)
            sq_path = out_dir / "ic_launcher.png"
            rd_path = out_dir / "ic_launcher_round.png"
            subprocess.run(
                [
                    convert_bin,
                    str(icon_src),
                    "-resize",
                    f"{sz}x{sz}^",
                    "-gravity",
                    "center",
                    "-extent",
                    f"{sz}x{sz}",
                    str(sq_path),
                ],
                check=True,
            )
            shutil.copy2(sq_path, rd_path)
        print("Ikonlar ImageMagick ile olusturuldu.")
        return

    print("Uyari: Ikon yeniden boyutlandirma araci bulunamadi, varsayilan ikon korundu.")


def main() -> None:
    build_id = os.environ.get("BUILD_ID", "").strip()
    if not re.fullmatch(r"[a-zA-Z0-9_-]{3,64}", build_id):
        print(f"Gecersiz BUILD_ID: {build_id}", file=sys.stderr)
        sys.exit(1)

    repo_root = Path.cwd()
    job_dir = repo_root / "jobs" / build_id
    config_path = job_dir / "config.json"
    html_path = job_dir / "index.html"
    icon_path = job_dir / "icon.png"

    if not config_path.exists() or not html_path.exists():
        print(f"Derleme dosyalari bulunamadi: {job_dir}", file=sys.stderr)
        sys.exit(1)

    cfg = json.loads(config_path.read_text(encoding="utf-8"))

    app_name = (cfg.get("appName") or "HTML Uygulamam").strip()[:50] or "HTML Uygulamam"
    package_name = sanitize_package_name(cfg.get("packageName", ""))
    version_name = sanitize_version_name(cfg.get("versionName", "1.0.0"))
    try:
        version_code = max(1, min(999999, int(cfg.get("versionCode", 1))))
    except (ValueError, TypeError):
        version_code = 1

    fullscreen = bool(cfg.get("fullscreen", False))
    status_bar_color = sanitize_hex_color(cfg.get("statusBarColor", "#0C0F0E"))
    orientation = cfg.get("orientation", "unspecified")
    if orientation not in ALLOWED_ORIENTATIONS:
        orientation = "unspecified"

    template_dir = repo_root / "android-template"
    assets_dir = template_dir / "app/src/main/assets"
    res_dir = template_dir / "app/src/main/res"

    # 1. Copy HTML
    assets_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(html_path, assets_dir / "index.html")

    # 2. Write strings.xml
    strings_xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        "<resources>\n"
        f'    <string name="app_name">{xml_escape_android(app_name)}</string>\n'
        "</resources>\n"
    )
    (res_dir / "values/strings.xml").write_text(strings_xml, encoding="utf-8")

    # 3. Write styles.xml with matching window background
    styles_xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        "<resources>\n"
        '    <style name="AppTheme" parent="android:Theme.DeviceDefault.NoActionBar">\n'
        f'        <item name="android:windowBackground">{status_bar_color}</item>\n'
        "    </style>\n"
        "</resources>\n"
    )
    (res_dir / "values/styles.xml").write_text(styles_xml, encoding="utf-8")

    # 4. Write build-config.properties
    props = (
        f"applicationId={package_name}\n"
        f"versionCode={version_code}\n"
        f"versionName={version_name}\n"
        f"fullscreen={'true' if fullscreen else 'false'}\n"
        f"statusBarColor={status_bar_color}\n"
        f"orientation={orientation}\n"
    )
    (template_dir / "build-config.properties").write_text(props, encoding="utf-8")

    # 5. Process optional icon
    generate_icons(icon_path, res_dir)

    # 6. Export values to GITHUB_ENV
    safe_filename = sanitize_filename(app_name)
    github_env = os.environ.get("GITHUB_ENV")
    env_lines = [
        f"APP_NAME={app_name}",
        f"PACKAGE_NAME={package_name}",
        f"VERSION_NAME={version_name}",
        f"SAFE_FILENAME={safe_filename}",
    ]
    if github_env:
        with open(github_env, "a", encoding="utf-8") as fh:
            for line in env_lines:
                fh.write(line + "\n")

    print("Hazirlik tamamlandi:", json.dumps({
        "appName": app_name,
        "packageName": package_name,
        "versionName": version_name,
        "versionCode": version_code,
        "fullscreen": fullscreen,
        "statusBarColor": status_bar_color,
        "orientation": orientation,
        "safeFilename": safe_filename,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
