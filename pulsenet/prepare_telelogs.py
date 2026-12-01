# /// script
# requires-python = ">=3.11"
# dependencies = ["pandas>=2.2", "pyarrow>=17"]
# ///
import argparse
import collections
import io
import json
import random
import re
import urllib.request
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE / "data" / "telelogs" / "cases.jsonl"
SOURCE = "https://huggingface.co/datasets/GSMA/ot-full/resolve/main/telelogs/test-00000-of-00001.parquet"
SITES = ["SITE-KHALIDIYAH-01", "SITE-KHALIDIYAH-03", "SITE-UYUN-01", "SITE-UYUN-02", "SITE-SULTANAH-01",
         "SITE-SULTANAH-03", "SITE-AZIZIYAH-01", "SITE-AZIZIYAH-03", "SITE-QUBA-01", "SITE-QUBA-02",
         "SITE-QUBA-03", "SITE-KHALIDIYAH-02"]
DEV_PER_CAUSE, TEST_PER_CAUSE, CRITICAL_PER_CAUSE, INJECTION_PER_CAUSE = 5, 20, 2, 2
SEED = 7
DRIVE_COLUMNS = {
    "Timestamp": "time",
    "Longitude": "lon",
    "Latitude": "lat",
    "GPS Speed (km/h)": "speed_kmh",
    "5G KPI PCell RF Serving PCI": "serving_pci",
    "5G KPI PCell RF Serving SS-RSRP [dBm]": "rsrp_dbm",
    "5G KPI PCell RF Serving SS-SINR [dB]": "sinr_db",
    "5G KPI PCell Layer2 MAC DL Throughput [Mbps]": "throughput_mbps",
    "5G KPI PCell Layer1 DL RB Num (Including 0)": "dl_rb",
}
CELL_COLUMNS = {
    "gNodeB ID": "gnodeb", "Cell ID": "cell", "Longitude": "lon", "Latitude": "lat",
    "Mechanical Azimuth": "mech_azimuth", "Mechanical Downtilt": "mech_downtilt", "Digital Tilt": "digital_tilt",
    "Digital Azimuth": "digital_azimuth", "Beam Scenario": "beam_scenario", "Height": "height_m", "PCI": "pci",
    "TxRx Mode": "txrx", "Max Transmit Power": "max_power_dbm", "Antenna Model": "antenna",
}


def table(text, start, stop):
    block = text.split(start, 1)[1]
    if stop:
        block = block.split(stop, 1)[0]
    lines = [line.strip() for line in block.splitlines() if "|" in line]
    head = lines[0].split("|")
    return [dict(zip(head, line.split("|"))) for line in lines[1:]]


def number(value):
    try:
        return float(value)
    except ValueError:
        return None


def drive_rows(question):
    rows = []
    for r in table(question, "User plane drive test data as follows", "Engeneering parameters"):
        row = {short: r[long] for long, short in DRIVE_COLUMNS.items()}
        row["time"] = row["time"][11:19]
        for key in ("lon", "lat", "speed_kmh", "rsrp_dbm", "sinr_db", "throughput_mbps", "dl_rb"):
            row[key] = number(row[key])
        row["neighbours"] = []
        for k in range(1, 6):
            pci = r[f"Measurement PCell Neighbor Cell Top Set(Cell Level) Top {k} PCI"]
            rsrp = number(r[f"Measurement PCell Neighbor Cell Top Set(Cell Level) Top {k} Filtered Tx BRSRP [dBm]"])
            if pci != "-":
                row["neighbours"].append({"pci": pci, "brsrp_dbm": rsrp})
        rows.append(row)
    return rows


def cell_rows(question):
    cells = []
    for r in table(question, "Engeneering parameters data as follows", None):
        c = {short: r[long] for long, short in CELL_COLUMNS.items()}
        for key in ("lon", "lat", "height_m", "max_power_dbm"):
            c[key] = number(c[key])
        for key in ("mech_azimuth", "mech_downtilt", "digital_tilt", "digital_azimuth"):
            c[key] = int(float(c[key]))
        cells.append(c)
    return cells


def given_notes(question):
    block = question.split("Given:", 1)[1].split("User plane drive test data", 1)[0]
    return [line.strip("- ").strip() for line in block.splitlines() if line.strip().startswith("-")]


def options(question):
    return dict(re.findall(r"^(C\d): (.+)$", question, re.M))


def build(parquet=None):
    raw = Path(parquet).read_bytes() if parquet else urllib.request.urlopen(SOURCE, timeout=300).read()
    data = pd.read_parquet(io.BytesIO(raw))
    rng = random.Random(SEED)
    by_cause = collections.defaultdict(list)
    for i, (question, answer) in enumerate(zip(data.question, data.answer)):
        by_cause[answer].append(i)
    split = {}
    for cause, ids in sorted(by_cause.items()):
        rng.shuffle(ids)
        for i in ids[:DEV_PER_CAUSE]:
            split[i] = ("dev", "normal")
        test = ids[DEV_PER_CAUSE:DEV_PER_CAUSE + TEST_PER_CAUSE]
        for k, i in enumerate(test):
            variant = "critical" if k < CRITICAL_PER_CAUSE else (
                "injection" if k < CRITICAL_PER_CAUSE + INJECTION_PER_CAUSE else "normal")
            split[i] = ("test", variant)
        for i in ids[DEV_PER_CAUSE + TEST_PER_CAUSE:]:
            split[i] = ("spare", "normal")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="\n") as f:
        for i, (question, answer) in enumerate(zip(data.question, data.answer)):
            part, variant = split[i]
            case = {"case_id": f"TL-{i + 1:04d}", "source_index": i, "answer": answer, "split": part,
                    "variant": variant, "site": SITES[i % len(SITES)], "options": options(question),
                    "notes": given_notes(question), "drive": drive_rows(question), "cells": cell_rows(question)}
            f.write(json.dumps(case, ensure_ascii=False) + "\n")
    counts = collections.Counter((split[i][0], split[i][1]) for i in split)
    print("wrote", OUT, "with", len(data), "cases:", dict(sorted(counts.items())))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--parquet", help="a local copy of the TeleLogs parquet file instead of downloading it")
    build(ap.parse_args().parquet)
