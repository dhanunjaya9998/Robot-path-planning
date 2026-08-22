#!/usr/bin/env python3
"""
test_hybrid.py  –  Test the new hybrid algorithm with different distances
Verifies that Greedy, Dijkstra, and A* are all being used correctly.
"""

from map import GridMap
from algorithms import hybrid, manhattan_distance, get_algorithm_log, clear_algorithm_log

def test_hybrid_distances():
    """Test hybrid algorithm with various distance ranges."""
    gm = GridMap()
    
    # Test case 1: Short distance (≤ 6) → Should use A*
    print("\n" + "="*60)
    print("TEST 1: Short Distance (≤ 6 cells) → Expected: A*")
    print("="*60)
    start1 = (5, 5)
    goal1 = (5, 9)  # Distance = 4
    dist1 = manhattan_distance(start1, goal1)
    print(f"Start: {start1}, Goal: {goal1}, Manhattan Distance: {dist1}")
    
    clear_algorithm_log()
    path1, dist1_cost, t1, nodes1, mode1 = hybrid(gm, start1, goal1)
    log1 = get_algorithm_log()
    
    print(f"Algorithm Log: {log1}")
    print(f"Mode: {mode1}")
    print(f"Path Length: {len(path1)-1 if path1 else 0}, Nodes Explored: {nodes1}")
    print(f"Time: {t1:.3f} ms")
    assert "A*" in str(log1) or "A*" in str(mode1), "ERROR: A* should be used for short distance!"
    print("✓ PASSED: A* was used for short distance")
    
    # Test case 2: Medium distance (7-15) → Should use Dijkstra
    print("\n" + "="*60)
    print("TEST 2: Medium Distance (7-15 cells) → Expected: Dijkstra")
    print("="*60)
    start2 = (2, 2)
    goal2 = (2, 12)  # Distance = 10
    dist2 = manhattan_distance(start2, goal2)
    print(f"Start: {start2}, Goal: {goal2}, Manhattan Distance: {dist2}")
    
    clear_algorithm_log()
    path2, dist2_cost, t2, nodes2, mode2 = hybrid(gm, start2, goal2)
    log2 = get_algorithm_log()
    
    print(f"Algorithm Log: {log2}")
    print(f"Mode: {mode2}")
    print(f"Path Length: {len(path2)-1 if path2 else 0}, Nodes Explored: {nodes2}")
    print(f"Time: {t2:.3f} ms")
    assert "Dijkstra" in str(log2) or "Dijkstra" in str(mode2), "ERROR: Dijkstra should be used for medium distance!"
    print("✓ PASSED: Dijkstra was used for medium distance")
    
    # Test case 3: Long distance (> 15) → Should use Greedy
    print("\n" + "="*60)
    print("TEST 3: Long Distance (> 15 cells) → Expected: Greedy")
    print("="*60)
    start3 = (2, 2)
    goal3 = (2, 19)  # Distance = 17
    dist3 = manhattan_distance(start3, goal3)
    print(f"Start: {start3}, Goal: {goal3}, Manhattan Distance: {dist3}")
    
    clear_algorithm_log()
    path3, dist3_cost, t3, nodes3, mode3 = hybrid(gm, start3, goal3)
    log3 = get_algorithm_log()
    
    print(f"Algorithm Log: {log3}")
    print(f"Mode: {mode3}")
    print(f"Path Length: {len(path3)-1 if path3 else 0}, Nodes Explored: {nodes3}")
    print(f"Time: {t3:.3f} ms")
    assert "Greedy" in str(log3) or "Greedy" in str(mode3), "ERROR: Greedy should be used for long distance!"
    print("✓ PASSED: Greedy was used for long distance")
    
    # Summary
    print("\n" + "="*60)
    print("ALL TESTS PASSED! ✓")
    print("="*60)
    print("\nSummary:")
    print(f"  Short Distance:  A*       (4 cells) - Time: {t1:.3f}ms")
    print(f"  Medium Distance: Dijkstra (10 cells) - Time: {t2:.3f}ms")
    print(f"  Long Distance:   Greedy   (17 cells) - Time: {t3:.3f}ms")
    print("\nThe hybrid algorithm is correctly switching between all three algorithms!")

if __name__ == "__main__":
    test_hybrid_distances()
