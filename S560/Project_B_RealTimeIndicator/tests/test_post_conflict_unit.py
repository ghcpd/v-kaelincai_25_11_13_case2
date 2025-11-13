import pytest
from src.app import ranges_overlap, detect_conflict, user_states


def test_ranges_overlap_true():
    a = {"start":5, "end":10}
    b = {"start":9, "end":14}
    assert ranges_overlap(a, b)


def test_ranges_overlap_false():
    a = {"start":2, "end":4}
    b = {"start":10, "end":14}
    assert not ranges_overlap(a, b)


def test_detect_conflict_simple():
    # setup user_states
    user_states.clear()
    user_states['maria'] = {'editing':'title', 'range': {'start':10, 'end':14}}
    user_states['kaelin'] = {'editing': 'title', 'range': {'start':6, 'end':11}}
    info = detect_conflict('kaelin', {'field':'title', 'range': {'start':6, 'end':11}})
    assert info['conflict'] is True

if __name__ == '__main__':
    pytest.main([__file__])
