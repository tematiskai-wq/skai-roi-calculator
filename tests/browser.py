"""Local end-to-end checks. Never send a request to a real form or CRM."""
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright


def direct_only(page):
    page.locator("#risks summary").click()
    page.locator("#useIndirect").uncheck()
    page.locator("#useSevere").uncheck()
    page.locator("#risks summary").click()


def widget(page):
    page.goto("http://127.0.0.1:8502/web/")
    expect(page.locator('label[for="fleet"]')).to_have_text("ТС в расчёте")
    expect(page.locator("#perCar")).to_contain_text("на одно ТС")
    expect(page.locator("#share")).to_have_value("80")
    expect(page.locator("#range")).to_have_value("80")
    expect(page.locator("#plus")).to_have_accessible_name("Добавить одно ТС")
    expect(page.locator("#minus")).to_have_accessible_name("Убрать одно ТС")
    page.evaluate("""() => {
        window.events = [];
        document.addEventListener('skai:conversion', e => events.push(e.detail.step));
    }""")
    for width in [320, 390, 785, 1024, 1440]:
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        expect(page.locator("#loss")).to_have_text("7 487 557 ₽")
        expect(page.locator("#ten")).to_have_text("748 756 ₽")
        expect(page.locator("#thirty")).to_contain_text("2 246 267 ₽")
    page.locator("#open").click()
    expect(page.locator("#send")).to_be_disabled()
    expect(page.locator("#fallback .cta")).to_have_attribute("href", "https://skai.online/contacts/#feedback")
    page.locator("#close").click()
    page.locator("#unknownDamage").check()
    expect(page.locator("#loss")).to_have_text("—")
    direct_only(page)
    page.locator("#events").fill("8")
    page.locator("#average").fill("1230000")
    page.locator("#unknownShare").check()
    expect(page.locator("#warning")).to_contain_text("Допущение")
    page.locator("#share").fill("101")
    expect(page.locator("#ten")).to_have_text("—")
    page.locator("#share").fill("0")
    expect(page.locator("#loss")).to_have_text("0 ₽")
    page.locator("#share").fill("70")
    page.locator("#plus").click()
    expect(page.locator("#fleet")).to_have_value("41")
    page.locator("#minus").click()
    page.evaluate("""() => {
        window.skaiShowFeedback = (dialog, target) => {
            window.props = {};
            window.fake = {identification: {id: 21}, setProperty: (k,v) => { props[k]=v; }};
            window.fire = name => window.dispatchEvent(new CustomEvent("b24:form:" + name, {detail: {object: fake}}));
            fire('init');
        };
    }""")
    page.locator("#open").click()
    text = page.evaluate("props.skai_roi").replace("\xa0", " ")
    assert all(v in text for v in ["40 ТС", "9 840 000", "6 888 000", "688 800", "2 066 400", "гипотеза"])
    page.evaluate("fire('send')")
    assert "success" not in page.evaluate("events")
    page.evaluate("fire('send:success')")
    assert page.evaluate("events") == ["open", "start", "open", "submit", "success"]
    page.locator(".skai-feedback-close").click()
    page.wait_for_function("props.skai_roi === ''")
    page.locator("#paybackTab").click()
    expect(page.locator("#threshold")).to_have_text("49,9%")
    page.locator("#check1").check()
    page.locator("#plan").click()
    expect(page.locator("#steps")).to_contain_text("до 20 ТС")
    expect(page.locator("#steps")).not_to_contain_text("Причины ДТП и пробег")
    page.locator("#request").click()
    text = page.evaluate("props.skai_roi").replace("\xa0", " ")
    assert all(v in text for v in ["Пилот", "40 ТС", "49,9%", "+4 144 800", "Причины ДТП"])
    assert "150 000 ₽" not in text and "3 000 ₽" not in text
    page.locator(".skai-feedback-close").click()
    page.wait_for_function("props.skai_roi === ''")
    page.locator("#lossesTab").click()
    page.evaluate("""() => {
        const widget = document.querySelector("skai-calculator");
        widget.setAttribute("endpoint", "/local-test");
        widget.setAttribute("policy-url", "/test-policy");
    }""")
    posts = []

    def mock(route):
        posts.append(route.request.post_data_json)
        route.fulfill(json={"success": len(posts) == 2})

    page.route("http://127.0.0.1:8502/local-test", mock)
    page.locator("#open").click()
    page.locator("[name=name]").fill("Тест")
    page.locator("[name=company]").fill("Тест")
    page.locator("#contact").fill("test@example.invalid")
    page.locator("#send").click()
    assert not posts
    page.locator("[name=consent]").check()
    page.locator("#send").click()
    expect(page.locator("#status")).to_contain_text("Не удалось")
    page.locator("#send").click()
    expect(page.locator("#status")).to_contain_text("принята")
    assert posts[0]["calculation"]["loss"] == 6888000
    assert page.evaluate("events.slice(-4)") == ["submit", "error", "submit", "success"]
    page.locator("#close").click()
    page.locator("#reset").click()
    page.locator("#fleet").fill("80")
    page.locator("#paybackTab").click()
    page.locator("#plan").click()
    page.locator("#request").click()
    for field in ("name", "company", "contact"):
        page.locator(f"[name={field}]").fill("test@example.invalid")
    page.locator("[name=consent]").check()
    page.locator("#send").click()
    expect(page.locator("#status")).to_contain_text("Не удалось")
    pilot = posts[-1]["calculation"]
    assert not set(pilot).intersection({"equipment", "subscription", "initial", "monthly", "videoKit", "videoMonthly"})
    assert pilot["example"] and pilot["assumption"] and pilot["damageMode"] == "fleet"
    assert pilot["share"] == 80 and pilot["base"] == 70
    assert pilot["damage"] == 16134000 and round(pilot["scenarios"][1]["net"]) == 10807739
    assert [g["count"] for g in pilot["mix"]] == [40, 16, 8, 8, 4, 4]
    assert pilot["distance"] == 6960000 and pilot["useIndirect"] and pilot["useSevere"]
    print("Widget, Bitrix24 interface and mocked HTTP form passed")


