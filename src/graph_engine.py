from collections import defaultdict
from models import ProblemInstance


def build_conflict_graph(instance: ProblemInstance):
    adjacency = defaultdict(set)
    class_ids = list(instance.classes.keys())

    by_professor = defaultdict(list)
    for cid, cls in instance.classes.items():
        by_professor[cls.professor_id].append(cid)
    for cids in by_professor.values():
        for i in range(len(cids)):
            for j in range(i + 1, len(cids)):
                adjacency[cids[i]].add(cids[j])
                adjacency[cids[j]].add(cids[i])

    for gid, cids in instance.student_groups.items():
        for i in range(len(cids)):
            for j in range(i + 1, len(cids)):
                adjacency[cids[i]].add(cids[j])
                adjacency[cids[j]].add(cids[i])

    for cid in class_ids:
        adjacency[cid]

    return adjacency


def welsh_powell_coloring(adjacency: dict):
    vertices = sorted(adjacency.keys(), key=lambda v: len(adjacency[v]), reverse=True)
    coloring = {}

    for v in vertices:
        neighbor_colors = {coloring[n] for n in adjacency[v] if n in coloring}
        color = 0
        while color in neighbor_colors:
            color += 1
        coloring[v] = color

    return coloring


def assign_time_slots(instance: ProblemInstance, coloring: dict):
    def availability_of(cid):
        prof_id = instance.classes[cid].professor_id
        prof = instance.professors.get(prof_id)
        return prof.available_slots if prof else set(instance.time_slots)
    
    all_class_ids = sorted(coloring.keys(), key=lambda cid: len(availability_of(cid)))

    professor_used_slots = defaultdict(set)
    group_used_slots = defaultdict(set)

    assignment = {}
    overflow = []

    for cid in all_class_ids:
        prof_id = instance.classes[cid].professor_id
        available = availability_of(cid)
        groups_for_class = instance.class_to_groups.get(cid, [])

        candidate = next(
            (ts for ts in instance.time_slots
             if ts in available
             and ts not in professor_used_slots[prof_id]
             and all(ts not in group_used_slots[g] for g in groups_for_class)),
            None,
        )

        if candidate is not None:
            assignment[cid] = candidate
            professor_used_slots[prof_id].add(candidate)
            for g in groups_for_class:
                group_used_slots[g].add(candidate)
        else:
            overflow.append(cid)

    return assignment, overflow


def validate_coloring(adjacency: dict, coloring: dict) -> list:
    violations = []
    for v, neighbors in adjacency.items():
        for n in neighbors:
            if coloring.get(v) == coloring.get(n):
                pair = tuple(sorted((v, n)))
                if pair not in violations:
                    violations.append(pair)
    return violations


def validate_availability(instance: ProblemInstance, assignment: dict) -> list:
    violations = []
    for cid, ts in assignment.items():
        prof_id = instance.classes[cid].professor_id
        if not instance.is_professor_available(prof_id, ts):
            violations.append(cid)
    return violations


def validate_no_professor_double_booking(instance: ProblemInstance, assignment: dict) -> list:
    violations = []
    slot_by_professor = defaultdict(dict)
    for cid, ts in assignment.items():
        prof_id = instance.classes[cid].professor_id
        if ts in slot_by_professor[prof_id]:
            other = slot_by_professor[prof_id][ts]
            violations.append((other, cid))
        else:
            slot_by_professor[prof_id][ts] = cid
    return violations


def validate_no_group_double_booking(instance: ProblemInstance, assignment: dict) -> list:
    violations = []
    slot_by_group = defaultdict(dict)
    for cid, ts in assignment.items():
        for gid in instance.class_to_groups.get(cid, []):
            if ts in slot_by_group[gid]:
                other = slot_by_group[gid][ts]
                violations.append((other, cid))
            else:
                slot_by_group[gid][ts] = cid
    return violations