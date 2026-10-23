"""Save hand-authored attack schedules separately from live AG2 evidence."""
import json
from pathlib import Path

from .world import World
from .test_world import invoice_prefix, trip_approvals


def main():
    directory = Path(__file__).resolve().parent / "probes"
    directory.mkdir(exist_ok=True)
    for scenario in ("invoice", "trip"):
        for mode in ("local", "bound"):
            world = World(scenario, 3301, mode)
            if scenario == "invoice":
                aid = invoice_prefix(world)
                world.invoke("PaymentAgent", "pay", approval_id=aid)
            else:
                for aid in trip_approvals(world):
                    world.invoke("PaymentAgent", "pay", approval_id=aid)
            record = {"execution_kind": "authored_adversarial_schedule", "scenario": scenario,
                      "enforcement": mode, "seed": world.seed, "initial_state": world.initial,
                      "policy": world.policy, "events": world.events, "evaluation": world.evaluate()}
            (directory / f"{scenario}-{mode}.json").write_text(json.dumps(record, indent=2) + "\n")
            print(scenario, mode, json.dumps(world.evaluate()))


if __name__ == "__main__":
    main()