def web_calculators(page, folder):
    page.goto("http://127.0.0.1:8502/web/")
    for mode in ("losses", "payback"):
        page.locator(f"#{mode}Tab").click()
        for width in [320, 390, 600, 785, 1024, 1440]:
            page.set_viewport_size({"width": width, "height": 900})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert page.locator("skai-calculator").evaluate("""host => [...host.shadowRoot.querySelectorAll(
                'article,header,.bar-row,.controls,.value')].every(e => e.scrollWidth <= e.clientWidth+1)""")
        with page.expect_download() as save:
            page.locator("#pdf").click()
        pdf = folder / f"{mode}.pdf"
        save.value.save_as(pdf)
        assert pdf.read_bytes().startswith(b"%PDF-")
        assert "A4" in subprocess.check_output(["pdfinfo", pdf]).decode()
    expect(page.locator("#equipment,#subscription")).to_have_count(0)
    expect(page.locator("#goal")).to_contain_text("3 440 000 ₽")
    expect(page.locator("#base")).to_have_value("70")
    expect(page.locator("#damageCheck")).to_contain_text("153 572 ₽")
    expect(page.locator("#term")).to_have_text("18,9 мес.")
    expect(page.locator("#threshold")).to_have_text("45,9%")
    expect(page.locator("#interpretation")).to_contain_text("выше порога на 24,1 п. п.")
    for i, amount in enumerate(["+911 335 ₽", "+5 403 869 ₽", "+9 896 404 ₽"]):
        expect(page.locator(f"#net{i}")).to_have_text(amount)
    # Also exercise mixed positive and negative effects with manually entered rates.
    page.locator("#edit").click()
    page.locator("#share").fill("70")
    page.locator("#edit").click()
    page.locator("#payback summary").click()
    page.locator("#base").fill("40")
    expect(page.locator("#damageCheck")).to_contain_text("307 143 ₽")
    expect(page.locator("#term")).to_have_text("61,0 мес.")
    expect(page.locator("#interpretation")).to_contain_text("не хватает 12,5 п. п.")
    for i, amount in enumerate(["−6 389 033 ₽", "−2 458 065 ₽", "+1 472 902 ₽"]):
        expect(page.locator(f"#net{i}")).to_have_text(amount)
    bars = [e.bounding_box() for e in page.locator(".scale i").all()]
    for negative in bars[:2]:
        assert abs(negative["x"] + negative["width"] - bars[2]["x"]) < 1
    page.locator("#months").fill("12")
    expect(page.locator("#term")).to_have_text("61,0 мес.")
    expect(page.locator("#net1")).to_have_text("−4 819 355 ₽")
    expect(page.locator("#threshold")).to_have_text("113,6%")
    expect(page.locator("#interpretation")).to_contain_text("не покроет")
    page.locator("#months").fill("0")
    expect(page.locator("#term")).to_have_text("—")
    expect(page.locator("#pdf")).to_be_disabled()
    expect(page.locator("#threshold")).to_have_text("—")
    page.locator("#months").fill("36")
    page.locator("#base").fill("0")
    expect(page.locator("#term")).to_have_text("Не окупается")
    expect(page.locator("#threshold")).to_have_text("52,5%")
    expect(page.locator("#damageCheck")).to_contain_text("экономии от предотвращения ДТП нет")
    page.locator("#base").fill("60")
    expect(page.locator("#term")).to_have_text("28,9 мес.")
    expect(page.locator("#interpretation")).to_contain_text("выше порога на 7,5 п. п.")
    expect(page.locator("#threshold")).to_have_text("52,5%")
    expect(page.locator("#net1")).to_have_text("+1 472 902 ₽")
    expect(page.locator("#net2")).to_have_text("+5 403 869 ₽")
    page.locator("#edit").click()
    page.locator("#fleet").fill("1000")
    expect(page.locator("#summary")).to_contain_text("233 986 152 ₽")
    expect(page.locator("#threshold")).to_have_text("52,5%")
    page.locator("#damage").fill("9840000")
    expect(page.locator("#interpretation")).to_contain_text("не покроет")
    page.locator("#share").fill("0")
    expect(page.locator("#threshold")).to_have_text("—")
    expect(page.locator("#net0")).to_have_text("−258 000 000 ₽")
    page.locator("#lossesTab").click()
    expect(page.locator("#fleet")).to_have_value("1000")
    page.locator("#unknownDamage").check()
    page.locator("#next").click()
    expect(page.locator("#plan")).to_be_disabled()
    expect(page.locator("#events")).to_be_visible()
    page.locator("#reset").click()
    expect(page.locator("#range")).to_have_value("80")
    expect(page.locator("#share")).to_have_value("80")
    expect(page.locator("#base")).to_have_value("70")
    expect(page.locator("#threshold")).to_have_text("45,9%")
    expect(page.locator("#net1")).to_have_text("+5 403 869 ₽")
    print("Website payback, scenarios, shared inputs, layout, PDF and edge cases passed")


