# backend/schedule/scheduler_pulp.py
from pulp import LpProblem, LpVariable, lpSum, LpMinimize, LpBinary, PULP_CBC_CMD
import pandas as pd

def simple_daily_assignment(bins_df, vehicles_df):
    """
    Demonstration LP: assign bins due today to vehicles minimizing total distance
    bins_df must have columns: bin_idx (index in matrix), demand
    vehicles_df: vehicle_id, capacity
    This LP assumes we already have route distances or pairwise matrix; here we just show a binary assignment demo.
    """
    bins = bins_df.index.tolist()
    vehs = vehicles_df["vehicle_id"].tolist()
    cap = {v: vehicles_df.loc[vehicles_df.vehicle_id==v, "capacity_kg"].values[0] for v in vehs}
    demand = {i: bins_df.loc[i,"avg_load_kg"] for i in bins}

    # Variables x_{i,v} = 1 if bin i assigned to vehicle v
    prob = LpProblem("assign_bins", LpMinimize)
    x = LpVariable.dicts("x", (bins, vehs), cat=LpBinary)

    # Objective: minimize number of vehicle assignments (proxy) or could use known distances
    prob += lpSum(x[i][v] for i in bins for v in vehs)

    # Each bin assigned to exactly one vehicle
    for i in bins:
        prob += lpSum(x[i][v] for v in vehs) == 1

    # Vehicle capacity constraint
    for v in vehs:
        prob += lpSum(demand[i] * x[i][v] for i in bins) <= cap[v]

    prob.solve(PULP_CBC_CMD(msg=False))
    assignment = {}
    for i in bins:
        for v in vehs:
            if x[i][v].value() == 1:
                assignment[i] = v
    return assignment

if __name__ == "__main__":
    # example
    bins_df = pd.DataFrame({
        "avg_load_kg":[80,30,25,90]
    }, index=[1,2,3,4])
    vehicles_df = pd.DataFrame({
        "vehicle_id":["T1","T2"],
        "capacity_kg":[200,200]
    })
    print(simple_daily_assignment(bins_df, vehicles_df))
