from src.utils import format_edit_status


def test_format_edit_status():
    assert format_edit_status('kaelin', 'title') == '🖊 kaelin is editing title'
    assert format_edit_status('', 'title') == ''

if __name__ == '__main__':
    import pytest
    pytest.main([__file__])
