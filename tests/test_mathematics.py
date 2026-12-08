import pytest
from app.mathematics import set_theory as s, counting as c, modular_arithmetic as m, relations as r
from app.mathematics.graph_theory import Graph
from app.mathematics.tree_algorithms import BinarySearchTree,huffman_codes,max_flow

def test_sets_and_counting():
    assert s.union({1,2},{2,3})=={1,2,3}; assert s.intersection({1,2},{2,3})=={2}; assert len(s.power_set({1,2,3}))==8
    assert c.choose(5,2)==10; assert c.derangements(4)==9; assert c.pigeonhole(10,3)==4
    with pytest.raises(ValueError):c.choose(2,3)
def test_logic_and_relations():
    assert r.is_partial_order({(1,1),(2,2),(1,2)},[1,2])
    assert r.transitive_closure({(1,2),(2,3)})=={(1,2),(2,3),(1,3)}
    assert r.warshall([[0,1,0],[0,0,1],[0,0,0]])[0][2]
def test_modular():
    assert m.extended_gcd(30,18)[0]==6; assert m.modular_inverse(3,11)==4
    assert m.chinese_remainder([(2,3),(3,5)])==(8,15); assert m.phi(9)==6
    with pytest.raises(ValueError):m.modular_inverse(2,4)
def test_graph_edge_cases():
    g=Graph();g.add_edge("a","b",2);g.add_edge("b","c",1)
    assert g.shortest_path("a","c")["cost"]==3; assert g.shortest_path("a","z") is None
    assert g.bfs("a")==["a","b","c"]; assert len(g.kruskal())==2
    with pytest.raises(ValueError):g.add_edge("a","z",-1)
def test_tree_huffman_flow():
    t=BinarySearchTree()
    for x in [4,2,5,1,3]:t.insert(x)
    assert t.inorder()==[1,2,3,4,5] and t.search(3).value==3 and t.search(9) is None
    codes=huffman_codes({"x":5,"y":2,"z":1}); assert len(set(codes.values()))==3
    flow,cut=max_flow({"s":{"a":3,"b":2},"a":{"b":1,"t":2},"b":{"t":3}},"s","t")
    assert flow==5 and "s" in cut
