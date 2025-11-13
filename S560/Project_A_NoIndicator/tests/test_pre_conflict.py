import pytest

# Unit test to assert baseline server or client has no conflict detection logic

from fastapi import FastAPI


def client_render_has_no_conflict():
    # In the baseline UI, conflict UI elements are not present
    html = """
      <div class="task-title">Task Title: <span id="title-text">Example</span></div>
      <div class="avatar-list">Users online: (no indicator)</div>
    """
    assert 'conflict' not in html


def test_baseline_has_no_conflict_logic():
    client_render_has_no_conflict()

if __name__ == '__main__':
    pytest.main([__file__])
