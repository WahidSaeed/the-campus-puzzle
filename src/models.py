import json
from dataclasses import dataclass, field


@dataclass
class Room:
    room_id: str
    capacity: int
    campus: str = ""


@dataclass
class ClassInfo:
    class_id: str
    name: str
    enrolled_students: int
    professor_id: str


@dataclass
class Professor:
    professor_id: str
    name: str
    type: str
    available_slots: set


@dataclass
class ProblemInstance:
    classes: dict
    rooms: list
    student_groups: dict
    time_slots: list
    professors: dict = field(default_factory=dict)
    class_to_groups: dict = field(default_factory=dict)

    def rooms_sorted_by_capacity(self):
        return sorted(self.rooms, key=lambda r: r.capacity)

    def is_professor_available(self, professor_id: str, time_slot: str) -> bool:
        prof = self.professors.get(professor_id)
        if prof is None:
            return True
        return time_slot in prof.available_slots


def load_instance(path: str) -> ProblemInstance:
    with open(path) as f:
        raw = json.load(f)

    classes = {
        c["class_id"]: ClassInfo(
            class_id=c["class_id"],
            name=c["name"],
            enrolled_students=c["enrolled_students"],
            professor_id=c["professor_id"],
        )
        for c in raw["classes"]
    }
    rooms = [
        Room(room_id=r["room_id"], capacity=r["capacity"], campus=r.get("campus", ""))
        for r in raw["rooms"]
    ]
    student_groups = {g["group_id"]: g["class_ids"] for g in raw["student_groups"]}
    time_slots = raw["time_slots"]

    professors = {}
    for pid, p in raw.get("professors", {}).items():
        professors[pid] = Professor(
            professor_id=pid,
            name=p.get("name", pid),
            type=p.get("type", "unknown"),
            available_slots=set(p.get("available_slots", time_slots)),
        )

    class_to_groups = {cid: [] for cid in classes}
    for gid, class_ids in student_groups.items():
        for cid in class_ids:
            class_to_groups.setdefault(cid, []).append(gid)

    return ProblemInstance(
        classes=classes,
        rooms=rooms,
        student_groups=student_groups,
        time_slots=time_slots,
        professors=professors,
        class_to_groups=class_to_groups,
    )
