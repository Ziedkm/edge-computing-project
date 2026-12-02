"""Validate single-cloudlet FIFO simulations against analytical M/M/1 results.

Checks M/M/1 configuration eligibility, computes theoretical utilization,
waiting time, and response time, aggregates replicated simulation metrics,
flags relative errors above threshold, and exports summary CSV reports.
"""

import csv
from itertools import islice
from pathlib import Path
import numpy as np
from edge_sim.metrics import calculate_replicated_metrics
from edge_sim.simulator import simulate_single_cloudlet
from edge_sim.workload import generate_tasks

def is_MM1(config):
    if len(config.cloudlets) == 1 and config.transfers_enabled == False and config.policies == ("RR",):
        return True
    else:
        return False

def MM1_th(arrival_rate: float, mu: float = 2.0):
    if mu <=0:
        raise ValueError("Mu must be possitive")
    if not (0<arrival_rate<mu):
        raise ValueError("Arrival rate must be strictly lower than mu for stability and possitive")
    rho = arrival_rate/mu
    mean_waiting= rho/(mu-arrival_rate)
    mean_response = 1/(mu-arrival_rate)
    return (rho,mean_waiting,mean_response)

def calc_relativ_error(simulated: float , theorical: float):
    if theorical <= 0:
        raise ValueError("theorical must be strictly positive")
    err_percent = np.abs(simulated-theorical)/theorical*100
    return err_percent

def diagnostic_error(name, rho, err_perc_calculated, threshold = 5.0):
    if err_perc_calculated > threshold :
        message = "Check Warm-up sufficiency , size of sample too small or event logic"
        print(name, rho , message)
        return name , rho , message
    else:
        return False


def aggreg_comp(config, arrival_rate,mu,list_of_mean_response_time, list_of_mean_waiting_time):
    rho , mean_waiting_th , mean_response_th = MM1_th(arrival_rate,mu)
    mean_response_list = np.mean(list_of_mean_response_time)
    mean_waiting_list = np.mean(list_of_mean_waiting_time)
    sd_mean_response_list = np.std(list_of_mean_response_time, ddof = 1)
    sd_mean_waiting_list = np.std(list_of_mean_waiting_time, ddof = 1)
    percent_response = calc_relativ_error(mean_response_list , mean_response_th)
    percent_waiting = calc_relativ_error(mean_waiting_list , mean_waiting_th)
    diagnostic_error("response_time", rho, percent_response)
    diagnostic_error("waiting_time", rho, percent_waiting)
    if len(list_of_mean_response_time) == len(list_of_mean_waiting_time) == config.replications :
        return {
            "rho": rho,
            "arrival_rate": arrival_rate,
            "mu": mu,
            "replications": len(list_of_mean_response_time),
            "warmup_arrivals": config.warmup_arrivals,
            "measured_arrivals": config.measured_arrivals,
            "waiting_th": mean_waiting_th,
            "waiting_sim_mean": mean_waiting_list,
            "waiting_sim_sd": sd_mean_waiting_list,
            "waiting_err_pct": percent_waiting,
            "response_th": mean_response_th,
            "response_sim_mean": mean_response_list,
            "response_sim_sd": sd_mean_response_list,
            "response_err_pct": percent_response,
        }
    else:
        raise ValueError("The number of replication is incoherent")

def export_mm1_summary_csv(rows,output_path="results/validation/mm1_summary.csv"):
    if not rows :
        raise ValueError ("There is no Rows to summarize")
    else :
        path = Path(output_path)
        path.parent.mkdir(parents = True , exist_ok = True)
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter( f, fieldnames = list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
    return path

def _mark_measured_cohort(results, warmup_arrivals, measured_arrivals):
    ordered = sorted(results, key=lambda r: r.task.task_id)
    start_idx = warmup_arrivals
    end_idx = warmup_arrivals + measured_arrivals
    updated = []
    for idx, item in enumerate(ordered):
        updated.append(
            item.__class__(
                task=item.task,
                destination=item.destination,
                ready_time=item.ready_time,
                start_time=item.start_time,
                finish_time=item.finish_time,
                is_measured=(start_idx <= idx < end_idx),
            )
        )
    return updated


def run_mm1_validation(config, output_path="results/validation/mm1_summary.csv"):
    if not is_MM1(config):
        raise ValueError("Configuration is not a valid M/M/1 configuration.")

    cloudlet = config.cloudlets[0]
    mu = cloudlet.capacity * config.workload_rate
    total_tasks = config.warmup_arrivals + config.measured_arrivals
    rows = []

    for arrival_rate in config.arrival_rates:
        list_of_mean_waiting_time = []
        list_of_mean_response_time = []

        for rep_idx in range(config.replications):
            seed = config.base_seed + rep_idx
            tasks = list(
                islice(
                    generate_tasks(
                        arrival_rate=arrival_rate,
                        seed=seed,
                        config=config,
                    ),
                    total_tasks,
                )
            )
            raw_results = simulate_single_cloudlet(tasks=tasks, cloudlet=cloudlet)
            results = _mark_measured_cohort(
                raw_results,
                warmup_arrivals=config.warmup_arrivals,
                measured_arrivals=config.measured_arrivals,
            )
            rep_metrics = calculate_replicated_metrics(
                results,
                percentile=config.percentile,
                deadline_s=config.deadline_seconds,
            )
            list_of_mean_waiting_time.append(rep_metrics.mean_waiting_s)
            list_of_mean_response_time.append(rep_metrics.mean_response_s)

        summary_row = aggreg_comp(
            config=config,
            arrival_rate=arrival_rate,
            mu=mu,
            list_of_mean_response_time=list_of_mean_response_time,
            list_of_mean_waiting_time=list_of_mean_waiting_time,
        )
        rows.append(summary_row)

    return export_mm1_summary_csv(rows, output_path=output_path)
