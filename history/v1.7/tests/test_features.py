from router8.data import load_rows, rows_in_split, NVIDIA_PATH
from router8.features import build_table, build_nv_class_table, scope_features
from pathlib import Path
import math
import pytest

def test_scope_features_keys_in_order():
    assert list(scope_features("hi").keys()) == ["log_word_n", "has_question", "scope_words"]

def test_scope_features_values():
    f = scope_features("Migrate the entire codebase to TypeScript?")
    assert f["log_word_n"] == pytest.approx(math.log1p(6))
    assert f["has_question"] == 1
    assert f["scope_words"] == 3  # migrate, entire, codebase

def test_scope_features_simple_message():
    f = scope_features("fix this typo")
    assert f["has_question"] == 0
    assert f["scope_words"] == 0

def test_build_table_one_row():
    rows = [
        {"message":"What is git?", "tier": 1}
    ]
    X, y = build_table(rows)
    
    assert X == [[3, 0, 1]]
    assert y == [1]
    
def test_build_table_train_rows():
    rows = load_rows()
    train_rows = rows_in_split(rows, "train")
    
    X, y = build_table(train_rows)
    
    assert len(X) == 549
    assert len(y) == 549
    
    for item in X:
        assert len(item) == 3
        
def test_nvidia_table_mine():
    rows = [{"id": "x", "split": "train", "tier": 2, "features": {"a": 1.0, "b": 2.0}}]
    X, y = build_nv_class_table(rows)
    assert X == [[1.0, 2.0]]
    assert y == [2]

def test_nvidia_table_real_train():
    rows = rows_in_split( load_rows(NVIDIA_PATH), "train" )
    
    X, y = build_nv_class_table(rows)
    
    assert len(X) == 549
    assert len(y) == 549
    
    for x in X:
        assert len(x) == 6
        