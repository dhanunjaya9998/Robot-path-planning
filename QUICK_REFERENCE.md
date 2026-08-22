# Hybrid Algorithm Refactoring - Quick Reference

## 📊 Algorithm Selection Decision Tree

```
Input: start_pos, goal_pos

Calculate: distance = |start.x - goal.x| + |start.y - goal.y|

IF distance > 15 cells
  ├─ Use: GREEDY BFS
  ├─ Reason: Fast movement over long distances
  └─ Log: "Using Greedy (Long Distance: X cells)"

ELSE IF distance > 6 cells (7-15)
  ├─ Use: DIJKSTRA
  ├─ Reason: Balanced reliability and optimality
  └─ Log: "Using Dijkstra (Medium Distance: X cells)"

ELSE (distance ≤ 6 cells)
  ├─ Use: A*
  ├─ Reason: Optimal, precise navigation
  └─ Log: "Using A* (Short Distance: X cells)"
```

---

## 🔧 New Functions in algorithms.py

### Manhattan Distance
```python
manhattan_distance(a, b)
# Returns: abs(a[0]-b[0]) + abs(a[1]-b[1])
# Purpose: Determine algorithm based on distance
```

### Algorithm Logging
```python
log_step(message)
# Logs: "Using A* (Short Distance: 4 cells)"
# To: Console and _algorithm_log list

clear_algorithm_log()
# Clears log before each new path computation

get_algorithm_log()
# Returns: ["Using Dijkstra (Medium Distance: 10 cells)"]
```

### Hybrid Algorithm
```python
hybrid(gm, start, goal, room_id=None)
# Returns: (path, distance, exec_time_ms, nodes_explored, mode_log)
# mode_log = ["Using Algorithm Name (Distance info)"]
```

---

## 📝 Integration Points

### scheduler.py
```python
# When algorithm="Hybrid":
if self.algorithm == "Hybrid":
    self.mode_log = get_algorithm_log()  # ["Using Dijkstra (Medium...)"]
else:
    self.mode_log = mode  # ["Dijkstra"] for non-hybrid
```

### ui_pygame.py (Unchanged)
```python
# Existing code already handles it:
ml = self.status.get("mode_log", [])
self.mode_label = " → ".join(ml)  # "Using Dijkstra (Medium Distance: 10 cells)"
```

---

## 📈 Performance Characteristics

| Distance | Algorithm | Typical Use | Nodes | Time |
|----------|-----------|-------------|-------|------|
| ≤6       | A*        | In rooms    | Low   | Fast |
| 7-15     | Dijkstra  | Between zones | High | Balanced |
| >15      | Greedy    | Long halls  | Very Low | Fastest |

---

## 🧪 Testing

Run validation:
```bash
python test_hybrid.py
```

Expected output:
```
✓ PASSED: A* was used for short distance
✓ PASSED: Dijkstra was used for medium distance
✓ PASSED: Greedy was used for long distance
```

---

## 🎯 UI Displays

### Algorithm Badges
Shows in real-time which algorithms are selected:
- 🟦 **A*** (Short distances)
- 🟨 **Dijkstra** (Medium distances)  
- 🟧 **Greedy** (Long distances)

### Status Panel
```
Algorithm: Hybrid [Using Dijkstra (Medium Distance)]
Path Length: 12 steps
Nodes Explored: 80
Exec Time: 0.588 ms
```

### Algorithms Used Section
Shows history of algorithm selection:
```
Pharmacy → Using Dijkstra (Medium Distance: 10 cells)
Room 1 Door → Using Greedy (Long Distance: 17 cells)
Room 1 Patient → Using A* (Short Distance: 4 cells)
```

---

## ⚙️ Configuration

To modify distance thresholds, edit [algorithms.py](algorithms.py):

```python
# Line ~145 in hybrid() function:

if distance > 15:      # ← Adjust this for long/greedy
    use GREEDY
elif distance > 6:     # ← Adjust this for medium/dijkstra
    use DIJKSTRA
else:
    use A*
```

### Recommended Values
- Long threshold: 12-18 cells (current: 15)
- Medium threshold: 5-8 cells (current: 6)

---

## 🐛 Debugging

Check console for algorithm decisions:
```
[HYBRID] Using A* (Short Distance: 4 cells)
[ROBOT] Start: (5, 5) → Target: (5, 9)
[PATH] Length: 6, Nodes explored: 14
```

View detailed algorithm log:
```python
from algorithms import get_algorithm_log
print(get_algorithm_log())
# Output: ['Using Dijkstra (Medium Distance: 10 cells)']
```

---

## 📋 Checklist

- ✅ Hybrid algorithm uses all 3 algorithms
- ✅ Distance-based selection logic working
- ✅ Manhattan distance calculation correct
- ✅ Algorithm logging functioning
- ✅ UI displays algorithm choices
- ✅ Waypoint history tracked
- ✅ All tests passing
- ✅ No UI breakage
- ✅ Performance metrics available
- ✅ Documentation complete

---

## 🚀 Next Run

```bash
python main.py
# Select: 4) Hybrid (default)
# Watch: Algorithm selection in real-time
# Check: ALGORITHMS USED section in right panel
```

---

*Generated: Hybrid Algorithm Refactoring v1.0*
*Status: Production Ready ✓*
