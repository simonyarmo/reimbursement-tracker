import struct
import zlib
import pytest
from pathlib import Path
from export.pdf_exporter import generate_report
import constants


def _make_tiny_png(path: Path) -> None:
    """Write a valid 1×1 white RGB PNG to path."""
    def chunk(name: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(name + data) & 0xFFFFFFFF
        return struct.pack('>I', len(data)) + name + data + struct.pack('>I', crc)

    ihdr = struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0)
    raw = b'\x00\xff\xff\xff'  # filter byte + 1 white RGB pixel
    idat = zlib.compress(raw)
    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', ihdr)
           + chunk(b'IDAT', idat)
           + chunk(b'IEND', b''))
    path.write_bytes(png)


_SAMPLE_TRIPS = [
    {
        "id": 1,
        "start_date": "2026-06-01",
        "end_date": "2026-06-02",
        "travel": {
            "legs": [{"from_city": "Dallas, TX", "to_city": "Houston, TX", "miles": 251}],
            "roundtrip": True,
            "total_miles": 502.0,
            "rate": 0.70,
            "total_amt": 351.40,
        },
        "food": [
            {"entry_date": "2026-06-01", "breakfast": True, "lunch": True,
             "dinner": True, "incidentals": True, "day_total": 80.0},
        ],
        "hotel": {
            "hotel_name": "Marriott Houston",
            "total_cost": 189.00,
            "receipt_file": None,
            "no_receipt": True,
        },
    }
]


def test_generate_report_creates_valid_pdf(tmp_path):
    out = tmp_path / "Reimbursements_June_2026.pdf"
    generate_report(_SAMPLE_TRIPS, out)
    assert out.exists()
    assert out.stat().st_size > 100
    assert out.read_bytes()[:4] == b'%PDF'


def test_empty_trips_produces_pdf(tmp_path):
    out = tmp_path / "Reimbursements_2026.pdf"
    generate_report([], out)
    assert out.exists()
    assert out.read_bytes()[:4] == b'%PDF'


def test_no_travel_no_hotel_trip(tmp_path):
    trips = [{
        "id": 2, "start_date": "2026-06-05", "end_date": "2026-06-05",
        "travel": None,
        "food": [{"entry_date": "2026-06-05", "breakfast": True, "lunch": False,
                  "dinner": False, "incidentals": False, "day_total": 20.0}],
        "hotel": None,
    }]
    out = tmp_path / "report.pdf"
    generate_report(trips, out)
    assert out.read_bytes()[:4] == b'%PDF'


def test_receipt_file_none_does_not_raise(tmp_path):
    trips = [{
        "id": 3, "start_date": "2026-06-10", "end_date": "2026-06-10",
        "travel": None, "food": [],
        "hotel": {"hotel_name": "Hilton", "total_cost": 150.0,
                  "receipt_file": None, "no_receipt": True},
    }]
    out = tmp_path / "report.pdf"
    generate_report(trips, out)
    assert out.read_bytes()[:4] == b'%PDF'


def test_missing_receipt_file_on_disk_skipped(tmp_path, monkeypatch):
    monkeypatch.setattr(constants, "RECEIPTS_DIR", tmp_path)
    trips = [{
        "id": 4, "start_date": "2026-06-15", "end_date": "2026-06-15",
        "travel": None, "food": [],
        "hotel": {"hotel_name": "Hilton", "total_cost": 150.0,
                  "receipt_file": "nonexistent.jpg", "no_receipt": False},
    }]
    out = tmp_path / "report.pdf"
    generate_report(trips, out)
    assert out.read_bytes()[:4] == b'%PDF'


def test_receipt_image_embedded(tmp_path, monkeypatch):
    monkeypatch.setattr(constants, "RECEIPTS_DIR", tmp_path)
    receipt = tmp_path / "receipt_1.png"
    _make_tiny_png(receipt)
    trips = [{
        "id": 5, "start_date": "2026-06-20", "end_date": "2026-06-20",
        "travel": None, "food": [],
        "hotel": {"hotel_name": "Marriott", "total_cost": 200.0,
                  "receipt_file": "receipt_1.png", "no_receipt": False},
    }]
    out = tmp_path / "report.pdf"
    generate_report(trips, out)
    assert out.read_bytes()[:4] == b'%PDF'
    assert out.stat().st_size > 1000
