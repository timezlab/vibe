from pager import page_count


def test_page_count_rounds_up():
    assert page_count(25) == 3
