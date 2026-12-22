import unittest

from generate import generate
from simulate import baskets, layout, optimize, simulate


class SimulatorTests(unittest.TestCase):
    def setUp(self):
        self.data = {
            "tools": {"a": 100, "b": 200, "c": 300, "rare": 1000},
            "reader": 20,
            "read_output": 10,
            "rates": {"input": 2, "cached": 1, "output": 5},
            "tasks": [{"id": "first", "tools": ["a", "a", "b"], "turns": 2}],
        }

    def test_overlap_and_fresh_vs_cached(self):
        plan = layout([], {"left": ["a", "c"], "right": ["b", "c"], "fallback": ["rare"]})
        result = simulate(self.data, plan)
        self.assertEqual(result["tasks"][0]["reads"], ["left", "right"])
        base = 20 + 3 * 32
        extra = 600 + 2 * 80 + 2 * 10
        self.assertAlmostEqual(result["usd"], ((base + extra) * 2 + base * 2 + extra + 20 * 5) / 1e6)

    def test_cheap_cover(self):
        plan = layout([], {"wide": ["a", "b", "rare"], "a": ["a"], "b": ["b", "c"]})
        self.assertEqual(simulate(self.data, plan)["tasks"][0]["reads"], ["a", "b"])

    def test_frequency(self):
        stats = baskets(self.data["tasks"] + [{"tools": ["a"]}])
        self.assertEqual(stats["frequency"], {"a": 2, "b": 1})
        self.assertEqual(stats["pairs"][0]["support"], 0.5)

    def test_no_missing_tools(self):
        with self.assertRaises(ValueError):
            simulate(self.data, layout(["a", "b", "c"], {}))

    def test_greedy(self):
        fit = optimize(self.data)
        costs = [m["usd"] for m in fit["moves"]]
        self.assertEqual(costs, sorted(set(costs), reverse=True))
        self.assertLessEqual(simulate(self.data, fit["plan"])["usd"], fit["oracle"]["flat"]["usd"])

    def test_cold_start_enforced(self):
        plan = layout(self.data["tools"], {})
        plan["warm_base_fraction"] = 0.5
        with self.assertRaises(ValueError):
            simulate(self.data, plan)

    def test_generate_context_specific_overlap_and_top_level(self):
        data = {
            "tools": {"core": 25, "shared": 500, "invoice": 3000, "shipment": 3000, "other": 3500, "rare": 5000},
            "rates": self.data["rates"],
            "tasks": [
                {"id": t, "tools": ["core", t] + (["shared"] if t in ("invoice", "shipment") else []), "turns": 5}
                for t in ["invoice", "shipment", "other", "core"]
            ],
        }
        plan = generate(data)
        self.assertEqual(plan["always"], ["core"])
        memberships = [set(g["tools"]) for g in plan["groups"].values()]
        self.assertIn({"shared", "invoice"}, memberships)
        self.assertIn({"shared", "shipment"}, memberships)
        self.assertIn({"rare"}, memberships)
        self.assertLess(simulate(data, plan)["usd"], optimize(data, partition_only=True)["oracle"]["candidate"]["usd"])
        self.assertEqual(plan, generate(data))
        self.assertFalse(simulate(data, plan)["tasks"][-1]["reads"])

    def test_generator_can_choose_no_skills(self):
        data = {
            "tools": {"ping": 15},
            "rates": self.data["rates"],
            "tasks": [{"id": "ping", "tools": ["ping"], "turns": 1}],
        }
        self.assertEqual(generate(data), {"always": ["ping"], "groups": {}})

    def test_no_extra_read_when_flat(self):
        flat = simulate(self.data, layout(self.data["tools"], {}))
        self.assertEqual(flat["tasks"][0]["reads"], [])
        self.assertAlmostEqual(flat["usd"], 1600 * 3 / 1e6)


if __name__ == "__main__":
    unittest.main()
