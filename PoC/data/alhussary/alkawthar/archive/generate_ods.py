import copy
import csv
import os
import re
import subprocess
import warnings
import zipfile
from pathlib import Path

from lxml import etree

track_name = "alkawthar"

txt_path = Path(f"./{track_name}_phonemes.txt")
mp3_path = Path(f"./{track_name}.mp3")
template_path = Path("../../../templates/phoneme_labels_template.ods")
output_ods = Path(f"./{track_name}_phonemes.ods")
output_dir = mp3_path.parent / "phoneme_audios"

NS = {
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
}


def q(name: str) -> str:
    prefix, local = name.split(":")
    return f"{{{NS[prefix]}}}{local}"


ROW = q("table:table-row")
CELLS = (q("table:table-cell"), q("table:covered-table-cell"))
ROW_REPEAT = q("table:number-rows-repeated")
COL_REPEAT = q("table:number-columns-repeated")


def sanitize_label(label: str) -> str:
    # Keep letters, numbers, underscores, and hyphens; replace other characters with '_'
    return re.sub(r"[^A-Za-z0-9_-]", "_", label.strip())


def audio_filename(phoneme_id: int, label: str) -> str:
    return f"{phoneme_id:03d}_{label}.mp3"


def read_segments() -> list[tuple[int, str, float, float]]:
    segments = []
    with open(txt_path, mode="r", encoding="utf-8") as infile:
        for row in csv.reader(infile, delimiter="\t"):
            if len(row) < 3:
                continue
            segments.append(
                (
                    len(segments) + 1,
                    sanitize_label(row[2]),
                    float(row[0]),
                    float(row[1]),
                )
            )
    return segments


def extract_audio(segments) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    extracted = 0
    for phoneme_id, label, start, end in segments:
        if end <= start:
            print(f"Skipping row {phoneme_id} ({label}): end_time <= start_time")
            continue
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-ss",
                str(start),
                "-to",
                str(end),
                "-i",
                str(mp3_path),
                "-c:a",
                "libmp3lame",
                str(output_dir / audio_filename(phoneme_id, label)),
            ],
            check=True,
        )
        extracted += 1
    print(f"Done. Extracted {extracted} segments to {output_dir}")


def expand_cells(row) -> list:
    """One entry per column (ODS compresses identical neighbouring cells)."""
    cells = []
    for cell in row:
        if cell.tag not in CELLS:
            continue
        # The cap avoids expanding the huge run of empty cells at the end of a row
        for _ in range(min(int(cell.get(COL_REPEAT, "1")), 256)):
            single = copy.deepcopy(cell)
            single.attrib.pop(COL_REPEAT, None)
            cells.append(single)
    return cells


def cell_text(cell) -> str:
    return "".join(cell.itertext()).strip()


def column_letter(index: int) -> str:
    """0 -> A, 25 -> Z, 26 -> AA"""
    letters = ""
    index += 1
    while index:
        index, rem = divmod(index - 1, 26)
        letters = chr(ord("A") + rem) + letters
    return letters


def blank_cell(prototype):
    """Empty cell that keeps the style and dropdown/validation of the prototype."""
    cell = etree.Element(q("table:table-cell"))
    if prototype is not None:
        for attr in (q("table:style-name"), q("table:content-validation-name")):
            if prototype.get(attr) is not None:
                cell.set(attr, prototype.get(attr))
    return cell


def set_value(cell, value) -> None:
    if isinstance(value, (int, float)):
        cell.set(q("office:value-type"), "float")
        cell.set(q("office:value"), str(value))
    else:
        cell.set(q("office:value-type"), "string")
    etree.SubElement(cell, q("text:p")).text = str(value)


def set_play_formula(cell, path_ref: str) -> None:
    # ODF syntax: "of:" prefix, [.J2] references and ";" between arguments.
    # No cached value is stored, so LibreOffice computes the cell on load.
    cell.set(
        q("table:formula"),
        'of:=HYPERLINK("vnd.sun.star.script:Standard.Module1.PlayFromLink'
        f'?language=Basic&location=document&path=" & [.{path_ref}]; "▶ Play")',
    )


def fill_sheet(content: bytes, segments) -> bytes:
    root = etree.fromstring(content)
    table = root.find(".//office:spreadsheet/table:table", NS)  # first sheet
    rows = list(table.iter(ROW))

    header_row = rows[0]
    header = [cell_text(c) for c in expand_cells(header_row)]
    while header and not header[-1]:
        header.pop()
    col = {name: i for i, name in enumerate(header) if name}

    required = [
        "phoneme_id",
        "phoneme_hint",
        "start_time",
        "end_time",
        "audio_path",
        "play_button",
    ]
    missing = [name for name in required if name not in col]
    if missing:
        raise ValueError(f"Template is missing columns: {missing}")

    # Row 2 of the template (if any) provides the styles for the data rows
    prototype_row = rows[1] if len(rows) > 1 else None
    prototype = expand_cells(prototype_row) if prototype_row is not None else []

    new_rows = []
    for row_number, (phoneme_id, label, start, end) in enumerate(segments, start=2):
        audio = output_dir / audio_filename(phoneme_id, label)
        values = {
            "phoneme_id": phoneme_id,
            "phoneme_hint": label,
            "start_time": start,
            "end_time": end,
            "audio_path": Path(
                os.path.relpath(audio, start=output_ods.parent)
            ).as_posix(),
        }
        row = etree.Element(ROW)
        if prototype_row is not None and prototype_row.get(q("table:style-name")):
            row.set(q("table:style-name"), prototype_row.get(q("table:style-name")))
        for i, name in enumerate(header):
            cell = blank_cell(prototype[i] if i < len(prototype) else None)
            if name in values:
                set_value(cell, values[name])
            elif name == "play_button":
                set_play_formula(
                    cell, f"{column_letter(col['audio_path'])}{row_number}"
                )
            row.append(cell)
        new_rows.append(row)

    # Replace everything below the header
    for old in rows[1:]:
        old.getparent().remove(old)

    parent = header_row.getparent()
    if parent.tag == q("table:table-header-rows"):
        anchor, parent = parent, parent.getparent()
    else:
        anchor = header_row
    position = parent.index(anchor) + 1
    parent[position:position] = new_rows

    return etree.tostring(root, xml_declaration=True, encoding="UTF-8")


def build_ods(segments) -> None:
    if output_ods.exists():
        warnings.warn(
            f"Output file already exists and will not be overwritten: {output_ods}"
        )
        return
    output_ods.parent.mkdir(parents=True, exist_ok=True)
    # Copy every entry of the template (macros included); only content.xml changes
    with zipfile.ZipFile(template_path) as src:
        entries = [(info, src.read(info)) for info in src.infolist()]
    entries = [
        (info, fill_sheet(data, segments) if info.filename == "content.xml" else data)
        for info, data in entries
    ]
    with zipfile.ZipFile(output_ods, "w") as dst:
        for info, data in entries:
            dst.writestr(
                info, data
            )  # keeps order and compression ("mimetype" stays first)
    print(f"Successfully generated {output_ods}")


if __name__ == "__main__":
    segments = read_segments()
    extract_audio(segments)
    build_ods(segments)
