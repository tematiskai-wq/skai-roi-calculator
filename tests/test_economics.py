import math
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from economics import VideoCase, dispatcher_budget, group_cases, normalized, rollout, scenarios
from report_pdf import build_report_pdf


class EconomicsTest(unittest.TestCase):
    def setUp(self):
        self.case = VideoCase(40, 9840000 * .7, 4800000, 80000, 36)

    def test_control(self):
        case = self.case
        self.assertEqual(case.cost, 7680000)
        self.assertEqual(case.annual_target, 2560000)
        self.assertAlmostEqual(case.threshold * 100, 37.2, places=1)
        for rate, expected in ((.2, -3547200), (.4, 585600), (.6, 4718400), (.8, 8851200)):
            self.assertAlmostEqual(case.net(rate), expected)
        self.assertAlmostEqual(case.net(case.threshold), 0)

    def test_sensitivity(self):
        self.assertEqual([rate for _, rate in scenarios(.4, 1)], [0, .4, 1])
        self.assertAlmostEqual(self.case.payback(.8), 12.66, places=2)
        self.assertTrue(math.isinf(self.case.payback(.1)))

    def test_no_damage_or_cost(self):
        self.assertEqual(VideoCase(5, 0, 0, 0, 12).threshold, 0)
        self.assertTrue(math.isinf(VideoCase(5, 0, 0, 1, 1).threshold))
        self.assertGreater(VideoCase(5, 100, 500, 1, 12).threshold, 1)

    def test_control_rates(self):
        self.assertEqual(normalized(100000, 1, 150000), (10, 1500000))
        self.assertEqual(normalized(200000, 5, 600000), (25, 3000000))
        self.assertIsNone(normalized(0, 5, 600000))

    def test_dispatcher_no_overlap(self):
        hourly, remaining = dispatcher_budget(84000, 1, 12, 240)
        self.assertEqual(hourly, 500)
        self.assertEqual(remaining, 75000)
        hourly, remaining = dispatcher_budget(84000, 1, 800, 200)
        self.assertAlmostEqual(hourly * 6500, 84000 * 12)
        self.assertAlmostEqual(remaining, 0)
        self.assertEqual(dispatcher_budget(84000, 0, 10, 10), (0, 0))

    def test_rollout_after_scoring(self):
        params = dict(qty=2, mileage=50000, accidents_year=2, accident_cost=10000)
        groups = group_cases({"A": params, "B": params, "empty": dict(params, qty=0)},
                             .5, {"groups": ["A"], "acc_eff": .5}, 500, 10, 12, .5)
        self.assertEqual([g[0] for g in groups], ["B", "A"])
        self.assertEqual(rollout(groups, .5, 0), (2000, 2480, 5020))
        self.assertEqual(rollout(groups, .5, 6), (1000, 2360, 3890))
        self.assertEqual(rollout(groups, .5, 12), rollout(groups[:1], .5, 0))


