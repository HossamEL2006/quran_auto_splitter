"""Creates the labeling sheet of a track, and exports it to CSV once it is filled in."""

import copy
import csv
import re
import subprocess
import zipfile
from pathlib import Path

import pandas as pd
from lxml import etree

CLIPS_DIR_NAME = "phoneme_audios"

LABEL_COLUMNS = ["letter", "harakah", "madd"]
CSV_COLUMNS = [
    "phoneme_id",
    "phoneme_hint",
    "start_time",
    "end_time",
    "prev_heared_letter_or_harakah",
    *LABEL_COLUMNS,
    "next_heared_letter_or_harakah",
    "audio_path",
    "additional_notes",
    "segmented_by",
    "segmentation_reviewer",
    "labeled_by",
    "labeling_reviewer",
]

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
COL_REPEAT = q("table:number-columns-repeated")


def sanitize_label(label: str) -> str:
    # Keep letters, numbers, underscores, and hyphens; replace other characters with '_'
    return re.sub(r"[^A-Za-z0-9_-]", "_", label.strip())


def audio_filename(phoneme_id: int, label: str) -> str:
    return f"{phoneme_id:03d}_{label}.mp3"


def read_segments(txt_path: Path) -> list[tuple[int, str, float, float]]:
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
    if not segments:
        raise ValueError(f"No labels found in {txt_path}")
    return segments


def extract_audio(segments, mp3_path: Path, output_dir: Path) -> None:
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
        values = {
            "phoneme_id": phoneme_id,
            "phoneme_hint": label,
            "start_time": start,
            "end_time": end,
            "audio_path": f"{CLIPS_DIR_NAME}/{audio_filename(phoneme_id, label)}",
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


def build_ods(segments, template_path: Path, output_ods: Path) -> None:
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


def generate_labeling_sheet(
    txt_path: Path, mp3_path: Path, template_path: Path, output_ods: Path
) -> None:
    # Checked before cutting the clips, which would no longer match an older sheet
    if output_ods.exists():
        raise FileExistsError(f"{output_ods} already exists")
    segments = read_segments(txt_path)
    extract_audio(segments, mp3_path, output_ods.parent / CLIPS_DIR_NAME)
    build_ods(segments, template_path, output_ods)


def export_csv(ods_path: Path, output_csv: Path) -> None:
    if output_csv.exists():
        raise FileExistsError(f"{output_csv} already exists")

    df = pd.read_excel(ods_path, engine="odf")
    df.columns = [str(col).strip() for col in df.columns]
    missing = [name for name in CSV_COLUMNS if name not in df.columns]
    if missing:
        raise ValueError(f"Missing columns in {ods_path}: {missing}")
    df = df[CSV_COLUMNS].dropna(how="all")

    unlabeled = df.loc[df[LABEL_COLUMNS].isna().all(axis=1), "phoneme_id"]
    if not unlabeled.empty:
        ids = ", ".join(str(phoneme_id) for phoneme_id in unlabeled)
        raise ValueError(f"{len(unlabeled)} phonemes have no label yet: {ids}")

    df.to_csv(output_csv, index=False, encoding="utf-8")
    print(f"Successfully generated {output_csv}")
