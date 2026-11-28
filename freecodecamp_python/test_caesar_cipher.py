from pathlib import Path
from runpy import run_path


module = run_path(str(Path(__file__).with_name("Caesar Cipher.py")))


def test_encrypt():
    assert module["encrypt"]("freeCodeCamp", 3) == "iuhhFrghFdps"


def test_decrypt():
    assert module["decrypt"]("iuhhFrghFdps", 3) == "freeCodeCamp"
