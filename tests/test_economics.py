import math
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from economics import (DEFAULT_FLEET, PRESETS, VideoCase, dispatcher_budget, fleet_estimate,
                       group_cases, normalized, resize_fleet, rollout, scenarios, video_tariff)
from report_pdf import build_report_pdf
from figures import comparison


class EconomicsTest(unittest.TestCase):
    def setUp(self):
        initial, monthly = video_tariff()
        self.case = VideoCase(40, 9840000 * .7, initial * 40, monthly * 40, 36)

    def test_control(self):
        case = self.case
        self.assertEqual(case.cost, 10320000)
        self.assertEqual(case.annual_target, 3440000)
        self.assertAlmostEqual(case.threshold * 100, 49.9, places=1)
        for rate, expected in ((.2, -6187200), (.4, -2054400), (.6, 2078400), (.8, 6211200)):
            self.assertAlmostEqual(case.net(rate), expected)
        self.assertAlmostEqual(case.net(case.threshold), 0)

    def test_sensitivity(self):
        self.assertEqual([rate for _, rate in scenarios(.4, 1)], [0, .4, 1])
        self.assertAlmostEqual(self.case.payback(.8), 17.69, places=2)
        self.assertTrue(math.isinf(self.case.payback(.1)))

    def test_base_changes_time_to_recover_cost_while_horizon_sets_threshold(self):
        case = self.case
        self.assertAlmostEqual(case.payback(case.threshold), case.months)
        self.assertIn("равна затратам", comparison(case, case.threshold))
        self.assertIn("не хватает", comparison(case, case.threshold - .01))
        self.assertIn("выше порога", comparison(case, case.threshold + .01))
        self.assertGreater(case.payback(.4), case.months)
        self.assertLess(case.payback(.6), case.months)
        shorter = VideoCase(case.vehicles, case.annual_exposure, case.initial, case.monthly, 12)
        self.assertEqual(shorter.payback(.6), case.payback(.6))
        self.assertGreater(shorter.threshold, case.threshold)
        self.assertIn("не покроет", comparison(shorter, 1))
        self.assertIn("Нет потерь", comparison(VideoCase(5, 0, 100, 1, 12), .6))

    def test_minimum_annual_damage(self):
        case = self.case
        floor = case.required_unit_damage(70, 40)
        self.assertEqual(floor, 307143)
        self.assertLess((floor - 1) * case.vehicles * .7 * .4, case.annual_target)
        self.assertGreaterEqual(floor * case.vehicles * .7 * .4, case.annual_target)
        self.assertIsNone(case.required_unit_damage(0, 40))
        self.assertIsNone(case.required_unit_damage(70, 0))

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

    def calculate(self, *, mixed=False, **params):
        settings = {"module_Базовый Мониторинг": False}
        if not mixed:
            # Keep the older two-group video scenario as a direct-loss control.
            settings.update(calc_mode="Прямой экономический эффект (Классический)", include_total_loss=False,
                            driver_fault_pct=70, v_eff_acc=40)
            for i, name in enumerate(PRESETS):
                settings[f"qty_input_{name}"] = (30, 10, 15, 0, 0, 0)[i]
                settings[f"va_target_{name}"] = i < 2
        self.app.session_state["quick"] = False
        self.app.session_state["direct_calculator"] = True
        self.app.session_state["scenario"] = {**settings, **params}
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

    def test_quick_caption_distinguishes_annual_inputs_from_effect_period(self):
        self.app.run()
        for months, label in [(36, "36 месяцев"), (1, "1 месяц"), (24, "24 месяца"), (111, "111 месяцев")]:
            if months != 36:
                self.app.number_input(key="scenario_widget_video_horizon").set_value(months).run()
            self.assertFalse(self.app.exception)
            caption = next(c.value for c in self.app.caption if c.value.startswith("Экспресс-диагностика"))
            text = " ".join(caption.split())
            self.assertIn("за последние 12 месяцев", text)
            self.assertIn(f"чистый эффект за {label}.", text)

    def test_transfer_quick(self):
        self.app.run()
        self.assertEqual(self.app.slider(key="scenario_widget_driver_fault_pct").value, 80)
        self.assertEqual(self.app.slider(key="scenario_widget_v_eff_acc").value, 70)
        next(b for b in self.app.button if b.label.startswith("Перенести")).click().run()
        self.assertFalse(self.app.exception)
        report = self.pdf.call_args.args[0]
        self.assertEqual(report["fleet_size"], 40)
        self.assertEqual(len(report["fleet"]), 6)
        self.assertEqual(tuple(round(x, 2) for x in report["monthly"][-1]), (36, 10320000, 15723869.45, 5403869.45))
        self.assertIn("45,9%", report["threshold"])

    def test_custom_percentages_survive_transfer(self):
        self.app.run()
        self.app.slider(key="scenario_widget_driver_fault_pct").set_value(60).run()
        self.app.slider(key="scenario_widget_v_eff_acc").set_value(0).run()
        next(b for b in self.app.button if b.label.startswith("Перенести")).click().run()
        self.assertFalse(self.app.exception)
        self.assertEqual(self.app.slider(key="scenario_widget_driver_fault_pct").value, 60)
        self.assertEqual(self.app.slider(key="scenario_widget_v_eff_acc").value, 0)
        self.assertEqual(self.pdf.call_args.args[0]["monthly"][-1][2], 0)

    def test_components_and_mileage(self):
        for indirect, severe in [(True, True), (True, False), (False, True), (False, False)]:
            report = self.calculate(mixed=True, include_total_loss=severe, video_include_hidden_losses=indirect)
            combined = 8067000 + indirect * 6.34 * 68326 + severe * 2500000 * 3480000 / 10125000
            expected = combined * .8 * .7 * 3 - 10320000
            self.assertAlmostEqual(report["direct_cases"][1][2], expected)
            if indirect:
                self.assertAlmostEqual(report["monthly"][-1][3], expected)

    def test_mixed_fleet(self):
        self.app.run()
        def verify(count, damage):
            self.assertEqual(self.app.number_input(key="scenario_widget_quick_qty").value, count)
            self.assertEqual(self.app.number_input(key="scenario_widget_quick_damage").value, damage)
        verify(40, 8067000)
        self.app.number_input(key="mix_5").set_value(12).run()
        verify(50, 8347000)
        self.app.number_input(key="scenario_widget_quick_qty").set_value(100).run()
        verify(100, 16694000)
        self.assertEqual(self.app.number_input(key="mix_5").value, 24)

    def test_actual_accidents_override_expected_not_fixed_damage(self):
        self.app.run()
        def count(n):
            self.app.number_input(key="scenario_widget_quick_count").set_value(n).run()
            return self.app.number_input(key="scenario_widget_quick_damage").value
        self.assertEqual(count(0), 0)
        self.assertEqual(count(8), 10179180)
        self.app.number_input(key="scenario_widget_quick_damage").set_value(9250000.).run()
        self.assertEqual(count(4), 9250000)
        next(b for b in self.app.button if b.label.startswith("Перенести")).click().run()
        self.assertFalse(self.app.exception)
        combined = 9250000 + 4 * 68326 + 2500000 * 3480000 / 10125000
        self.assertAlmostEqual(self.pdf.call_args.args[0]["monthly"][-1][3], combined * .8 * .7 * 3 - 10320000)

    def test_automatic_damage_and_explicit_zero(self):
        self.app.session_state["scenario"] = {"include_total_loss": False, "video_include_hidden_losses": False}
        self.app.run()
        def field(name):
            return self.app.number_input(key="scenario_widget_quick_" + name)

        for count in (80, 1, 25):
            field("qty").set_value(count).run()
            self.assertEqual(field("damage").value, fleet_estimate(resize_fleet(DEFAULT_FLEET, count))[0])
            self.assertNotIn("quick_damage", self.app.session_state["scenario"])
        field("unit_damage").set_value(350000.).run()
        self.assertEqual(field("damage").value, 8750000)
        field("damage").set_value(0.).run()
        field("qty").set_value(10).run()
        self.assertEqual(field("damage").value, 0)
        field("damage").set_value(123456.).run()
        field("qty").set_value(12).run()
        self.assertEqual(field("damage").value, 123456)
        self.app.button(key="restore_unit_damage").click().run()
        self.assertEqual(field("damage").value, 4200000)
        self.app.radio(key="scenario_widget_currency").set_value("₸ (KZT)").run()
        field("qty").set_value(8).run()
        self.assertAlmostEqual(field("damage").value, 2800000 * 6.13)
        field("count").set_value(4).run()
        next(b for b in self.app.button if b.label.startswith("Перенести")).click().run()
        self.assertFalse(self.app.exception)
        report = self.pdf.call_args.args[0]
        self.assertEqual(report["fleet_size"], 8)
        self.assertAlmostEqual(report["direct_cases"][1][2], (2800000 * .8 * .7 * 3 - 2064000) * 6.13)

    def test_expected_vs_fixed_incidents(self):
        self.calculate()
        name = "Магистральный тягач (Фура)"
        qty_key = "scenario_widget_qty_input_" + name
        count_key = "scenario_widget_acc_" + name
        self.app.number_input(key=qty_key).set_value(1).run()
        self.assertAlmostEqual(self.app.number_input(key=count_key).value, .16)
        self.app.number_input(key=count_key).set_value(3.).run()
        self.app.number_input(key=qty_key).set_value(25).run()
        self.assertEqual(self.app.number_input(key=count_key).value, 3.)
        self.app.button(key="auto_count_0").click().run()
        self.assertAlmostEqual(self.app.number_input(key=count_key).value, 4.)
        self.assertFalse(self.app.exception)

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
        self.assertEqual(tuple(round(x, 2) for x in report["monthly"][-1]), (1, 6121200, 229600, -5891600))
        self.assertEqual(report["direct_cases"][1][2], -5890400)
        self.assertEqual(report["video_rows"][0][2], "-1 200")

    def test_discounts(self):
        report = self.calculate(insurance_discount=20, insurance_start_month=13)
        self.assertAlmostEqual(report["monthly"][11][2], 229600 * 12)
        self.assertAlmostEqual(report["monthly"][12][2], 229600 * 13 + 61666.666666666664)
        self.assertIn("49,9%", report["threshold"])

    def test_score_intersection(self):
        report = self.calculate(**{"module_Безопасное вождение": True, "sd_eff_acc": 50,
                                    "sd_eff_fuel": 0., "sd_eff_to": 0})
        gross = (9840000 * .7 * .7 + 15 * (7 / 40) * 650000 * .7 * .5) * 3
        self.assertAlmostEqual(report["monthly"][-1][2], gross)
        self.assertAlmostEqual(report["direct_cases"][1][2], 6888000 * .5 * .4 * 3 - 10320000)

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
        self.assertGreater(report["monthly"][-1][3], -2054400)

    def test_pilot_separate(self):
        report = self.calculate(pilot_control_km=200000, pilot_control_accidents=5, pilot_control_damage=600000,
                                pilot_video_km=100000, pilot_video_accidents=1, pilot_video_damage=150000,
                                pilot_before_km=100000, pilot_before_accidents=2, pilot_reference_km=100000,
                                pilot_reference_accidents=3)
        self.assertEqual(report["pilot_rows"][0][-1], "-60.0%")
        self.assertEqual(report["pilot_rows"][1][-1], "-50.0%")
        self.assertEqual(len(report["pilot_changes"]), 2)
        self.assertAlmostEqual(report["monthly"][-1][-1], -2054400)

    def test_kzt(self):
        report = self.calculate(currency="₸ (KZT)", video_horizon=120)
        self.assertAlmostEqual(report["monthly"][35][-1], -2054400 * 6.13)
        self.assertEqual(len(report["monthly"]), 120)
        self.app.radio(key="scenario_widget_currency").set_value("₽ (RUB)").run()
        self.assertAlmostEqual(self.pdf.call_args.args[0]["monthly"][35][-1], -2054400)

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
