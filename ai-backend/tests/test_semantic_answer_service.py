import pytest
from services.semantic_answer_service import fragments, render

@pytest.mark.parametrize('language', ['en','ar'])
def test_verified_fragments(language):
    catalog = fragments(language)
    key = next(k for k in catalog if k.startswith('SPECIAL_ATTACK:'))
    assert '20' in render({'status':'answered','ids':[key]}, catalog, language)

@pytest.mark.parametrize('data', [{'status':'answered','ids':['invented']}, {'status':'answered','ids':[]}, {'status':'unfair','ids':['x']}, {'status':'answered','ids':['x','x']}, {'status':'answered','ids':[{}]}])
def test_invalid_selection(data):
    with pytest.raises(ValueError):
        render(data, {'x':'A rule.'}, 'en')

def test_fairness():
    assert 'cannot recommend' in render({'status':'unfair','ids':[]}, {}, 'en')