def dynamic_damage(page):
    page.goto("http://127.0.0.1:8502/web/")
    page.set_viewport_size({"width": 390, "height": 844})
    def amount():
        return "".join(page.locator("#damage").input_value().split())

    expect(page.locator("#indirectValue")).to_have_text("433 187 ₽")
    expect(page.locator("#severeValue")).to_have_text("859 259 ₽")
    page.locator("#unitDetails > summary").click()
    expect(page.locator(".skai-group strong")).to_have_text(["16", "20", "17,5", "12", "10", "8"])
    expect(page.locator("#fleetRate")).to_have_text("15,85")
    expect(page.locator("#fleetCount")).to_have_text("6,34")
    expect(page.locator("#fleetAverage")).to_have_text("1 272 397 ₽")
    page.locator("#group0 summary").click()
    expect(page.locator("#groupCount0")).to_have_text("3,2")
    expect(page.locator("#groupDamage0")).to_have_text("4 960 000 ₽")
    expect(page.locator("#severeYears")).to_have_text("2,91")
    expect(page.locator("#severeRate")).to_have_text("0,344")
    page.locator("#mix summary").click()
    page.locator("#qty5").fill("12")
    expect(page.locator("#fleet")).to_have_value("50")
    assert amount() == "8347000"
    expect(page.locator("#severeValue")).to_have_text("933 333 ₽")
    page.locator("#risks summary").click()
    page.locator("#actualEvents").fill("-1")
    expect(page.locator("#pdf")).to_be_disabled()
    page.locator("#actualEvents").fill("0")
    expect(page.locator("#fleetAverage")).to_have_text("—")
    assert amount() == "0"
    expect(page.locator("#loss")).to_have_text("746 667 ₽")
    page.locator("#actualEvents").fill("8")
    assert amount() == "9352381"
    expect(page.locator("#fleetDamage")).to_have_text("9 352 381 ₽")
    expect(page.locator("#fleetRate")).to_have_text("16")
    expect(page.locator("#indirectValue")).to_have_text("546 608 ₽")
    page.locator("#severeKm").fill("0")
    expect(page.locator("#pdf")).to_be_disabled()
    page.locator("#useSevere").uncheck()
    expect(page.locator("#loss")).to_have_text("7 919 191 ₽")
    page.locator("#reset").click()
    direct_only(page)
    page.locator("#plus").click()
    assert amount() == "8315000"
    page.locator("#minus").click()
    assert amount() == "8067000"
    page.locator("#fleet").fill("")
    assert amount() == ""
    expect(page.locator("#ten")).to_have_text("—")
    page.locator("#fleet").fill("20")
    assert amount() == "4033500"
    expect(page.locator("#loss")).to_have_text("3 226 800 ₽")
    expect(page.locator("#perCar")).to_contain_text("161 340 ₽")
    page.locator("#unitDetails > summary").click()
    page.locator("#unitDamage").fill("-1")
    expect(page.locator("#pdf")).to_be_disabled()
    page.locator("#unitDamage").fill("400000")
    assert amount() == "8000000"
    page.locator("#next").click()
    expect(page.locator("#summary")).to_contain_text("Оценка")
    expect(page.locator("#net1")).to_have_text("+8 280 000 ₽")
    page.locator("#edit").click()
    page.locator("#fleet").fill("40")
    assert amount() == "16000000"
    expect(page.locator("#net1")).to_have_text("+16 560 000 ₽")
    page.locator("#damage").fill("5000000")
    page.locator("#fleet").fill("5")
    assert amount() == "5000000"
    expect(page.locator("#threshold")).to_have_text("10,8%")
    page.locator("#unknownDamage").check()
    page.locator("#events").fill("2")
    page.locator("#average").fill("125000")
    page.locator("#fleet").fill("10")
    expect(page.locator("#summary")).to_contain_text("250 000 ₽")
    page.locator("#events").fill("0")
    expect(page.locator("#summary")).to_contain_text("Потери за год 0 ₽")
    page.locator("#unknownDamage").uncheck()
    assert amount() == "5000000"
    page.locator("#damage").fill("0")
    page.locator("#minus").click()
    assert amount() == "0"
    page.locator("#autoDamage").click()
    assert amount() == "3600000"
    page.locator("#reset").click()
    page.locator("#plus").click()
    assert amount() == "8315000"
    print("Automatic, per-vehicle, event and manual damage modes passed")


