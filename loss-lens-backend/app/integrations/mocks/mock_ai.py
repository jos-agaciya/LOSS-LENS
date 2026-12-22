from datetime import datetime
from typing import Any
import hashlib


class MockAI:
    def analyse(self, processed_dataset: dict[str, Any], physics: dict[str, Any], seed: int) -> dict[str, Any]:
        start = processed_dataset["analysis_start"]
        end = processed_dataset["analysis_end"]
        feeders = []
        transformers = []
        findings = []
        inspections = []
        meter_next = []
        data_quality = []
        base_input = [9200.0, 7600.0, 6400.0, 5100.0]
        names = ["Urban Central", "Rural North", "Industrial East", "Rural South"]
        teams = ["DESK", "ENGINEERING", "REGISTRY", "VIGILANCE"]
        causes = ["BILLING_ERROR", "TECHNICAL_LOSS", "MAPPING_ERROR", "HUMAN_REVIEW", "COLLECTION_INEFFICIENCY"]

        for fi in range(4):
            fid = f"FDR-{fi + 1:03d}"
            input_kwh = base_input[fi]
            billed = input_kwh * (0.80 - fi * 0.035)
            atc = (1 - (billed / input_kwh) * (0.94 - fi * 0.01)) * 100
            phys = physics["feeders"][fid]
            feeders.append({
                "feeder_id": fid, "feeder_name": names[fi], "division": "Bhubaneswar" if fi < 2 else "Cuttack",
                "subdivision": f"Zone-{fi + 1}", "analysis_start": start, "analysis_end": end,
                "input_energy_kwh": input_kwh, "billed_energy_kwh": billed,
                "billing_efficiency_pct": billed / input_kwh * 100, "collection_efficiency_pct": (94 - fi) ,
                "atc_loss_pct": atc, "technical_loss_kwh": phys["technical_loss_kwh"],
                "legitimate_unmetered_energy_kwh": phys["legitimate_unmetered_kwh"],
                "unresolved_energy_kwh": max(0, input_kwh - billed - phys["technical_loss_kwh"] - phys["legitimate_unmetered_kwh"]),
                "dtr_count": 6, "metered_dtr_count": 4 if fi < 3 else 2,
                "dtr_metering_coverage_pct": (66.7 if fi < 3 else 33.3), "risk_level": ["HIGH", "MEDIUM", "MEDIUM", "LOW"][fi],
                "ranking_score":input_kwh,"ranking_basis":"Mock: descending input energy (kWh)","ranking_factors":{"input_energy_kwh":input_kwh},"rank": fi + 1, "trend": ["WORSENING", "STABLE", "IMPROVING", "STABLE"][fi],
                "data_quality_score": 92.0 - fi * 4, "run_id": ""
            })

            data_quality.append({
                "feeder_id": fid, "record_count": 1000 + fi * 125,
                "missing_value_counts": {"meter_reading": 12 + fi, "mapping": 3 + fi},
                "missing_value_percentage": 1.5 + fi * 0.25, "invalid_records": fi,
                "duplicate_records": 1 if fi == 2 else 0, "billing_alignment_status": "ALIGNED" if fi != 1 else "CATCH_UP_PENDING",
                "estimated_bill_count": 18 + fi, "catch_up_bill_count": 3 if fi == 1 else 0,
                "mapping_issue_count": 2 + fi, "dtr_metering_coverage_pct": 66.7 if fi < 3 else 33.3,
                "quality_score": 92.0 - fi * 4, "warnings": ["Illustrative mock data"] , "run_id": ""
            })

            for ti in range(6):
                dtr_id = f"DTR-{fi * 6 + ti + 1:03d}"
                metered = ti < (4 if fi < 3 else 2)
                if metered:
                    point = 450.0 + ti * 40 + fi * 25
                    lower, upper = point - 35, point + 35
                    source, status = "MEASURED", "RESOLVABLE"
                    est = None
                elif ti == 5 and fi == 3:
                    point = lower = upper = None
                    source, status = "UNAVAILABLE", "NOT_RESOLVABLE"
                    est = None
                elif ti == 4 and fi == 2:
                    point = lower = upper = None
                    source, status = "GROUP_ESTIMATED", "GROUP_RESOLVABLE"
                    est = None
                else:
                    point = 420.0 + ti * 30 + fi * 20
                    lower, upper = point - 75, point + 95
                    source, status = "ESTIMATED", "RESOLVABLE"
                    est = point
                transformers.append({
                    "dtr_id": dtr_id, "feeder_id": fid, "dtr_name": f"Anonymised DTR {fi * 6 + ti + 1}",
                    "capacity_kva": [100, 250, 400][ti % 3], "metering_status": "METERED" if metered else "UNMETERED",
                    "input_energy_source": source, "measured_input_energy_kwh": point if metered else None,
                    "estimated_input_energy_kwh": est, "lower_bound_kwh": lower, "upper_bound_kwh": upper,
                    "interval_confidence": 0.9 if status=="RESOLVABLE" else None,
                    "billed_energy_kwh": 300.0 + ti * 25, "technical_loss_kwh": 35.0 + fi * 5,
                    "legitimate_unmetered_energy_kwh": 20.0 if ti % 2 == 0 else 0,
                    "proration_uncertainty_kwh": 30.0 if not metered else None,
                    "conservative_excess_energy_kwh": None if lower is None else max(0,lower-(300+ti*25)-(35+fi*5)-(20 if ti%2==0 else 0)-(0 if metered else 30)),
                    "resolvability_status": status,
                    "resolvability_reason": "Insufficient information for a defensible individual estimate" if status == "NOT_RESOLVABLE" else "Illustrative mock reconciliation",
                    "group_id": "GRP-EAST-01" if ti == 4 and fi == 2 else None,
                    "risk_score": 82 - ti * 8 if ti < 4 else 35, "risk_level": "HIGH" if ti < 2 else "MEDIUM",
                    "assigned_team": teams[(ti + fi) % 4],
                    "cause_hypotheses": [causes[(ti + fi) % 5]] if status=="RESOLVABLE" else [],
                    "explanations": ["Illustrative mock result; not a consumer accusation or validated finding."],
                    "latitude": 20.27 + fi * 0.03 + ti * 0.005, "longitude": 85.82 + fi * 0.04,
                    "analysis_start": start, "analysis_end": end, "run_id": ""
                })

                if ti < 4:
                    finding_id = hashlib.sha1(f"{seed}:{fid}:{dtr_id}:{causes[(ti + fi) % 5]}".encode()).hexdigest()
                    finding = {
                        "finding_id": finding_id, "run_id": "", "feeder_id": fid, "dtr_id": dtr_id,
                        "group_id": "GRP-EAST-01" if ti == 4 and fi == 2 else None,
                        "cause_category": causes[(ti + fi) % 5], "description": "Illustrative mock reconciliation finding",
                        "confidence": 0.75 - ti * 0.05, "energy_kwh": 180.0 - ti * 20,
                        "conservative_energy_kwh": 120.0 - ti * 15, "assigned_team": teams[(ti + fi) % 4],
                        "priority": 1 + ti % 3, "supporting_evidence": ["mock-physics", "mock-data"],
                        "explanation": "This is synthetic demonstration evidence, not a theft accusation.",
                        "analysis_start": start, "analysis_end": end, "created_at": start,
                        "is_mock": True, "source_module": "mock-ai","unit":"kWh","observed":False,"quality_valid":False
                    }
                    findings.append(finding)
                    inspections.append({
                        "rank": len(inspections) + 1, "finding_id": finding_id, "feeder_id": fid, "dtr_id": dtr_id,
                        "conservative_recoverable_energy_kwh": finding["conservative_energy_kwh"],
                        "tariff_inr_per_kwh": 7.5, "recovery_probability": finding["confidence"],
                        "inspection_cost_inr": 5000.0, "expected_net_value_inr": finding["conservative_energy_kwh"] * 7.5 * finding["confidence"] - 5000,
                        "recommendation": "ABSTAIN" if ti == 3 and fi == 3 else "INSPECT",
                        "abstain_reason": "Insufficient evidence; no individual accusation is warranted" if ti == 3 and fi == 3 else None,
                        "run_id": ""
                    })

                if not metered:
                    meter_next.append({
                        "rank": len(meter_next) + 1, "dtr_id": dtr_id, "feeder_id": fid,
                        "current_uncertainty_width_kwh": 170.0 - ti * 10,
                        "expected_uncertainty_reduction_kwh": 120.0 - ti * 8,
                        "estimated_meter_cost_inr": 18000.0,
                        "uncertainty_reduction_per_rupee": (120.0 - ti * 8) / 18000.0,
                        "rationale": "Highest uncertainty reduction among the relevant mock unmetered assets",
                        "run_id": ""
                    })

        rank_meter = sorted(meter_next, key=lambda x: x["uncertainty_reduction_per_rupee"], reverse=True)
        for i, item in enumerate(rank_meter, 1):
            item["rank"] = i
        return {
            "feeders": feeders, "transformers": transformers, "findings": findings,
            "inspections": inspections, "meter_next": rank_meter,
            "data_quality": data_quality,
            "evaluation": {
                "transformer_input_mae_kwh": None, "transformer_input_rmse_kwh": None,
                "empirical_90_interval_coverage": None, "precision_at_k": None,
                "inspection_hit_rate": None, "meter_placement_gain": None,
                "error_vs_metering_coverage": [], "feeder_balance_baseline": {"mae_kwh": 310.0, "is_mock": True},
                "proportional_allocation_baseline": {"mae_kwh": 260.0, "is_mock": True},
                "random_inspection_baseline": {"hit_rate": 0.18, "is_mock": True},
                "sample_counts": {"transformers": 24, "feeders": 4},
                "evaluation_dataset_id": f"MOCK-SIM-{seed}", "evaluation_period": {"start": start, "end": end},
                "metric_units": {"energy": "kWh", "cost": "INR"},
                "ground_truth_available": False, "is_mock": True,
                "provenance": "Illustrative mock evaluation; not experimentally validated"
            },
            "is_mock": True, "source_module": "mock-ai"
        }
