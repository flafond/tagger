import pytest


@pytest.mark.parametrize('tag_name,as_expected',
[
    ('album'       , True),
    ('artist'      , True),
    ('comment'     , True),
    ('date'        , True),
    ('genre'       , True),
    ('rating'      , True),
    ('title'       , True),
    ('tool name'   , True),
    ('tool version', True),
    ('bogus'       , False),
])  # fmt: skip
def test_tagger_core_names(tag_name: str, as_expected: bool, default_tagger):
    tagger = default_tagger
    assert len(tagger.core_tag_names) > 0
    assert (tag_name in tagger.core_tag_names) is as_expected
