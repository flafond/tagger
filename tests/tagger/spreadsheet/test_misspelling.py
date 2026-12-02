from tagger.misspelling import potential_misspellings


def test_spelling():
    assert potential_misspellings('fish', ['fish']) is None
    assert potential_misspellings('fiSH', ['fish']) is None
    assert potential_misspellings('fish', ['fisher', 'fish']) is None
    assert potential_misspellings('fish', ['fisher']) == ['fisher']
    assert potential_misspellings('FISH', ['fisher']) == ['fisher']
    assert potential_misspellings('fish', ['fisher', 'fishery', 'fishy']) == ['fishy', 'fisher', 'fishery']
    assert potential_misspellings('fish', ['fisher', 'catfish', 'fishery']) == ['fisher', 'fishery', 'catfish']
    assert potential_misspellings('fish', ['fisher', 'fishery', 'catfish', 'fishy']) == ['fishy', 'fisher', 'fishery']
    assert potential_misspellings('fish', ['not', 'even', 'close']) == []
    assert potential_misspellings('fish', ['not', 'even', 'close', 'catfish']) == ['catfish']