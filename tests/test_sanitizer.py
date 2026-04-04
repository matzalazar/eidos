from eidos.sanitizer import sanitize


def test_sanitize_accents():
    assert sanitize("Módulo Nº3") == "Modulo_No3"
    assert sanitize("ñandú") == "nandu"


def test_sanitize_punctuation():
    assert sanitize("hello  world!!!") == "hello_world"
    assert sanitize("Semana 16-03") == "Semana_16-03"


def test_sanitize_length():
    long_name = "a" * 100
    assert sanitize(long_name, max_length=10) == "a" * 10


def test_sanitize_empty():
    assert sanitize("") == "untitled"
    assert sanitize("!!!") == "untitled"
