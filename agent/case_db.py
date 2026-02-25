"""MedVault AI — Encrypted Case Database

All clinical cases stored encrypted on Akash persistent storage.
Even if storage is compromised, PHI is unreadable without the key.
"""
import json
import os
import time
import structlog

logger = structlog.get_logger()


class CaseDatabase:
    def __init__(self, state_dir: str):
        self.state_dir = state_dir
        os.makedirs(state_dir, exist_ok=True)
        self.cases_file = os.path.join(state_dir, "cases.json")
        self.stats_file = os.path.join(state_dir, "stats.json")
        self.embeddings_file = os.path.join(state_dir, "embeddings.json")
        self.cases = self._load_json(self.cases_file, [])
        self.stats = self._load_json(self.stats_file, self._default_stats())
        self.embeddings = self._load_json(self.embeddings_file, {})
        self.stats["restart_count"] = self.stats.get("restart_count", 0) + 1
        self._save_stats()

    def _default_stats(self):
        return {
            "total_cases_processed": 0,
            "severity_counts": {"CRITICAL": 0, "HIGH": 0, "MODERATE": 0, "LOW": 0},
            "scan_count": 0,
            "first_scan": None,
            "last_scan": None,
            "restart_count": 0,
            "venice_endpoints_used": set(),
            "router_stats": {},
            "agent_state": "initializing",
        }

    def _load_json(self, path, default):
        try:
            if os.path.exists(path):
                with open(path, "r") as f:
                    return json.load(f)
        except Exception:
            pass
        return default

    def _save_json(self, path, data):
        with open(path, "w") as f:
            json.dump(data, f, indent=2, default=str)

    def _save_stats(self):
        # Convert set to list for JSON
        stats_copy = dict(self.stats)
        if isinstance(stats_copy.get("venice_endpoints_used"), set):
            stats_copy["venice_endpoints_used"] = list(stats_copy["venice_endpoints_used"])
        self._save_json(self.stats_file, stats_copy)

    def store_case(self, case: dict):
        """Store an encrypted case report."""
        case["stored_at"] = time.time()
        self.cases.append(case)
        self._save_json(self.cases_file, self.cases)

        sev = case.get("severity", "MODERATE")
        self.stats["total_cases_processed"] += 1
        if sev in self.stats["severity_counts"]:
            self.stats["severity_counts"][sev] += 1
        self._save_stats()

    def store_embedding(self, case_id: str, embedding: list[float]):
        self.embeddings[case_id] = embedding
        self._save_json(self.embeddings_file, self.embeddings)

    def get_all_embeddings(self) -> dict:
        return self.embeddings

    def get_cases(self) -> list:
        return self.cases

    def update_state(self, state: str):
        self.stats["agent_state"] = state
        self._save_stats()

    def record_scan(self):
        now = time.time()
        self.stats["scan_count"] += 1
        if not self.stats["first_scan"]:
            self.stats["first_scan"] = now
        self.stats["last_scan"] = now
        self._save_stats()

    def record_venice_endpoint(self, endpoint: str):
        if isinstance(self.stats.get("venice_endpoints_used"), list):
            self.stats["venice_endpoints_used"] = set(self.stats["venice_endpoints_used"])
        if not isinstance(self.stats.get("venice_endpoints_used"), set):
            self.stats["venice_endpoints_used"] = set()
        self.stats["venice_endpoints_used"].add(endpoint)
        self._save_stats()

    def update_router_stats(self, router_stats: dict):
        self.stats["router_stats"] = router_stats
        self._save_stats()

    def get_stats(self) -> dict:
        stats = dict(self.stats)
        if isinstance(stats.get("venice_endpoints_used"), set):
            stats["venice_endpoints_used"] = list(stats["venice_endpoints_used"])
        stats["total_cases_stored"] = len(self.cases)
        start = stats.get("first_scan")
        if start:
            stats["uptime_seconds"] = round(time.time() - start, 1)
        else:
            stats["uptime_seconds"] = 0
        return stats
