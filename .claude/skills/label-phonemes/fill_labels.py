"""Writes labels into the labeling sheet of a track. Run from PoC/:

uv run python ../.claude/skills/label-phonemes/fill_labels.py <reciter>/<track> <labels.tsv> "<labeled by>"

The labels file has one tab-separated line per segment, with "-" for an empty value:
phoneme_id  phoneme_hint  letter  harakah  madd  [additional_notes]
"""

import os
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, os.getcwd())
from labeling_sheet import NS, ROW, blank_cell, cell_text, etree, expand_cells, set_value

# Same vocabulary as validate.py
LETTERS = set(
    "baa taa thaa jim 7aa khaa dal thal raa zay sin shin sad dad Taa Daa 3in ghin "
    "faa 9af kaf lam mim non haa waw yaa hamzah".split()
)
HARAKAT = {"fathah", "dammah", "kasrah", "sokon", "sokon (shaddah)", "silence (shaddah)"}
MADD_LETTERS = {"alif", "waw", "yaa"}
FILLED_COLUMNS = ["letter", "harakah", "madd", "additional_notes", "labeled_by"]


def read_labels(path: Path) -> list[dict]:
    labels = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        values = ["" if value.strip() == "-" else value.strip() for value in line.split("\t")]
        if len(values) not in (5, 6):
            raise ValueError(f"Expected 5 or 6 values: {line!r}")
        phoneme_id, hint, letter, harakah, madd = values[:5]
        for value, allowed in ((letter, LETTERS), (harakah, HARAKAT), (madd, MADD_LETTERS)):
            if value and value not in allowed:
                raise ValueError(f"Row {phoneme_id}: unknown label {value!r}")
        if not (letter or harakah or madd):
            raise ValueError(f"Row {phoneme_id} has no label")
        if harakah and madd:
            raise ValueError(f"Row {phoneme_id} has both a harakah and a madd")
        labels.append(
            {
                "phoneme_id": phoneme_id,
                "phoneme_hint": hint,
                "letter": letter,
                "harakah": harakah,
                "madd": madd,
                "additional_notes": values[5] if len(values) == 6 else "",
            }
        )
    return labels


def fill_content(content: bytes, labels: list[dict], labeled_by: str) -> bytes:
    root = etree.fromstring(content)
    table = root.find(".//office:spreadsheet/table:table", NS)
    header_row, *rows = table.iter(ROW)
    header = [cell_text(cell) for cell in expand_cells(header_row)]
    column = {name: header.index(name) for name in ["phoneme_id", "phoneme_hint", *FILLED_COLUMNS]}

    filled = 0
    for row in rows:
        cells = expand_cells(row)
        cells += [blank_cell(None) for _ in range(len(header) - len(cells))]
        text = {name: cell_text(cells[i]) for name, i in column.items()}
        if not text["phoneme_id"]:
            continue
        if filled == len(labels):
            raise ValueError(f"No label for segment {text['phoneme_id']}")
        label = {**labels[filled], "labeled_by": labeled_by}
        for name in ("phoneme_id", "phoneme_hint"):
            if text[name] != label[name]:
                raise ValueError(f"The sheet has {name} {text[name]!r}, the labels {label[name]!r}")
        for name in FILLED_COLUMNS:
            if text[name]:
                raise ValueError(f"Segment {text['phoneme_id']} already has a value in {name}")
            if label[name]:
                set_value(cells[column[name]], label[name])
        row[:] = cells
        filled += 1
    if filled != len(labels):
        raise ValueError(f"{len(labels)} labels for {filled} segments")
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8")


def main(track: str, labels_path: str, labeled_by: str) -> None:
    track_dir = Path("data") / track
    ods_path = track_dir / f"{track_dir.name}_phonemes.ods"
    if (track_dir / f".~lock.{ods_path.name}#").exists():
        raise RuntimeError(f"Close {ods_path.name} in LibreOffice first")
    labels = read_labels(Path(labels_path))

    with zipfile.ZipFile(ods_path) as src:
        entries = [(info, src.read(info)) for info in src.infolist()]
    entries = [
        (info, fill_content(data, labels, labeled_by) if info.filename == "content.xml" else data)
        for info, data in entries
    ]
    temp_path = ods_path.with_suffix(".ods.tmp")
    with zipfile.ZipFile(temp_path, "w") as dst:
        for info, data in entries:
            dst.writestr(info, data)
    temp_path.replace(ods_path)
    print(f"Labeled {len(labels)} segments in {ods_path}")


if __name__ == "__main__":
    main(*sys.argv[1:])