def check_fonts(page):
    """Check actual rendered glyphs, since a CSS family may silently fall back."""
    page.wait_for_function("""() => [...document.fonts].filter(
        f => f.family.includes('TT Firs Neue') && f.status === 'loaded'
    ).length === 2""")
    page.evaluate("document.fonts.ready")
    session = page.context.new_cdp_session(page)
    try:
        session.send("DOM.enable")
        session.send("CSS.enable")
        root = session.send("DOM.getDocument")["root"]["nodeId"]
        for selector, face in [("h1", "TTFirsNeue-DemiBold"), (".skai-box small", "TTFirsNeue-Regular")]:
            node = session.send("DOM.querySelector", {"nodeId": root, "selector": selector})["nodeId"]
            fonts = session.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
            assert any(f["isCustomFont"] and f["postScriptName"] == face and f["glyphCount"]
                       for f in fonts), (selector, fonts)
    finally:
        session.detach()
    assert not page.evaluate("""performance.getEntriesByType('resource').some(r => r.name.includes('TTFirsNeue-'))""")


def manager(page, folder):
    page.set_viewport_size({"width": 1440, "height": 950})
    page.goto("http://127.0.0.1:8501/")
    expect(page.locator(".skai-hero")).to_contain_text("45,9%")
    check_fonts(page)
    with page.expect_download() as save:
        page.get_by_text("Скачать PDF", exact=True).click()
    handout = folder / "express.pdf"
    save.value.save_as(handout)
    text = subprocess.check_output(["pdftotext", "-layout", handout, "-"]).decode()
    assert "Данные о ДТП за 12 месяцев · Чистый эффект за 36 мес." in " ".join(text.split())
    assert "45,9%" in text and "5 403 869" in text and text.count("\f") == 1
    assert "153 572" in text and "201 675" in text and "На старте" not in text
    assert "433 187" in text and "859 259" in text
    assert "подберите ТС" in " ".join(text.split())
    page.get_by_text("Перенести в подробный расчёт", exact=True).click()
    download = page.locator(".st-key-download_report_pdf").get_by_text("Скачать PDF", exact=True)
    download.wait_for()
    expect(page.locator(".st-key-skai-result-project")).to_contain_text("5 403 869")
    check_fonts(page)
    with page.expect_download() as save:
        download.click()
    pdf = folder / "skai.pdf"
    save.value.save_as(pdf)
    content = subprocess.check_output(["pdftotext", "-layout", pdf, "-"]).decode()
    first = content.split("\f")[0]
    assert all(v in first for v in ["45,9%", "3 440 000", "5 403 869", "План пилота"])
    assert "CAPEX" not in content and "OPEX" not in content
    assert "Затраты и эффект по месяцам" in content
    page.get_by_text("Сохранение и загрузка параметров", exact=True).click()
    with page.expect_download() as save:
        page.get_by_text("Скачать сценарий (.json)", exact=True).click()
    scenario = folder / "scenario.json"
    save.value.save_as(scenario)
    payload = json.loads(scenario.read_text())
    assert payload["settings"]["driver_fault_pct"] == 80
    assert payload["settings"]["v_eff_acc"] == 70
    assert "quick_count" not in payload["settings"]
    assert not {"v_cap", "v_op", "quick_damage"}.intersection(payload["settings"])
    horizon = page.locator(".st-key-scenario_widget_video_horizon input")
    horizon.fill("12")
    horizon.press("Enter")
    expect(page.locator(".skai-bars")).to_contain_text("−2 198 710")
    upload = page.locator('input[type="file"]')
    upload.set_input_files(scenario)
    expect(page.locator(".skai-bars")).to_contain_text("+5 403 869")
    expect(horizon).to_have_value("36")
    for version, data, result in [
        ("1.5", {"settings": {"include_total_loss": False}}, "+6 211 200"),
        ("1.4", {"currency": "₸ (KZT)", "v_cap": 120000 * 6.13}, "₸"),
        ("1.6", {"settings": {"v_cap": 1, "v_op": 0}}, "−2 054 400"),
        ("1.7", {"settings": {}}, "−2 458 065"),
        ("1.7", {"settings": {"driver_fault_pct": 150}}, "Ошибка чтения файла"),
    ]:
        upload.set_input_files({"name": f"{version}.json", "mimeType": "application/json",
                                "buffer": json.dumps({"version": version, **data}).encode()})
        expect(page.locator("[data-testid=stSidebar]" if result == "Ошибка чтения файла" else ".skai-bars")).to_contain_text(result)
    expect(page.locator("[data-testid=stException]")).to_have_count(0)
    print("Manager quick transfer, PDF, JSON roundtrip, legacy and invalid input passed")


