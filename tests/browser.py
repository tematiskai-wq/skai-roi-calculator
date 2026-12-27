"""Local end-to-end checks. Never send a request to a real form or CRM."""
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright


def widget(page):
    page.goto("http://127.0.0.1:8502/web/")
    expect(page.locator('label[for="fleet"]')).to_have_text("ТС в расчёте")
    expect(page.locator("#perCar")).to_contain_text("на одно ТС")
    expect(page.locator("#plus")).to_have_accessible_name("Добавить одно ТС")
    expect(page.locator("#minus")).to_have_accessible_name("Убрать одно ТС")
    page.evaluate("""() => {
        window.events = [];
        document.addEventListener('skai:conversion', e => events.push(e.detail.step));
    }""")
    for width in [320, 390, 785, 1024, 1440]:
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        expect(page.locator("#loss")).to_have_text("6 888 000 ₽")
        expect(page.locator("#ten")).to_have_text("688 800 ₽")
        expect(page.locator("#thirty")).to_contain_text("2 066 400 ₽")
    page.locator("#open").click()
    expect(page.locator("#send")).to_be_disabled()
    expect(page.locator("#fallback .cta")).to_have_attribute("href", "https://skai.online/contacts/#feedback")
    page.locator("#close").click()
    page.locator("#unknownDamage").check()
    expect(page.locator("#loss")).to_have_text("—")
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
    expect(page.locator("#threshold")).to_have_text("37,2%")
    page.locator("#check1").check()
    page.locator("#plan").click()
    expect(page.locator("#steps")).to_contain_text("до 20 ТС")
    expect(page.locator("#steps")).not_to_contain_text("Причины ДТП и пробег")
    page.locator("#request").click()
    text = page.evaluate("props.skai_roi").replace("\xa0", " ")
    assert all(v in text for v in ["Пилот", "40 ТС", "7 680 000", "37,2%", "+585 600", "Причины ДТП"])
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
    expect(page.locator("#goal")).to_contain_text("2 560 000 ₽")
    for i, amount in enumerate(["−3 547 200 ₽", "+585 600 ₽", "+4 718 400 ₽"]):
        expect(page.locator(f"#net{i}")).to_have_text(amount)
    bars = [e.bounding_box() for e in page.locator(".scale i").all()]
    assert abs(bars[0]["x"] + bars[0]["width"] - bars[1]["x"]) < 1
    assert bars[1]["x"] == bars[2]["x"]
    page.locator("#months").fill("12")
    expect(page.locator("#net1")).to_have_text("−3 004 800 ₽")
    expect(page.locator("#threshold")).to_have_text("83,6%")
    page.locator("#months").fill("0")
    expect(page.locator("#pdf")).to_be_disabled()
    expect(page.locator("#threshold")).to_have_text("—")
    page.locator("#months").fill("36")
    page.locator("summary").click()
    page.locator("#base").fill("60")
    expect(page.locator("#net2")).to_have_text("+8 851 200 ₽")
    page.locator("#edit").click()
    page.locator("#fleet").fill("1000")
    expect(page.locator("#interpretation")).to_contain_text("не покроет")
    page.locator("#share").fill("0")
    expect(page.locator("#threshold")).to_have_text("—")
    expect(page.locator("#net0")).to_have_text("−192 000 000 ₽")
    page.locator("#equipment").fill("0")
    page.locator("#subscription").fill("0")
    expect(page.locator("#threshold")).to_have_text("0,0%")
    expect(page.locator("#net2")).to_have_text("0 ₽")
    page.locator("#lossesTab").click()
    expect(page.locator("#fleet")).to_have_value("1000")
    page.locator("#unknownDamage").check()
    page.locator("#next").click()
    expect(page.locator("#plan")).to_be_disabled()
    expect(page.locator("#events")).to_be_visible()
    page.locator("#reset").click()
    expect(page.locator("#threshold")).to_have_text("37,2%")
    expect(page.locator("#net1")).to_have_text("+585 600 ₽")
    print("Website payback, scenarios, shared inputs, layout, PDF and edge cases passed")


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
    expect(page.locator(".skai-hero")).to_contain_text("37,2%")
    check_fonts(page)
    with page.expect_download() as save:
        page.get_by_text("Скачать PDF", exact=True).click()
    handout = folder / "express.pdf"
    save.value.save_as(handout)
    text = subprocess.check_output(["pdftotext", "-layout", handout, "-"]).decode()
    assert "37,2%" in text and "585 600" in text and text.count("\f") == 1
    assert "подберите ТС" in " ".join(text.split())
    count = page.locator(".st-key-scenario_widget_quick_count input")
    count.fill("8")
    count.press("Enter")
    page.get_by_text("Перенести в подробный расчёт", exact=True).click()
    download = page.locator(".st-key-download_report_pdf").get_by_text("Скачать PDF", exact=True)
    download.wait_for()
    expect(page.locator(".st-key-skai-result-project")).to_contain_text("585 600")
    check_fonts(page)
    with page.expect_download() as save:
        download.click()
    pdf = folder / "skai.pdf"
    save.value.save_as(pdf)
    content = subprocess.check_output(["pdftotext", "-layout", pdf, "-"]).decode()
    first = content.split("\f")[0]
    assert all(v in first for v in ["37,2%", "2 560 000", "585 600", "План пилота"])
    assert "Затраты и эффект по месяцам" in content
    page.get_by_text("Сохранение и загрузка параметров", exact=True).click()
    with page.expect_download() as save:
        page.get_by_text("Скачать сценарий (.json)", exact=True).click()
    scenario = folder / "scenario.json"
    save.value.save_as(scenario)
    payload = json.loads(scenario.read_text())
    assert payload["settings"]["quick_count"] == 8
    horizon = page.locator(".st-key-scenario_widget_video_horizon input")
    horizon.fill("12")
    horizon.press("Enter")
    expect(page.locator(".skai-bars")).to_contain_text("−3 004 800")
    upload = page.locator('input[type="file"]')
    upload.set_input_files(scenario)
    expect(page.locator(".skai-bars")).to_contain_text("+585 600")
    expect(horizon).to_have_value("36")
    for version, data, result in [
        ("1.5", {"settings": {}}, "+8 851 200"),
        ("1.4", {"currency": "₸ (KZT)", "v_cap": 120000 * 6.13}, "₸"),
        ("1.6", {"settings": {"driver_fault_pct": 150}}, "Ошибка чтения файла"),
    ]:
        upload.set_input_files({"name": f"{version}.json", "mimeType": "application/json",
                                "buffer": json.dumps({"version": version, **data}).encode()})
        expect(page.locator("[data-testid=stSidebar]" if version == "1.6" else ".skai-bars")).to_contain_text(result)
    expect(page.locator("[data-testid=stException]")).to_have_count(0)
    print("Manager quick transfer, PDF, JSON roundtrip, legacy and invalid input passed")


def check_card_spacing(page, *, quick):
    cards = [page.locator(".skai-hero"), *page.locator(".skai-box").all()]
    assert len(cards) == 3
    if quick:
        cards.insert(0, page.locator(".st-key-skai-card-quick"))
        cards.append(page.get_by_text("При снижении на 10% экономия до затрат"))
    boxes = [card.bounding_box() for card in cards]
    for upper, lower in zip(boxes, boxes[1:]):
        gap = lower["y"] - upper["y"] - upper["height"]
        assert 15 <= gap <= 17, (page.viewport_size, boxes)


def mobile(page):
    page.goto("http://127.0.0.1:8501/")
    expect(page.locator(".skai-hero")).to_contain_text("37,2%")
    expect(page.locator(".st-key-skai-card-quick")).to_contain_text("ТС в расчёте")
    check_fonts(page)
    check_card_spacing(page, quick=True)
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
        manager(desktop, Path(temp))
        mobile(browser.new_page(is_mobile=True, has_touch=True, color_scheme="dark", viewport={"width": 390, "height": 844}))
        browser.close()
