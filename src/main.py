from models import load_instance
from greedy_solver import greedy_schedule, total_wasted_seats as waste_greedy
from graph_engine import build_conflict_graph, welsh_powell_coloring, assign_time_slots, validate_coloring
from optimizer import optimize_room_allocation
from backtracker import backtracking_schedule

results = {}

def run_all_stages(instance):
    g_schedule, g_unscheduled = greedy_schedule(instance)
    results["stage1_greedy"] = {
        "schedule": g_schedule,
        "unscheduled": g_unscheduled,
        "total_waste": waste_greedy(g_schedule),
    }

    adjacency = build_conflict_graph(instance)
    coloring = welsh_powell_coloring(adjacency)
    time_slot_assignment, overflow = assign_time_slots(instance, coloring)
    violations = validate_coloring(adjacency, coloring)
    dp_schedule, dp_unassigned, dp_waste = optimize_room_allocation(instance, time_slot_assignment)
    results["stage2_graph_coloring"] = {
        "colors_used": len(set(coloring.values())),
        "violations": violations,
        "overflow": overflow,
    }
    results["stage3_dp"] = {
        "schedule": dp_schedule,
        "unscheduled": dp_unassigned + overflow,
        "total_waste": dp_waste,
    }

    bt_schedule, bt_unscheduled, bt_stats = backtracking_schedule(instance)
    bt_waste = sum(e["wasted_seats"] for e in bt_schedule.values())
    results["stage4_backtracking"] = {
        "schedule": bt_schedule,
        "unscheduled": bt_unscheduled,
        "total_waste": bt_waste,
        "stats": bt_stats,
    }

    return results


def print_comparison(instance, results):
    n = len(instance.classes)
    print("=" * 72)
    print("STAGE COMPARISON")
    print("=" * 72)
    print(f"{'Stage':<28}{'Scheduled':<14}{'Unscheduled':<14}{'Total Waste'}")
    s1 = results["stage1_greedy"]
    print(f"{'1. Greedy baseline':<28}{n - len(s1['unscheduled']):<14}{len(s1['unscheduled']):<14}{s1['total_waste']}")
    s3 = results["stage3_dp"]
    print(f"{'2+3. Graph color + DP':<28}{n - len(s3['unscheduled']):<14}{len(s3['unscheduled']):<14}{s3['total_waste']}")
    s4 = results["stage4_backtracking"]
    print(f"{'4. Backtracking':<28}{n - len(s4['unscheduled']):<14}{len(s4['unscheduled']):<14}{s4['total_waste']}")
    
    
    s1 = results["stage1_greedy"]
    print(f"{'1. Greedy baseline':<28}{n - len(s1['unscheduled']):<14}{s1['total_waste']}{len(s1['unscheduled'])}")
    s3 = results["stage3_dp"]
    print(f"{'2+3. Graph color + DP':<28}{n - len(s3['unscheduled']):<14}{s3['total_waste']}{len(s3['unscheduled'])}")
    s4 = results["stage4_backtracking"]
    print(f"{'4. Backtracking':<28}{n - len(s4['unscheduled']):<14}{s4['total_waste']}{len(s4['unscheduled'])}")
    
    print()


def print_conflict_report(instance, schedule, unscheduled):
    print("=" * 72)
    print("CONFLICT REPORT (final schedule, Stage 4 best-effort result)")
    print("=" * 72)
    for cid, entry in sorted(schedule.items()):
        name = instance.classes[cid].name
        waste = entry["wasted_seats"]
        fit_note = "Perfect Fit" if waste == 0 else f"Wasted {waste} seats"
        print(f"Scheduled {cid:<6} {name:<28} {entry['time_slot']:<14} {entry['room_id']:<14} {fit_note}")
    for cid in sorted(unscheduled):
        name = instance.classes[cid].name
        print(f"Unscheduled {cid:<6} {name:<28} {'N/A':<14} {'N/A':<14}")
    print()


def print_manual_fix_log(instance, unscheduled):
    print("=" * 72)
    print("MANUAL FIX LOG")
    print("=" * 72)
    if not unscheduled:
        print("No classes require manual intervention.")
        return
    for cid in sorted(unscheduled):
        cls = instance.classes[cid]
        max_room = max(r.capacity for r in instance.rooms)
        print(
            f"- {cid} ({cls.name}): {cls.enrolled_students} students enrolled, "
            f"largest available room seats {max_room}. "
        )
    print()


if __name__ == "__main__":
    instance = load_instance("./data/constraints.json")

    results = run_all_stages(instance)
    print_comparison(instance, results)

    final = results["stage4_backtracking"]
    print_conflict_report(instance, final["schedule"], final["unscheduled"])
    print_manual_fix_log(instance, final["unscheduled"])
