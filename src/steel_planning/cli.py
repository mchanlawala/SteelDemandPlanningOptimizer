"""Command-line interface."""
from __future__ import annotations
import argparse
import json
from .engine import run_plan
from .io import load_materials, load_orders, write_result
from .models import PlanningMode

def main() -> None:
    parser = argparse.ArgumentParser(description="Steel service-centre demand and production planner")
    parser.add_argument("orders", help="JSON array of customer orders")
    parser.add_argument("materials", help="JSON array of actual material lots")
    parser.add_argument("--mode", choices=[m.value for m in PlanningMode], required=True)
    parser.add_argument("--output", default="out")
    args = parser.parse_args()
    result = run_plan(load_orders(args.orders), load_materials(args.materials), mode=PlanningMode(args.mode))
    write_result(result, args.output)
    print(json.dumps(result.summary, indent=2))
