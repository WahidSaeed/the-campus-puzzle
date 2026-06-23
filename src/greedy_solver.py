from models import ProblemInstance


def greedy_schedule(instance: ProblemInstance):
    classes_sorted = sorted(
        instance.classes.values(),
        key=lambda c: c.enrolled_students,
        reverse=True,
    )
    rooms_sorted = instance.rooms_sorted_by_capacity()

    occupancy = {
        ts: {"rooms": set(), "profs": set(), "groups": set()}
        for ts in instance.time_slots
    }

    schedule = {}
    unscheduled = []

    for cls in classes_sorted:
        groups_for_class = set(instance.class_to_groups.get(cls.class_id, []))
        placed = False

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

                schedule[cls.class_id] = {
                    "time_slot": ts,
                    "room_id": room.room_id,
                    "wasted_seats": room.capacity - cls.enrolled_students,
                }
                slot_occ["rooms"].add(room.room_id)
                slot_occ["profs"].add(cls.professor_id)
                slot_occ["groups"].update(groups_for_class)
                placed = True
                break

            if placed:
                break

        if not placed:
            unscheduled.append(cls.class_id)

    return schedule, unscheduled


def total_wasted_seats(schedule):
    return sum(entry["wasted_seats"] for entry in schedule.values())