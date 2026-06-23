from models import ProblemInstance

DEFAULT_MAX_ATTEMPTS = 50_000


def backtracking_schedule(instance: ProblemInstance, max_attempts: int = DEFAULT_MAX_ATTEMPTS):
    classes_sorted = sorted(
        instance.classes.values(),
        key=lambda c: c.enrolled_students,
        reverse=True,
    )
    class_order = [c.class_id for c in classes_sorted]
    rooms_sorted = instance.rooms_sorted_by_capacity()

    impossible = [
        cid for cid in class_order
        if instance.classes[cid].enrolled_students > max(r.capacity for r in rooms_sorted)
    ]
    impossible_set = set(impossible)
    class_order = [cid for cid in class_order if cid not in impossible_set]

    occupancy = {
        ts: {"rooms": set(), "profs": set(), "groups": set()}
        for ts in instance.time_slots
    }
    assignment = {}

    state = {"attempts": 0, "hit_cap": False}
    best = {"assignment": {}, "unscheduled_count": len(class_order) + 1}

    def record_incumbent_if_better(scheduled_count_classes):
        unscheduled_now = len(class_order) - len(assignment)
        if unscheduled_now < best["unscheduled_count"]:
            best["unscheduled_count"] = unscheduled_now
            best["assignment"] = dict(assignment)

    def candidates_for(cid):
        cls = instance.classes[cid]
        groups_for_class = set(instance.class_to_groups.get(cid, []))
        for ts in instance.time_slots:
            slot_occ = occupancy[ts]
            if cls.professor_id in slot_occ["profs"]:
                continue
            if groups_for_class & slot_occ["groups"]:
                continue
            if not instance.is_professor_available(cls.professor_id, ts):
                continue
            for room in rooms_sorted:
                if room.capacity < cls.enrolled_students:
                    continue
                if room.room_id in slot_occ["rooms"]:
                    continue
                yield ts, room

    def place(cid, ts, room):
        groups_for_class = set(instance.class_to_groups.get(cid, []))
        slot_occ = occupancy[ts]
        slot_occ["rooms"].add(room.room_id)
        slot_occ["profs"].add(instance.classes[cid].professor_id)
        slot_occ["gro"].update(groups_for_class)
        assignment[cid] = (ts, room.room_id)

    def unplace(cid, ts, room):
        groups_for_class = set(instance.class_to_groups.get(cid, []))
        slot_occ = occupancy[ts]
        slot_occ["rooms"].discard(room.room_id)
        slot_occ["profs"].discard(instance.classes[cid].professor_id)
        slot_occ["groups"] -= groups_for_class
        del assignment[cid]

    def backtrack(index):
        state["attempts"] += 1
        if state["attempts"] > max_attempts:
            state["hit_cap"] = True
            return False

        if index == len(class_order):
            record_incumbent_if_better(len(class_order))
            return True

        cid = class_order[index]
        found_any = False
        for ts, room in candidates_for(cid):
            place(cid, ts, room)
            found_any = True
            success = backtrack(index + 1)
            if success:
                return True
            unplace(cid, ts, room)
            if state["hit_cap"]:
                return False
            
        record_incumbent_if_better(len(class_order))
        return False

    backtrack(0)

    final_assignment = best["assignment"] if best["assignment"] else dict(assignment)

    schedule = {}
    for cid, (ts, room_id) in final_assignment.items():
        room_cap = next(r.capacity for r in instance.rooms if r.room_id == room_id)
        schedule[cid] = {
            "time_slot": ts,
            "room_id": room_id,
            "wasted_seats": room_cap - instance.classes[cid].enrolled_students,
        }

    unscheduled = [cid for cid in instance.classes if cid not in schedule]

    stats = {
        "attempts_used": state["attempts"],
        "hit_attempt_cap": state["hit_cap"],
        "structurally_impossible": impossible,
    }
    return schedule, unscheduled, stats