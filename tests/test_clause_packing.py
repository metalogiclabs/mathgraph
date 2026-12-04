import itertools,pytest
from mathgraph.clause_packing import validate_supports


def test_disjoint_obstructions_add_and_overlap_does_not():
    first=[(1,),(-1,)];second=[(2,),(-2,)]
    whole=first+second
    assert validate_supports(whole,[first,second])==2
    for support in ([first,first],[[(3,)]],[]):
        if support:
            with pytest.raises(ValueError):validate_supports(whole,support)
    with pytest.raises(ValueError):validate_supports(whole,[[]])
    with pytest.raises(ValueError):validate_supports(whole+[(1,)],[first])


def test_composition_lower_bound_against_all_assignments():
    # Arbitrary overlaps in variables are allowed. Clauses, not variables,
    # must be disjoint. Two cores can concern the same variables.
    one=[(1,),(-1,)];two=[(1,2),(1,-2),(-1,2),(-1,-2)]
    whole=one+two
    bound=validate_supports(whole,[one,two])
    for values in itertools.product([False,True],repeat=2):
        defects=sum(not any(values[abs(v)-1]==(v>0) for v in c) for c in whole)
        assert defects>=bound
