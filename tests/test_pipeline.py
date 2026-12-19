import csv
import io
from pathlib import Path

import pytest

from core.engine import encode, read, scan, transform, verify


@pytest.mark.parametrize(
    "v,k,w",
    [
        ("9876543210", "Mobile", "XXXXXX3210"),
        ("+91-91234-56789", "Mobile", "+XX-XXXXX-X6789"),
        ("91234 56789", "Mobile", "XXXXX X6789"),
        ("919876543210", "Mobile", "XXXXXXXX3210"),
        ("987-654-3210", "Mobile", "XXX-XXX-3210"),
        ("Person+dev@mail.example.org", "Email", "PXXXXXXXXX@mail.example.org"),
        ("a@x.net", "Email", "X@x.net"),
        ("QWERT1234Z", "PAN", "XXXXX1234X"),
        ("2345 6789 1234", "Aadhaar-style", "XXXX XXXX 1234"),
        ("3421-6789-0123", "Aadhaar-style", "XXXX-XXXX-0123"),
        ("342167890123", "Aadhaar-style", "XXXXXXXX0123"),
    ],
)
def test_mask(v, k, w):
    s = read(("Phone\n" + v).encode())
    fs = scan(s)
    assert [f.kind for f in fs] == [k]
    out, _ = verify(s, encode(s, transform(s, fs)), fs)
    assert out.data.iat[0, 0] == w
    assert s.data.iat[0, 0] == v


@pytest.mark.parametrize(
    "v",
    [
        "1",
        "000001",
        "NULL",
        "NA",
        "N/A",
        "1e10",
        "mail@",
        "a..b@example.org",
        "abc@xyz",
        "987654321",
        "99999999999999",
        "XXXXXX3210",
        "23.45",
        "2026-01-02",
    ],
)
def test_clean(v):
    s = read(("Text\n" + v).encode())
    assert not scan(s)
    assert read(encode(s, s.data)).data.iat[0, 0] == v


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"A,,B\n1,2,3",
        b"A,B\n2",
        b'A\n"oops',
        b"A\n\x00",
        b"A\n\xff",
        b"x" * 10485761,
    ],
)
def test_bad(raw):
    with pytest.raises(ValueError):
        read(raw)


@pytest.mark.parametrize("sep", [",", ";", "\t"])
@pytest.mark.parametrize("full", [True, False])
def test_roundtrip(sep, full):
    rows = [
        ["A", "A", "B", "C"],
        ["001", 'ప్రియ,\n"yes"', "", "Send a@b.co / 9876543210 or a@b.co."],
    ]
    buf = io.StringIO()
    csv.writer(buf, delimiter=sep).writerows(rows)
    s = read(buf.getvalue().encode("utf-8-sig"))
    fs = scan(s)
    assert len(fs) == 3
    chosen = [fs[1], fs[2]]
    out = encode(s, transform(s, chosen, full))
    verify(s, out, chosen, full)
    rows[1][-1] = "Send a@b.co / " + (
        "[REDACTED] or [REDACTED]." if full else "XXXXXX3210 or X@b.co."
    )
    assert list(csv.reader(io.StringIO(out.decode("utf-8-sig")), delimiter=sep)) == rows
    with pytest.raises(ValueError):
        verify(s, buf.getvalue().encode(), chosen, full)


def test_context():
    fs = scan(read(b"Order_id,Remarks\n9876543210,Call 9876543210"))
    assert [f.review for f in fs] == [True, False]


def test_header():
    assert read(b"One,Two").data.shape == (0, 2)


def test_large():
    s = read(Path("samples/performance_1000.csv").read_bytes())
    fs = scan(s)
    assert len(s.data) == 1000 and len(fs) == 960
    out, _ = verify(s, encode(s, transform(s, fs)), fs)
    assert out.data.iloc[:, :3].equals(s.data.iloc[:, :3])