class ApplicationTest(unittest.TestCase):
    def setUp(self):
        fonts = patch("brand_fonts.font_css", return_value="")
        fonts.start()
        self.addCleanup(fonts.stop)
        self.app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=20)
        spy = patch("report_pdf.build_report_pdf", wraps=build_report_pdf)
        self.pdf = spy.start()
        self.addCleanup(spy.stop)

    def calculate(self, **params):
        self.app.session_state["quick"] = False
        self.app.session_state["direct_calculator"] = True
        self.app.session_state["scenario"] = {"module_Базовый Мониторинг": False, **params}
        self.app.run()
        self.assertFalse(self.app.exception)
        return self.pdf.call_args.args[0]

    def test_wizard(self):
        self.app.run()
        next(b for b in self.app.button if b.label == "Пройти мастер").click().run()
        for step in range(5):
            self.assertEqual(self.app.session_state["wizard_step"], step)
            self.app.button(key="wizard_next").click().run()
            self.assertFalse(self.app.exception)
        self.assertTrue(self.pdf.called)

    def test_transfer_quick(self):
        self.app.run()
        self.app.number_input(key="scenario_widget_quick_count").set_value(8).run()
        next(b for b in self.app.button if b.label.startswith("Перенести")).click().run()
        self.assertFalse(self.app.exception)
        report = self.pdf.call_args.args[0]
        self.assertEqual(report["fleet_size"], 40)
        self.assertEqual(tuple(round(x, 2) for x in report["monthly"][-1]), (36, 7680000, 8265600, 585600))
        self.assertIn("37,2%", report["threshold"])

    def test_commercial_group_preserves_saved_scenario_key(self):
        key = "Легкий коммерческий транспорт / Корпоративные авто"
        label = "Лёгкий коммерческий транспорт / Корпоративные ТС"
        self.app.session_state["scenario"] = {"quick_group": key, "quick_count": 8}
        self.app.run()
        self.assertIn(label, self.app.selectbox(key="scenario_widget_quick_group").options)
        next(b for b in self.app.button if b.label.startswith("Перенести")).click().run()
        self.assertFalse(self.app.exception)
        self.assertEqual(self.app.session_state["scenario"][f"qty_input_{key}"], 40)
        self.assertEqual(self.pdf.call_args.args[0]["fleet"][0][:2], (label, 40))

    def test_full_horizon_and_extra_fees(self):
        report = self.calculate(video_horizon=1, extra_capex=1000, extra_opex=200)
        self.assertEqual(tuple(round(x, 2) for x in report["monthly"][-1]), (1, 4881200, 229600, -4651600))
        self.assertEqual(report["direct_cases"][1][2], -4650400)
        self.assertEqual(report["video_rows"][0][2], "-1 200")

    def test_discounts(self):
        report = self.calculate(insurance_discount=20, insurance_start_month=13)
        self.assertAlmostEqual(report["monthly"][12][2], 229600 * 12)
        self.assertAlmostEqual(report["monthly"][13][2], 229600 * 13 + 61666.666666666664)
        self.assertIn("37,2%", report["threshold"])

    def test_score_intersection(self):
        report = self.calculate(**{"module_Безопасное вождение": True, "sd_eff_acc": 50,
                                    "sd_eff_fuel": 0., "sd_eff_to": 0})
        gross = (9840000 * .7 * .7 + 1690000 * .7 * .5) * 3
        self.assertAlmostEqual(report["monthly"][-1][2], gross)
        self.assertAlmostEqual(report["direct_cases"][1][2], 6888000 * .5 * .4 * 3 - 7680000)

    def test_fuel_sequential(self):
        report = self.calculate(**{"module_Безопасное вождение": True, "module_Контроль топлива": True,
                                    "module_Базовый Мониторинг": True, "eff_fuel_False": 10.,
                                    "f_target_Легкий коммерческий транспорт / Корпоративные авто": True})
        self.assertEqual(report["expenses"][0][2], "2 160 039")

    def test_hidden_not_added_twice(self):
        report = self.calculate(calc_mode="Полный TCO расчет (С учетом скрытых потерь, резерва и ФОТ)",
                                video_include_hidden_losses=True)
        self.assertEqual(report["video_rows"][2][2], report["summary"][-1][1].removesuffix(" ₽"))
        self.assertEqual(report["video_rows"][0][2], "0")
        self.assertGreater(report["monthly"][-1][3], 585600)

    def test_pilot_separate(self):
        report = self.calculate(pilot_control_km=200000, pilot_control_accidents=5, pilot_control_damage=600000,
                                pilot_video_km=100000, pilot_video_accidents=1, pilot_video_damage=150000,
                                pilot_before_km=100000, pilot_before_accidents=2, pilot_reference_km=100000,
                                pilot_reference_accidents=3)
        self.assertEqual(report["pilot_rows"][0][-1], "-60.0%")
        self.assertEqual(report["pilot_rows"][1][-1], "-50.0%")
        self.assertEqual(len(report["pilot_changes"]), 2)
        self.assertAlmostEqual(report["monthly"][-1][-1], 585600)

    def test_kzt(self):
        report = self.calculate(currency="₸ (KZT)", video_horizon=120)
        self.assertAlmostEqual(report["monthly"][36][-1], 585600 * 6.13)
        self.assertEqual(len(report["monthly"]), 121)
        self.app.radio(key="scenario_widget_currency").set_value("₽ (RUB)").run()
        self.assertAlmostEqual(self.pdf.call_args.args[0]["monthly"][36][-1], 585600)

    def test_no_modules(self):
        report = self.calculate(**{"module_Видеоаналитика": False})
        self.assertEqual(tuple(round(x, 2) for x in report["monthly"][-1]), (36, 0, 0, 0))
        self.assertEqual(report["summary"][4][1], "Н/Д")

    def test_empty_fleet(self):
        self.app.run()
        self.app.button(key="wizard_skip").click().run()
        for widget in self.app.number_input:
            if "qty_input_" in widget.key:
                widget.set_value(0)
        self.app.run()
        self.assertFalse(self.app.exception)
        self.assertTrue(any("хотя бы для одного" in w.value for w in self.app.warning))
