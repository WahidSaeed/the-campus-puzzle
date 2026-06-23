from itertools import combinations
from collections import defaultdict
from models import ProblemInstance


def solve_slot_assignment(class_ids_in_slot, rooms, instance: ProblemInstance):
    n = len(class_ids_in_slot)
    if n == 0:
        return {}, [], 0

    if n > len(rooms):
        sorted_by_size = sorted(
            class_ids_in_slot,
            key=lambda cid: instance.classes[cid].enrolled_students,
            reverse=True,
        )
        placeable = sorted_by_size[: len(rooms)]
        overflow = sorted_by_size[len(rooms):]
        assignment, _, waste = _bitmask_dp(placeable, rooms, instance)
        unassigned = [cid for cid in placeable if cid not in assignment] + overflow
        return assignment, unassigned, waste

    return _bitmask_dp(class_ids_in_slot, rooms, instance)


def _bitmask_dp(class_ids, rooms, instance: ProblemInstance):
    C = len(class_ids)
    R = len(rooms)
    full = 1 << R

    cost = [[float("inf")] * R for _ in range(C)]
    for k, cid in enumerate(class_ids):
        need = instance.classes[cid].enrolled_students
        for j, room in enumerate(rooms):
            if room.capacity >= need:
                cost[k][j] = room.capacity - need

    dp = [float("inf")] * full
    dp[0] = 0
    choice = [None] * full

    for mask in range(full):
        if dp[mask] == float("inf"):
            continue
        k = bin(mask).count("1")
        if k >= C:
            continue
        for j in range(R):
            bit = 1 << j
            if mask & bit:
                continue
            c = cost[k][j]
            if c == float("inf"):
                continue
            new_mask = mask | bit
            candidate = dp[mask] + c
            if candidate < dp[new_mask]:
                dp[new_mask] = candidate
                choice[new_mask] = (j, mask)

    best_mask, best_cost = None, float("inf")
    for mask in range(full):
        if bin(mask).count("1") == C and dp[mask] < best_cost:
            best_mask, best_cost = mask, dp[mask]

    assignment = {}
    if best_mask is not None and best_cost < float("inf"):
        mask = best_mask
        k = C - 1
        while mask:
            j, prev_mask = choice[mask]
            assignment[class_ids[k]] = rooms[j].room_id
            mask = prev_mask
            k -= 1
        return assignment, [], best_cost

    assignment = {}
    used_rooms = set()
    waste = 0
    
    order = sorted(
        range(C), 
        key=lambda k: instance.classes[class_ids[k]].enrolled_students, 
        reverse=True
    )
    
    for k in order:
        best_j, best_c = None, float("inf")
        for j in range(R):
            if j in used_rooms:
                continue
            if cost[k][j] < best_c:
                best_j, best_c = j, cost[k][j]
        if best_j is not None and best_c < float("inf"):
            assignment[class_ids[k]] = rooms[best_j].room_id
            used_rooms.add(best_j)
            waste += best_c
            
    unassigned = [class_ids[k] for k in range(C) if class_ids[k] not in assignment]
    return assignment, unassigned, waste


def optimize_room_allocation(instance: ProblemInstance, time_slot_assignment: dict):
    
    classes_by_slot = defaultdict(list)
    for cid, ts in time_slot_assignment.items():
        classes_by_slot[ts].append(cid)

    schedule = {}
    unassigned = []
    total_waste = 0

    for ts, class_ids in classes_by_slot.items():
        assignment, unassigned_here, waste = solve_slot_assignment(class_ids, instance.rooms, instance)
        
        for cid, room_id in assignment.items():
            room_cap = next(r.capacity for r in instance.rooms if r.room_id == room_id)
            schedule[cid] = {
                "time_slot": ts,
                "room_id": room_id,
                "wasted_seats": room_cap - instance.classes[cid].enrolled_students,
            }
        unassigned.extend(unassigned_here)
        total_waste += waste

    return schedule, unassigned, total_waste