def check_card_spacing(page, *, quick):
    cards = [page.locator(".skai-hero"), *page.locator(".skai-box").all()]
    assert len(cards) == 3
    if quick:
        cards.insert(0, page.locator(".st-key-skai-card-quick"))
        cards.append(page.get_by_text("При снижении на 70% экономия до затрат"))
    boxes = [card.bounding_box() for card in cards]
    for upper, lower in zip(boxes, boxes[1:]):
        gap = lower["y"] - upper["y"] - upper["height"]
        assert 15 <= gap <= 17, (page.viewport_size, boxes)


def mobile(page):
    page.goto("http://127.0.0.1:8501/")
    expect(page.locator(".skai-hero")).to_contain_text("45,9%")
    expect(page.locator(".st-key-skai-card-quick")).to_contain_text("ТС в расчёте")
    check_fonts(page)
    check_card_spacing(page, quick=True)
    amount = page.locator(".st-key-scenario_widget_quick_damage input")
    def display_value():
        return amount.evaluate('e=>getComputedStyle(e.parentElement,"::before").content')

    assert "8 067 000" in display_value()
    amount.focus()
    assert "8 067 000" not in display_value()
    expect(amount).to_have_value("8067000")
    page.get_by_text("Пример · 201 675", exact=False).first.click()
    expect(page.locator(".skai-group strong")).to_have_text(["16", "20", "17,5", "12", "10", "8"])
    page.locator(".skai-group summary").first.click()
    expect(page.locator(".skai-group[open]")).to_contain_text("4 960 000 ₽")
    expect(page.locator(".skai-estimate")).to_contain_text("15,85")
    expect(page.locator(".skai-estimate")).to_contain_text("1 272 397 ₽")
    page.get_by_text("Косвенный ущерб и тяжёлые ДТП", exact=True).first.click()
    expect(page.locator(".st-key-skai-card-quick")).to_contain_text("68 326 ₽")
    expect(page.locator(".st-key-skai-card-quick")).to_contain_text("0,344")
    for width in [320, 390, 412, 820, 1024, 1440]:
        page.set_viewport_size({"width": width, "height": 844})
        page.wait_for_timeout(300)
        assert page.locator(".skai-estimate,.skai-group,.skai-figures").evaluate_all(
            "els=>els.every(e=>e.scrollWidth<=e.clientWidth+1)")
    page.set_viewport_size({"width": 390, "height": 844})
    page.get_by_text("Сценарии снижения потерь", exact=True).first.click()
    slider = page.get_by_role("slider", name="Базовое снижение, %")
    expect(slider).to_have_attribute("aria-valuetext", "70")
    expect(page.locator(".skai-term")).to_have_text("18,9 мес.")
    slider.focus()
    for _ in range(25):
        page.keyboard.press("ArrowLeft")
    expect(page.locator(".skai-term.short")).to_have_text("37,3 мес.")
    slider.press("ArrowRight")
    expect(page.locator(".skai-term.met")).to_have_text("35,9 мес.")
    expect(page.get_by_text("При снижении на 46% экономия до затрат")).to_contain_text("3 444 276")
    expect(page.locator(".skai-comparison")).to_contain_text("выше порога на 0,1 п. п.")
    expect(page.locator(".skai-threshold")).to_contain_text("45,9%")
    expect(page.locator(".skai-bar-row").nth(1)).to_contain_text("+12 828")
    slider.press("Home")
    expect(page.locator(".skai-term")).to_have_text("Не окупается")
    expect(page.locator(".skai-threshold")).to_contain_text("45,9%")
    page.get_by_text("Пропустить мастер и открыть калькулятор").click()
    page.locator(".st-key-download_report_pdf").wait_for()
    expect(page.locator(".st-key-skai-result-priority")).to_contain_text("С каких ТС начать")
    for width in [320, 390, 412, 820, 1024]:
        page.set_viewport_size({"width": width, "height": 844})
        page.wait_for_timeout(450)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator(".skai-hero").evaluate("e => e.scrollWidth <= e.clientWidth")
        if width <= 412:
            check_card_spacing(page, quick=False)
    expect(page.locator("[data-testid=stException]")).to_have_count(0)
    print("Manager mobile layout passed")


if __name__ == "__main__":
    with sync_playwright() as pw, TemporaryDirectory() as temp:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        desktop = browser.new_page()
        desktop.set_default_timeout(15000)
        widget(desktop)
        web_calculators(desktop, Path(temp))
        dynamic_damage(desktop)
        manager(desktop, Path(temp))
        mobile(browser.new_page(is_mobile=True, has_touch=True, color_scheme="dark", viewport={"width": 390, "height": 844}))
        browser.close()
