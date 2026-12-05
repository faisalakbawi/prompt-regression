import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from assertions import check

def test_contains(): assert check("hello world", {"type": "contains", "value": "world"})[0]
def test_not_contains(): assert check("hello", {"type": "not_contains", "value": "x"})[0]
def test_regex(): assert check("id is 1234", {"type": "regex", "value": r"\d{4}"})[0]
def test_exact(): assert check(" 42 ", {"type": "exact", "value": "42"})[0]
def test_exact_fail(): assert not check("42!", {"type": "exact", "value": "42"})[0]
def test_json_valid_with_wrapping(): assert check('Sure! {"answer": "yes"} done', {"type": "json_valid"})[0]
def test_json_invalid(): assert not check('{"answer": ', {"type": "json_valid"})[0]
def test_json_keys(): assert check('{"answer": "x", "lang": "en"}', {"type": "json_keys", "value": ["answer", "lang"]})[0]
def test_json_keys_missing(): assert not check('{"answer": "x"}', {"type": "json_keys", "value": ["answer", "lang"]})[0]
def test_max_words(): assert check("one two three", {"type": "max_words", "value": 3})[0]
def test_max_words_fail(): assert not check("one two three four", {"type": "max_words", "value": 3})[0]
def test_unknown_type():
    import pytest
    with pytest.raises(ValueError): check("x", {"type": "nope"})
