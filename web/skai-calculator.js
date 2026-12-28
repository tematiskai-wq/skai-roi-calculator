// Standalone SKAI calculators. All amounts are in RUB.
(async () => {
  if (customElements.get("skai-calculator")) return;
  const script = document.currentScript;
  const asset = path => {
    const url = new URL(path, script.src);
    url.search = new URL(script.src).search;
    return url.href;
  };
  const logo = script.dataset.logo || asset("../assets/skai-logo.svg");
  const stylesheet = script.dataset.css || asset("skai-calculator.css");
  const number = new Intl.NumberFormat("ru-RU", {maximumFractionDigits: 0});
  const money = n => n == null ? "—" : number.format(n) + "\u00a0₽";
  const signed = n => n == null ? "—" : (n < -.5 ? "−" : n >= .5 ? "+" : "") + money(Math.abs(n));
  const percent = n => n == null ? "—" : n > 0 && n < .05 ? "<0,1%" :
    n > 100 && n < 100.05 ? ">100%" : n.toLocaleString("ru-RU", {minimumFractionDigits:1, maximumFractionDigits:1}) + "%";
  const checks = ["Ущерб после страховых выплат", "Причины ДТП и пробег по группам", "Тариф и стоимость монтажа"];
  async function loadModel() {
    const response = await fetch(asset("model.json"));
    if (!response.ok) throw new Error("SKAI model unavailable");
    return response.json();
  }
  const model = await loadModel();
  if (customElements.get("skai-calculator")) return;
  const {videoKit, videoMonthly, groups} = model;
  const initialMix = groups.map(g => g.qty);
  const sum = values => values.reduce((total, x) => total + x, 0);
  const decimal = value => value == null ? "—" : value.toLocaleString("ru-RU", {maximumFractionDigits:3});
  const ratio = value => value > 0 && value < .005 ? "<0,01" :
    value.toLocaleString("ru-RU", {maximumFractionDigits:2});
  const defaultIndirect = Math.round(model.downtimeDays * model.driverMonthly / model.workingDays
    + model.reviewHours * model.dispatcherMonthly / model.workingHours);

  function resizeFleet(weights, count) {
    const total = sum(weights);
    if (!total) return resizeFleet(initialMix, count);
    // Integer remainders avoid floating point tie-breaks when group proportions match.
    const parts = weights.map((qty, index) => {
      const product = BigInt(qty) * BigInt(count);
      return {index, qty:Number(product / BigInt(total)), rest:Number(product % BigInt(total))};
    });
    const remaining = count - sum(parts.map(p => p.qty));
    [...parts].sort((a,b) => b.rest - a.rest).slice(0, remaining).forEach(p => p.qty++);
    return parts.map(p => p.qty);
  }

  function fleetEstimate(mix) {
    const counts = groups.map((g,i) => mix[i] * g.per100 / 100);
    return {
      events:sum(counts),
      direct:Math.round(sum(groups.map((g,i) => counts[i] * g.accident_cost))),
      distance:sum(groups.map((g,i) => mix[i] * g.mileage))
    };
  }

  // Matches VideoCase and scenarios in economics.py. Missing figures never become zero.
  function calculate({vehicles, mix, estimate, damage, damageMode, unitDamage, accidents, average, share, assumption,
                      months, base, spread, useIndirect, indirectUnit, actualEvents, invalidCount, useSevere, severeExtra, severeKm}) {
    if (damageMode === "fleet") {
      damage = vehicles === null || invalidCount ? null : actualEvents === null ? estimate.direct :
        Math.round(estimate.direct * actualEvents / estimate.events);
      unitDamage = vehicles ? damage / vehicles : null;
    }
    if (damageMode === "unit") damage = vehicles !== null && unitDamage !== null ? vehicles * unitDamage : null;
    if (damageMode === "accidents") damage = accidents === 0 ? 0 :
      accidents !== null && average !== null ? accidents * average : null;
    if (!Number.isSafeInteger(damage) || damage > 1e14) damage = null;
    const count = invalidCount ? null : damageMode === "accidents" ? accidents : actualEvents ?? (vehicles ? estimate.events : null);
    const distance = vehicles ? estimate.distance : null;
    const indirect = !useIndirect || count === 0 ? 0 :
      count === null || indirectUnit === null ? null : count * indirectUnit;
    const severe = !useSevere ? 0 : !severeKm || severeExtra === null || distance === null ?
      null : distance / severeKm * severeExtra;
    const combined = invalidCount || [damage, indirect, severe, vehicles].includes(null) ? null : damage + indirect + severe;
    const loss = combined === null || share === null ? null : combined * share / 100;
    const annual = {vehicles, mix:groups.map((g,i) => ({type:g.title, count:mix[i]})),
      damage, damageMode, unitDamage, accidents, average, share, assumption, count, distance,
      estimatedCount:damageMode !== "accidents" && actualEvents === null,
      useIndirect, indirectUnit, indirect, useSevere, severeExtra, severeKm, severe, combined,
      estimated: damageMode !== "total", example: damageMode === "fleet",
      loss, saving10: loss === null ? null : loss * .1, saving30: loss === null ? null : loss * .3,
      currency:"RUB", periodMonths:12};
    const total = vehicles === null || months === null ? null : vehicles * (videoKit + videoMonthly * months);
    const target = total === null ? null : total * 12 / months;
    const threshold = target === null || !loss ? null : target / loss * 100;
    const requiredDamage = months && share && base ?
      Math.ceil((videoKit + videoMonthly * months) * 12 * 10000 / (months * share * base)) : null;
    const rates = [Math.max(0, base - spread), base, Math.min(100, base + spread)];
    const scenarios = rates.map(rate => ({
      rate, net: total === null || loss === null ? null : (loss * rate / 100 * months / 12) - total
    }));
    return {...annual, months, total, target, threshold, requiredDamage, base, spread, scenarios};
  }

  function damageBasis(c) {
    if (c.damageMode === "fleet" || c.damageMode === "unit") return (c.example ? "Пример" : "Оценка") + " · " + money(c.unitDamage) + " на ТС в год";
    if (c.damageMode === "accidents") return (c.accidents ?? "—") + " ДТП" + (c.accidents === 0 ? "" : " × " + money(c.average));
    return "Сумма за весь парк";
  }

  const mixLabel = c => c.mix.filter(g => g.count).map(g => g.type + " " + g.count).join(" · ");
  const breakdown = c => `Прямой ущерб ${money(c.damage)} · Косвенный ${money(c.indirect)} · Риск тяжёлых ДТП ${money(c.severe)}`;

  // Time to recover the investment at the selected reduction. The threshold
  // answers the inverse question, holding the requested horizon fixed.
  function paybackTerm(c) {
    if (!c.vehicles || c.loss === null || !c.months) return "—";
    const monthlyNet = c.loss * c.base / 1200 - c.vehicles * videoMonthly;
    if (monthlyNet <= 0) return "Не окупается";
    const term = c.vehicles * videoKit / monthlyNet;
    return (term < .05 ? "<0,1" : term.toLocaleString("ru-RU", {
      minimumFractionDigits:1, maximumFractionDigits:1
    })) + " мес.";
  }

  function comparison(c) {
    if (c.threshold === null || c.threshold > 100) return conclusion(c);
    const gap = c.base - c.threshold;
    if (Math.abs(gap) < 1e-9) return "В этом сценарии экономия равна затратам.";
    if (Math.abs(gap) < .05) return gap < 0 ? "До порога не хватает менее 0,1 п. п." : "Снижение чуть выше порога.";
    const delta = Math.abs(gap).toLocaleString("ru-RU", {maximumFractionDigits:1});
    return gap < 0 ? `До порога не хватает ${delta} п. п.` : `Снижение выше порога на ${delta} п. п.`;
  }

  function conclusion(c) {
    if (c.loss === null) return "Уточните данные за год, чтобы рассчитать порог окупаемости.";
    if (c.total === null) return "Укажите срок расчёта от 1 до 120 месяцев.";
    if (!c.loss) return "При нулевых потерях экономия от предотвращения ДТП не покроет затраты.";
    if (c.threshold > 100) return "Даже полное устранение этих потерь не покроет затраты за выбранный срок.";
    if (c.scenarios[1].net < -.005) return `При снижении потерь на ${c.base}% затраты не окупятся за ${c.months} мес. Необходимое снижение — ${percent(c.threshold)}.`;
    return `Чтобы покрыть затраты за ${c.months} мес., нужно снизить потери по вине водителей на ${percent(c.threshold)}.`;
  }

  const paths = {
    download: '<path d="M12 3v12m-5-5 5 5 5-5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4"/>',
    losses: '<path d="M3 3v18h18M7 8v8m5-5v5m5-11v11"/>',
    payback: '<path d="M2 17l7-7 4 4 8-9m-6 0h6v6"/>',
    reset: '<path d="M3 5v6h6M3.3 11a9 9 0 1 1 2.3 7"/>',
    pencil: '<path d="M15 5l4 4M4 16 17 3a2.8 2.8 0 0 1 4 4L8 20l-5 1z"/>',
    arrow: '<path d="M3 12h18m-7-7 7 7-7 7"/>',
    clipboard: '<rect x="5" y="4" width="14" height="18" rx="2"/><rect x="9" y="2" width="6" height="4" rx="1.5" fill="white"/><path d="M9 11h6m-6 5h6"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-9v.5"/>',
    sliders: '<path d="M3 7h3m4 0h11M3 17h11m4 0h3"/><circle cx="8" cy="7" r="2"/><circle cx="16" cy="17" r="2"/>'
  };
  const icon = key => `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">${paths[key]}</svg>`;
  const field = (id, label, value, unit, length=12) => `
    <div><label for="${id}">${label}</label>
      <div class="controls"><input id="${id}" inputmode="numeric" value="${value}" maxlength="${length}">${unit}</div>
    </div>`;
  const figures = rows => `<dl class="skai-figures">${rows.map(([label, id]) =>
    `<div><dt>${label}</dt><dd id="${id}"></dd></div>`).join("")}</dl>`;
  const groupDetails = groups.map((group,i) => `
    <details class="skai-group" id="group${i}">
      <summary><span>${group.title}<small id="groupQty${i}"></small></span><strong>${decimal(group.per100)}</strong></summary>
      ${figures([["Пробег на ТС в год","groupKm"+i],["Ущерб за одно ДТП","groupCost"+i],
                 ["ДТП за год","groupCount"+i],["Ущерб за год","groupDamage"+i]])}
    </details>`).join("");
  const template = document.createElement("template");
  template.innerHTML = `
    <section aria-labelledby="heading">
      <header>
        <div class="brand"><img alt="SKAI"><span>Видеоаналитика</span></div>
        <div id="views" role="group" aria-label="Выберите расчёт">
          <button id="lossesTab">${icon("losses")} Потери от ДТП</button>
          <button id="paybackTab">${icon("payback")} Окупаемость</button>
        </div>
        <button id="pdf" class="outline" aria-label="Скачать PDF">${icon("download")} <span>Скачать</span> PDF</button>
      </header>
      <p id="pdfStatus" role="status" hidden></p>
      <h1 id="heading"></h1>
      <p id="intro" class="subtitle">Оцените, что даст снижение потерь на&nbsp;10%.</p>
      <div id="profile" class="subtitle line" hidden>
        <span id="summary"></span>
        <button id="edit" class="link" aria-controls="calculator">${icon("pencil")} <span>Изменить данные</span></button>
      </div>
      <div class="cards" id="inputs">
        <article id="calculator">
          <div class="line"><h2>Данные за 12 месяцев</h2>
            <button id="reset" class="link" title="Вернуть исходный пример" aria-label="Сбросить расчёт">${icon("reset")} <span>Сбросить</span></button></div>
          <div>
            <label for="fleet">ТС в расчёте</label>
            <div class="controls"><input id="fleet" inputmode="numeric" value="${sum(initialMix)}" maxlength="9">
              <button id="minus" aria-label="Убрать одно ТС">−</button>
              <button id="plus" aria-label="Добавить одно ТС">+</button>
            </div>
            <details id="mix" class="adjust">
              <summary class="link"><span id="mixLabel"></span></summary>
              <p class="hint">Задайте число ТС в каждой группе. Если изменить общее количество, сохраним пропорции с округлением до целых ТС.</p>
              <div class="pairs">${groups.map((g,i)=>field("qty"+i,g.title,g.qty,"",9)).join("")}</div>
              <p class="hint" id="km"></p>
            </details>
          </div>
          <div>
            <div class="line"><label for="damage">Прямой ущерб после страховки</label>
              <label class="choice"><input type="checkbox" id="unknownDamage">Не знаю</label></div>
            <div id="exact">
              <div class="controls"><input id="damage" inputmode="numeric" maxlength="19" aria-describedby="damageSource">₽</div>
              <div id="damageSource">
                <details id="unitDetails" class="adjust">
                  <summary class="link"><span id="unitLabel"></span></summary>
                  ${field("unitDamage","Прямой ущерб на ТС в год","","₽",15)}
                  <button class="link" id="fromMix" hidden>Вернуть оценку по группам</button>
                  <div class="skai-estimate" id="derivation">
                    <div class="skai-estimate-title">ДТП на 100 ТС в год</div>
                    <div class="skai-estimate-info">Частота и ущерб после страховых выплат приведены для примера. Нажмите на группу, чтобы увидеть расчёт.</div>
                    ${groupDetails}
                    ${figures([["ДТП за год","fleetCount"],["ДТП на 100 ТС","fleetRate"],["В среднем за ДТП","fleetAverage"],["Ущерб по группам","fleetDamage"]])}
                    <div id="mixNote" class="skai-estimate-info"></div>
                  </div>
                </details>
                <div id="manual" class="line" hidden>
                  <span class="hint">Сумма за весь парк</span>
                  <button class="link" id="autoDamage">${icon("reset")} Считать по ТС</button>
                </div>
              </div>
            </div>
            <div id="estimate" hidden>
              <p class="hint">Оцените ущерб по числу ДТП и средним расходам после выплат. Если данных нет, оставьте поля пустыми.</p>
              <div class="controls"><input aria-label="Число ДТП" id="events" placeholder="Число ДТП" inputmode="numeric" maxlength="8"></div>
              <div class="controls"><input aria-label="Средний ущерб" id="average" placeholder="Средний ущерб" inputmode="numeric" maxlength="15">₽</div>
            </div>
          </div>
          <details id="risks" class="adjust">
            <summary class="link">Косвенный ущерб и тяжёлые ДТП</summary>
            <div id="countEdit">
              ${field("actualEvents", "Число ДТП за год, если известно","","",8)}
              <p class="hint">Уточняет оценку по группам и косвенный ущерб. Введённую вручную сумму за парк или на одно ТС сохраняем.</p>
            </div>
            <label class="check"><input type="checkbox" id="useIndirect" checked>Простой и разбор ДТП</label>
            <div id="indirectInputs">
              ${field("indirectUnit", "Косвенный ущерб на одно ДТП",number.format(defaultIndirect),"₽",15)}
              ${figures([["ДТП за год","indirectCount"],["Косвенный ущерб за год","indirectTotal"]])}
              <p class="hint">В примере учтены ${model.downtimeDays} рабочих дней простоя по стоимости времени водителя и ${model.reviewHours} часов на разбор ДТП.</p>
            </div>
            <label class="check"><input type="checkbox" id="useSevere" checked>Риск тяжёлых ДТП</label>
            <div id="severeInputs">
              ${field("severeExtra","Дополнительный ущерб за случай",number.format(model.severeExtra),"₽",15)}
              ${field("severeKm","Пробег на одно тяжёлое ДТП",number.format(model.severeKm),"км",15)}
              ${figures([["Пробег парка за год","annualKm"],["Интервал, лет","severeYears"],
                         ["Тяжёлых ДТП в год","severeRate"],["Риск за год","severeTotal"]])}
              <p class="hint">Пробег парка делим на пробег между тяжёлыми ДТП и умножаем на дополнительный ущерб.</p>
            </div>
            <p class="hint">Указывайте только суммы сверх уже учтённых убытков. Отключите статьи, если они уже вошли в ваши данные.</p>
          </details>
          <div>
            <div class="line"><label for="share">Доля ущерба по вине водителей</label>
              <label class="choice"><input type="checkbox" id="unknownShare">Не знаю</label></div>
            <div class="controls"><input id="share" value="${model.driverFaultPct}" inputmode="numeric" maxlength="3">%</div>
            <input id="range" type="range" aria-label="Доля ущерба, %" min="0" max="100" value="${model.driverFaultPct}">
          </div>
          <p class="hint with-icon">${icon("info")} <span id="assumption"></span></p>
        </article>
        <article class="result" id="losses">
          <div>
            <h2>Оценка потерь по вине водителей</h2>
            <div class="value" aria-live="polite"><span id="loss"></span> <small>в год</small></div>
            <p class="note" id="perCar"></p>
          </div>
          <div class="loss-parts">
            <h3>Потери парка до учёта вины</h3>
            <p>Прямой ущерб <b id="directValue"></b></p>
            <p>Косвенный ущерб <b id="indirectValue"></b></p>
            <p>Риск тяжёлых ДТП <b id="severeValue"></b></p>
          </div>
          <div>
            <h3>Если снизить эти потери на 10%</h3>
            <div class="value mint"><span id="ten"></span> <small>в год</small></div>
            <p id="thirty"></p>
            <p class="note">До затрат на внедрение</p>
            <p class="warning" id="warning" role="status"></p>
          </div>
          <button class="cta" id="open">Запросить аудит автопарка ${icon("arrow")}</button>
        </article>
        <article id="pricing" hidden>
          <h2>Условия окупаемости</h2>
          ${field("months","Срок расчёта","36","мес.",3)}
          <p class="with-icon">${icon("info")} <span id="damageCheck"></span></p>
        </article>
      </div>
      <div id="payback" hidden>
        <p id="paybackNotice" role="status" hidden></p>
        <article class="result" id="target" aria-live="polite">
          <div><h2>Срок окупаемости</h2><strong id="term"></strong><p id="reduction"></p></div>
          <div><h2><span id="limitLabel"></span> —&nbsp;<span id="threshold"></span></h2>
            <p id="interpretation"></p><p class="note" id="goal"></p></div>
        </article>
        <div class="cards breakdown">
          <article>
            <h2 id="effectTitle">Чистый эффект</h2>
            <p>Если потери по вине водителей снизятся на…</p>
            <div id="chart">${[0,1,2].map(i=>`
              <div class="bar-row"><strong id="rate${i}"></strong><div class="scale" aria-hidden="true"><i></i></div><b id="net${i}"></b></div>`).join("")}
            </div>
            <p class="hint">Сценарии для обсуждения. Результат не гарантирован.</p>
            <details>
              <summary class="link">${icon("sliders")} Изменить сценарии</summary>
              <div class="bounds">
                <label for="base">Базовое снижение <output id="baseLabel"></output></label>
                <input type="range" id="base" min="0" max="100" value="${model.baseReductionPct}">
                <p class="hint">Снижение потерь меняет срок окупаемости и чистый эффект. Порог зависит от затрат, потерь по вине водителей и срока расчёта.</p>
                <label for="spread">Отклонение от базы <output id="spreadLabel"></output></label>
                <input type="range" id="spread" min="0" max="100" value="20">
              </div>
            </details>
          </article>
          <article id="audit">
            <h2>Что проверить на аудите</h2>
            ${checks.map((text,i)=>`<label class="check"><input type="checkbox" id="check${i}">${text}</label>`).join("")}
            <button class="cta" id="plan">Составить план пилота ${icon("arrow")}</button>
          </article>
        </div>
      </div>
      <footer>
        <div class="with-icon">${icon("clipboard")} <span id="context"></span></div>
        <button class="link" id="next">Рассчитать окупаемость ${icon("arrow")}</button>
      </footer>
    </section>
    <dialog aria-labelledby="planTitle" id="pilot">
      <div class="line"><h2 id="planTitle">План пилота</h2>
        <button class="close" id="closePlan" aria-label="Закрыть">×</button></div>
      <ol id="steps"></ol>
      <button class="cta" id="request">Обсудить пилот ${icon("arrow")}</button>
      <button class="link" id="planPdf">${icon("download")} Скачать план в PDF</button>
    </dialog>
    <dialog id="lead" aria-labelledby="auditTitle">
      <form>
        <div class="line"><h2 id="auditTitle">Аудит автопарка</h2><button type="button" aria-label="Закрыть" class="close" id="close">×</button></div>
        <p id="preview"></p>
        <div id="fallback" hidden>
          <p>Сохраните расчёт в PDF и обсудите его со специалистом SKAI. Данные не отправляются автоматически.</p>
          <a class="cta" href="https://skai.online/contacts/#feedback" rel="noopener noreferrer" target="_blank">Перейти к форме SKAI ${icon("arrow")}</a>
          <a href="tel:+78002506077">8 800 250-60-77</a>
        </div>
        <div id="contactFields" hidden>
          <label>Имя<input name="name" required autocomplete="given-name" maxlength="100" pattern=".*\\S.*"></label>
          <label>Компания<input name="company" required autocomplete="organization" maxlength="160" pattern=".*\\S.*"></label>
          <label>Телефон или электронная почта<input id="contact" name="contact" required maxlength="200"></label>
          <label class="choice"><input type="checkbox" name="consent" required>
            <span>Соглашаюсь на обработку персональных данных и передачу расчёта. <a id="policy" target="_blank" rel="noopener">Условия обработки</a></span></label>
          <button class="cta" id="send">Отправить заявку</button>
          <p role="status" id="status"></p>
        </div>
      </form>
    </dialog>`;

  // The SKAI theme moves one Bitrix24 form between the page and a native dialog.
  // Keep the property scoped to this dialog so unrelated requests stay clean.
  let crm, active;
  function attach(form) {
    if (String(form?.identification?.id) !== "21" || typeof form.setProperty !== "function") return;
    crm = form;
    active?.populate();
  }
  window.addEventListener("b24:form:init", event => attach(event.detail?.object));
  if (Array.isArray(window.skaiForms21)) window.skaiForms21.forEach(attach);
  for (const [event, step] of [["send", "submit"], ["send:success", "success"], ["send:error", "error"]]) {
    window.addEventListener("b24:form:" + event, e => {
      if (active && crm && e.detail?.object === crm) active.track(step);
    });
  }

  function showSiteForm(calculation, track, returnTo) {
    const modal = document.createElement("dialog");
    modal.className = "skai-feedback-dialog";
    const pilot = calculation.view === "payback";
    const title = pilot ? "Обсудить пилот" : "Запросить аудит автопарка";
    modal.setAttribute("aria-label", title);
    modal.innerHTML = `
      <button class="skai-feedback-close" aria-label="Закрыть" type="button">×</button>
      <div class="skai-feedback">
        <div class="skai-feedback-intro"><h2>${title}</h2><p></p></div>
        <div class="skai-feedback-fields"></div>
      </div>`;
    const intro = modal.querySelector("p");
    const detail = [
      pilot ? "Пилот видеоаналитики" : "Аудит автопарка за 12 мес.",
      (calculation.vehicles ?? "—") + " ТС",
      mixLabel(calculation), damageBasis(calculation), breakdown(calculation),
      (calculation.estimatedCount ? "оценка " : "") + decimal(calculation.count) + " ДТП, " + decimal(calculation.distance) + " км",
      "доля " + (calculation.share ?? "—") + "%" + (calculation.assumption ? " (гипотеза)" : ""),
      "потери " + money(calculation.loss), "экономия до затрат при 10% " + money(calculation.saving10),
      "при 30% " + money(calculation.saving30),
      pilot ? calculation.months + " мес., порог " + percent(calculation.threshold) : "",
      pilot ? calculation.scenarios.map(s => s.rate + "% → " + signed(s.net)).join(", ") : "",
      pilot && calculation.checked.length ? "Проверено: " + calculation.checked.join(", ") : ""
    ].filter(Boolean).join(" · ");
    intro.textContent = calculation.loss === null ? "Уточним исходные данные на аудите." :
      (calculation.example ? "Пример · " : "") + calculation.vehicles + " ТС · " + money(calculation.loss) + " потерь в год"
      + (pilot ? " · порог " + percent(calculation.threshold) : "");
    active = {track, populate() {
      if (!crm) return;
      try {
        crm.setProperty("skai_roi", detail);
      } catch {
        intro.textContent = "Автозаполнение недоступно. Укажите данные в комментарии.";
      }
    }};
    modal.querySelector("button").onclick = () => modal.close();
    modal.addEventListener("close", () => {
      active = null;
      try { crm?.setProperty("skai_roi", ""); } finally {
        modal.remove();
        returnTo.focus();
      }
    }, {once:true});
    document.body.append(modal);
    modal.showModal();
    active.populate();
    window.skaiShowFeedback(modal, modal.querySelector(".skai-feedback-fields"));
  }

  function pilotSteps(c) {
    const remaining = checks.filter(text => !c.checked.includes(text));
    const peers = Math.floor(c.vehicles / 2);
    return [
      remaining.length ? "Сверьте данные для расчёта. " + remaining.join(" · ") + "." :
        "Зафиксируйте проверенные данные за последние 12 месяцев как исходный уровень.",
      peers ? `Для парка из ${c.vehicles} ТС подберите две сопоставимые группы до ${peers} ТС в каждой. В одной подключите видеоаналитику.` :
        "Для сравнения подберите сопоставимое ТС без видеоаналитики на другом маршруте или в другом парке.",
      "Сравните ущерб на 1 млн км до и после подключения в обеих группах. Учитывайте сезон, маршруты и загрузку.",
      c.threshold > 0 && c.threshold <= 100 ?
        `Ориентир для окупаемости за ${c.months} мес. — снижение потерь по вине водителей на ${percent(c.threshold)}. Для всего парка это ${money(c.target)} в год.` :
        conclusion(c) + " Согласуйте условия до запуска пилота.",
      "Если ДТП или пробега недостаточно для вывода, продлите наблюдение. Снижение числа предупреждений само по себе не доказывает экономию."
    ];
  }

  // The axis follows the negative minimum and the positive maximum on one scale.
  function bars(scenarios) {
    const values = scenarios.map(s => s.net ?? 0);
    const low = Math.min(0,...values), high = Math.max(0,...values);
    const span = high - low;
    const zero = span ? -low / span : .5;
    return {zero, widths:values.map(n => span ? n / span : 0)};
  }

  function renderPayback(root, c) {
    const el = id => root.getElementById(id);
    const text = (id, value) => { el(id).textContent = value; };
    const source = c.example ? "Пример · " : c.estimated ? "Оценка · " : "";
    text("summary", `${source}${c.vehicles ?? "—"} ТС · Потери за год ${money(c.combined)} · Доля вины ${c.share ?? "—"}%${c.assumption ? " (оценка)" : ""}`);
    const actual = c.vehicles && c.combined !== null ? money(c.combined / c.vehicles) : "—";
    text("damageCheck", !c.months || c.share === null ? "Уточните срок расчёта и долю ущерба по вине водителей." :
      !c.requiredDamage ? "При нулевой доле вины или нулевом снижении потерь экономии от предотвращения ДТП нет." :
      `При снижении на ${c.base}% внедрение окупится, если потери до учёта вины составляют от ${money(c.requiredDamage)} на ТС в год. В расчёте — ${actual}.`);
    text("context", breakdown(c) + ". Суммы за год до учёта вины.");
    const term = paybackTerm(c);
    text("term", term);
    el("term").classList.toggle("long", term.length > 10);
    el("term").classList.toggle("warning", c.scenarios[1].net < -1e-7);
    el("term").classList.toggle("mint", c.scenarios[1].net !== null && c.scenarios[1].net >= -1e-7);
    text("reduction", `При снижении потерь на ${c.base}%`);
    text("limitLabel", c.months ? `Порог за ${c.months} мес.` : "Порог окупаемости");
    text("threshold", percent(c.threshold));
    text("interpretation", comparison(c));
    text("goal", c.total === null ? "" : `Цель — ${money(c.target)} в год · Затраты за весь срок — ${money(c.total)}`);
    text("effectTitle", c.months ? `Чистый эффект за ${c.months}\u00a0мес.` : "Чистый эффект");
    text("baseLabel", c.base + "%");
    text("spreadLabel", "±" + c.spread + " п. п.");
    const {zero,widths} = bars(c.scenarios);
    el("chart").style.setProperty("--zero", zero * 100 + "%");
    c.scenarios.forEach(({rate, net}, i) => {
      text("rate" + i, rate + "%");
      text("net" + i, signed(net));
      const row = el("net" + i).parentElement;
      row.classList.toggle("negative", net < -.5);
      row.classList.toggle("positive", net >= .5);
      const bar = row.querySelector("i");
      bar.style.left = (zero + Math.min(0, widths[i])) * 100 + "%";
      bar.style.width = Math.abs(widths[i]) * 100 + "%";
    });
  }

  // A single A4 page at 218 dpi. The browser rasterizes the site's typeface locally.
  function downloadReport(c, image) {
    const canvas = document.createElement("canvas");
    canvas.width = 620 * 3;
    canvas.height = 877 * 3;
    const ctx = canvas.getContext("2d");
    ctx.scale(3,3);
    const ink = "#101d34", muted = "#465b77", blue = "#166eff", light = "#eaf3ff";
    const roi = c.view === "payback";
    const box = (x,y,w,h,fill,r=0) => {
      ctx.fillStyle = fill;
      ctx.beginPath();
      ctx.roundRect(x,y,w,h,r);
      ctx.fill();
    };
    const font = (size,bold) => {ctx.font = `${bold ? 600 : 400} ${size}px "TT Firs Neue",Arial,sans-serif`;};
    const line = (str,x,y,size,color=ink,bold=false,width=540,align="left") => {
      font(size,bold);
      ctx.fillStyle = color;
      ctx.textAlign = align;
      ctx.fillText(str,x,y,width);
    };
    const wrap = (str,x,y,width,size=12,color=ink) => {
      font(size,false);
      let row = "";
      for (const word of str.split(" ")) {
        if (row && ctx.measureText(row + " " + word).width > width) {
          line(row,x,y,size,color,false,width);
          row = "";
          y += size * 1.32;
        }
        row += (row ? " " : "") + word;
      }
      line(row,x,y,size,color,false,width);
      return y + size * 1.32;
    };
    box(0,0,620,877,"#fff");
    ctx.drawImage(image,36,26,90,30);
    line("Видеоаналитика",140,46,15,ink,true);
    line(new Date().toLocaleDateString("ru-RU"),584,46,12,muted,false,170,"right");
    line(roi ? "Окупится ли видеоаналитика?" : "Потери автопарка от ДТП",36,96,29,ink,true);
    wrap(`${c.example ? "Пример · " : ""}${c.vehicles} ТС · ${mixLabel(c)}`,36,113,548,11,muted);
    box(36,140,548,123,ink,18);
    line(roi ? `Срок окупаемости при снижении на ${c.base}%` : "Потери по вине водителей",56,167,16,"#ffffff",true);
    line(roi ? paybackTerm(c) : money(c.loss) + " в год",56,208,37,
      roi && c.scenarios[1].net < -1e-7 ? "#ffd574" : "#71f7b7",true,roi ? 280 : 502);
    if (roi) {
      line(`Порог за ${c.months} мес.`,386,167,16,"#ffffff",true,174);
      line(percent(c.threshold),386,208,34,"#ffffff",true,174);
    }
    line(roi ? `Необходимая экономия — ${money(c.target)} в год` : `На одно ТС — ${money(c.loss/c.vehicles)} в год`,56,240,15,"#a7d6ff",true,502);
    const rows = [
      ["Потери до учёта вины",money(c.combined)],
      [c.assumption ? "Доля вины (гипотеза)" : "Доля вины водителей",c.share + "%"],
      [roi ? "Общие затраты" : "Потери в месяц",money(roi ? c.total : c.loss/12)]
    ];
    rows.forEach(([heading,amount],i) => {
      const x = 36 + i * 186;
      box(x,278,176,68,light,12);
      line(heading,x+12,301,12,muted,false,151);
      line(amount,x+12,329,18,ink,true,151);
    });
    line(breakdown(c),36,365,11,muted);
    line(damageBasis(c) + " · " + (c.estimatedCount ? "Оценка " : "") + decimal(c.count) + " ДТП · Пробег " + decimal(c.distance) + " км",36,381,11,muted);
    let y = 399;
    if (roi) {
      line(`Потери по вине водителей — ${money(c.loss)} в год. Срок расчёта — ${c.months} мес.`,36,y,12,muted);
      if (c.requiredDamage) line(`При снижении на ${c.base}% нужны потери до учёта вины от ${money(c.requiredDamage)} на ТС в год.`,36,y+17,12,muted);
      line(`Чистый эффект за ${c.months} мес.`,36,y+47,20,ink,true);
      const {zero,widths} = bars(c.scenarios);
      const origin = 102 + 294 * zero;
      c.scenarios.forEach(({rate,net},i) => {
        const top = y + 61 + i*29;
        const w = 294 * widths[i];
        line(rate+"%",36,top+14,14,ink,true,58);
        if (w) box(origin+Math.min(0,w),top,Math.abs(w),16,w < 0 ? "#f66262" : "#23c886",3);
        line(signed(net),584,top+14,14,net < -.5 ? "#ba3038" : net >= .5 ? "#00794d" : ink,true,174,"right");
      });
      box(origin-.6,y+56,1.2,84,"#8ba4c3");
      y = wrap(conclusion(c),36,y+164,548,12,muted);
      line("План пилота",36,y+17,19,ink,true);
      y += 40;
      for (const [i,step] of pilotSteps(c).entries()) {
        line((i+1)+".",36,y,11,blue,true);
        y = wrap(step,56,y,528,11) + 6;
      }
    } else {
      line("Экономия до затрат на внедрение",36,y+22,21,ink,true);
      for (const [index,rate] of [10,30].entries()) {
        const top = y + 43 + index*65;
        box(36,top,548,55,light,12);
        line(`Снижение потерь на ${rate}%`,52,top+34,15,ink,true,210);
        line(money(c["saving"+rate]) + " в год",567,top+34,19,"#00794d",true,294,"right");
      }
      wrap("К прямому ущербу после страховки прибавляем выбранные дополнительные потери. К сумме применяем долю вины водителей. Риск тяжёлых ДТП — оценка сверх уже учтённых потерь.",36,y+202,548,13,muted);
      line("Что проверить на аудите",36,y+266,20,ink,true);
      checks.forEach((s,i) => line((i+1) + ". " + s,36,y+294+i*24,14));
      wrap("Сравните группы ТС по ущербу на 1 млн км. Подберите сопоставимые маршруты для пилота и проверьте затраты на внедрение.",36,y+368,548,13,muted);
    }
    box(36,811,548,1,"#d4e4f7");
    line("Сценарии для оценки. Результат не гарантирован.",36,839,11,muted);
    line("skai.online",584,839,13,blue,true,120,"right");
    const raw = atob(canvas.toDataURL("image/jpeg",.95).split(",")[1]);
    const jpg = Uint8Array.from(raw,ch => ch.charCodeAt(0));
    const data = imagePdf(jpg,canvas.width,canvas.height);
    const a = document.createElement("a");
    a.href = URL.createObjectURL(data);
    a.download = roi ? "SKAI-payback.pdf" : "SKAI-losses.pdf";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href),60000);
  }

  // Uncompressed PDF objects with one already-compressed JPEG stream. All offsets are bytes.
  function imagePdf(jpg,width,height) {
    const parts = [], offsets = [0];
    let position = 0;
    const write = data => {parts.push(data); position += data.length;};
    const object = (body, stream) => {
      const id = offsets.length;
      offsets.push(position);
      write(`${id} 0 obj\n<< ${body} >>\n`);
      if (stream) {
        write("stream\n");
        write(stream);
        write("\nendstream\n");
      }
      write("endobj\n");
    };
    write("%PDF-1.4\n");
    object("/Type /Catalog /Pages 2 0 R");
    object("/Type /Pages /Kids [3 0 R] /Count 1");
    object("/Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /XObject << /Im 4 0 R >> >> /Contents 5 0 R");
    object(`/Type /XObject /Subtype /Image /Width ${width} /Height ${height} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${jpg.length}`,jpg);
    const draw = "q 595 0 0 842 0 0 cm /Im Do Q";
    object("/Length " + draw.length,draw);
    const xref = position;
    write(`xref\n0 ${offsets.length}\n0000000000 65535 f \n`);
    offsets.slice(1).forEach(n => write(String(n).padStart(10,"0") + " 00000 n \n"));
    write(`trailer\n<< /Size ${offsets.length} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`);
    return new Blob(parts,{type:"application/pdf"});
  }


  class SkaiCalculator extends HTMLElement {
    connectedCallback() { this.initialize(); }

    constructor() {
      super();
      const root = this.attachShadow({mode:"open"});
      const style = document.createElement("link");
      style.rel = "stylesheet";
      style.href = stylesheet;
      // Do not show the raw inputs while the external theme sheet is loading.
      const content = template.content.cloneNode(true);
      const section = content.querySelector("section");
      section.hidden = true;
      style.onload = style.onerror = () => { section.hidden = false; };
      root.append(style, content);
      const el = id => root.getElementById(id);
      const text = (id, value) => { el(id).textContent = value; };
      const image = root.querySelector("img");
      image.src = logo;
      const form = root.querySelector("form");
      const dialog = el("lead");
      let payback = false, expanded = false, started = false, manualDamage = false, shareEdited = false, snapshot;
      let customUnit = false, weights = initialMix, mix = initialMix;
      const track = step => this.dispatchEvent(new CustomEvent("skai:conversion", {
        detail:{step, view:payback ? "payback" : "losses"}, bubbles:true, composed:true
      }));
      const read = (id, max, min = 0) => {
        const input = el(id);
        const raw = input.value.replace(/\s/g,"");
        const valid = /^\d+$/.test(raw) && Number(raw) >= min && Number(raw) <= max;
        input.setAttribute("aria-invalid", String(!valid));
        return valid ? Number(raw) : null;
      };
      const update = event => {
        const input = event?.target;
        if (input === el("damage")) manualDamage = true;
        if (input === el("unitDamage")) customUnit = true;
        if (el("mix").contains(input)) {
          mix = groups.map((_,i) => read("qty"+i, 999999999));
          el("fleet").value = mix.includes(null) ? "" : sum(mix);
          if (!mix.includes(null) && sum(mix)) weights = mix;
        }
        const vehicles = read("fleet", 999999999, 1);
        if (vehicles && (mix.includes(null) || vehicles !== sum(mix))) {
          mix = resizeFleet(weights, vehicles);
          mix.forEach((v,i) => { el("qty"+i).value = v; el("qty"+i).removeAttribute("aria-invalid"); });
        }
        text("mixLabel", "Состав парка · " + mix.filter(Boolean).length + " из " + groups.length + " групп");
        if (input === el("range") || input === el("share")) shareEdited = true;
        if (event && !started) {
          started = true;
          track("start");
        }
        const byEvents = el("unknownDamage").checked;
        const damageMode = byEvents ? "accidents" : manualDamage ? "total" : customUnit ? "unit" : "fleet";
        const assumption = el("unknownShare").checked || !shareEdited;
        el("exact").hidden = byEvents;
        el("estimate").hidden = !byEvents;
        el("unitDetails").hidden = manualDamage;
        el("manual").hidden = !manualDamage;
        el("fromMix").hidden = !customUnit;
        const useIndirect = el("useIndirect").checked, useSevere = el("useSevere").checked;
        el("indirectInputs").hidden = !useIndirect;
        el("severeInputs").hidden = !useSevere;
        el("countEdit").hidden = byEvents;
        const stated = !byEvents && el("actualEvents").value.trim() !== "";
        const actualEvents = stated ? read("actualEvents", 99999999) : null;
        if (!stated) el("actualEvents").removeAttribute("aria-invalid");
        if (input === el("range")) el("share").value = el("range").value;
        const share = read("share", 100);
        if (share !== null) el("range").value = share;
        const accidents = byEvents ? read("events", 99999999) : null;
        const average = byEvents && accidents !== 0 ? read("average", 1e12) : null;
        el("average").disabled = accidents === 0;
        if (byEvents && !el("events").value) el("events").removeAttribute("aria-invalid");
        if (byEvents && (!el("average").value || accidents === 0)) el("average").removeAttribute("aria-invalid");
        const invalidCount = stated && actualEvents === null;
        const estimate = fleetEstimate(mix);
        const c = calculate({
          vehicles, mix, estimate, damageMode, invalidCount,
          damage:damageMode === "total" ? read("damage", 1e14) : null,
          unitDamage:damageMode === "unit" ? read("unitDamage", 1e12) : null,
          useIndirect, actualEvents, indirectUnit:useIndirect ? read("indirectUnit",1e12) : null,
          useSevere, severeExtra:useSevere ? read("severeExtra",1e12) : null, severeKm:useSevere ? read("severeKm",1e12,1) : null,
          accidents, average, share, assumption, months:read("months",120,1),
          base:Number(el("base").value), spread:Number(el("spread").value)
        });
        if (damageMode === "fleet") {
          el("unitDamage").value = c.unitDamage === null ? "" : number.format(c.unitDamage);
          el("unitDamage").removeAttribute("aria-invalid");
        }
        if (damageMode === "fleet" || damageMode === "unit") {
          el("damage").value = c.damage === null ? "" : number.format(c.damage);
          el("damage").removeAttribute("aria-invalid");
          text("unitLabel", damageBasis(c));
        }
        text("km", "Оценка годового пробега — " + decimal(c.distance) + " км.");
        const available = !!vehicles && c.count !== null;
        const scale = available ? c.count / estimate.events : 0;
        groups.forEach((g,i) => {
          el("group"+i).hidden = !mix[i];
          const events = mix[i] * g.per100 / 100 * scale;
          text("groupQty"+i, decimal(mix[i]) + " ТС");
          text("groupKm"+i, decimal(g.mileage) + " км");
          text("groupCost"+i, money(g.accident_cost));
          text("groupCount"+i, available ? decimal(events) : "—");
          text("groupDamage"+i, available ? money(events * g.accident_cost) : "—");
        });
        text("fleetCount", decimal(c.count));
        text("fleetRate", available ? ratio(c.count * 100 / vehicles) : "—");
        text("fleetAverage", available && c.count ? money(Math.round(estimate.direct * scale) / c.count) : "—");
        text("fleetDamage", available ? money(estimate.direct * scale) : "—");
        text("mixNote", (stated ? "Указанное число ДТП распределяем между группами с учётом их размера и частоты из примера." :
          "Число ТС в группе умножаем на частоту и делим на 100. Дробное число ДТП — среднее за год.") +
          (available && c.count ? " Средний ущерб за ДТП равен сумме прямого ущерба по группам, делённой на число ДТП." : "") +
          (customUnit ? " Для расчёта используем вашу сумму на ТС. Группы показаны для сравнения." : ""));
        text("indirectCount", decimal(c.count));
        text("indirectTotal", money(c.indirect));
        text("annualKm", c.distance === null ? "—" : decimal(c.distance) + " км");
        text("severeYears", c.distance && c.severeKm ? ratio(c.severeKm / c.distance) : "—");
        text("severeRate", c.distance && c.severeKm ? decimal(c.distance / c.severeKm) : "—");
        text("severeTotal", money(c.severe));
        text("directValue", money(c.damage));
        text("indirectValue", useIndirect ? money(c.indirect) : "Выключен");
        text("severeValue", useSevere ? money(c.severe) : "Выключен");
        snapshot = {...c, view:payback ? "payback" : "losses", checked:checks.filter((_,i)=>el("check"+i).checked)};
        for (const range of root.querySelectorAll("input[type=range]")) {
          const fill = (range.value - range.min) / (range.max - range.min);
          range.style.setProperty("--progress", fill * 100 + "%");
        }
        text("assumption", el("unknownShare").checked ? "Доля — гипотеза. Меняйте её ползунком и проверьте по реестру ДТП." :
          c.example ? "Сценарий для примера. Замените данные своими." :
          assumption ? "Доля вины приведена для примера. Уточните её по суммам ущерба." :
          "Сверьте допущения по косвенным потерям и тяжёлым ДТП.");
        text("loss", money(c.loss));
        text("perCar", c.loss === null ? "" : money(c.loss / c.vehicles) + " на одно ТС");
        text("ten", money(c.saving10));
        text("thirty", c.saving30 === null ? "" : "При снижении на 30% — " + money(c.saving30) + " в год");
        const warning = invalidCount ? "Укажите целое число ДТП за год или оставьте поле пустым." :
          c.vehicles === null ? "Укажите хотя бы одно ТС." :
          share === null ? "Укажите долю от 0 до 100%." :
          c.damage === null && damageMode === "unit" && c.unitDamage === null ? "Укажите годовой ущерб на одно ТС." :
          c.damage === null ? "Проверьте ущерб за год. Если данных нет, уточним их на аудите." :
          c.indirect === null ? "Проверьте число ДТП и косвенный ущерб." :
          c.severe === null ? "Проверьте дополнительный ущерб и пробег на одно тяжёлое ДТП." :
          [byEvents ? "Расчётный ущерб — " + money(c.damage) + "." : "",
           el("unknownShare").checked ? "Допущение о доле — " + share + "%." : ""].filter(Boolean).join(" ");
        text("warning", warning);
        el("warning").hidden = !warning;
        const notice = c.loss === null ? warning : c.months === null ? "Укажите срок от 1 до 120 месяцев." : "";
        text("paybackNotice", notice);
        el("paybackNotice").hidden = !notice;
        el("pdf").disabled = c.loss === null || (payback && c.total === null);
        el("plan").disabled = c.loss === null || c.total === null;
        el("minus").disabled = c.vehicles === 1;
        el("plus").disabled = c.vehicles === 999999999;
        el("pdfStatus").hidden = true;
        if (payback) renderPayback(root, c);
      };

      const layout = () => {
        el("lossesTab").setAttribute("aria-pressed", String(!payback));
        el("paybackTab").setAttribute("aria-pressed", String(payback));
        text("heading", payback ? "Окупится ли видеоаналитика?" : "Сколько ваш парк теряет из-за ДТП?");
        el("intro").hidden = el("losses").hidden = payback;
        el("profile").hidden = el("payback").hidden = el("pricing").hidden = !payback;
        el("calculator").hidden = payback && !expanded;
        el("inputs").classList.toggle("compact", payback && !expanded);
        el("edit").setAttribute("aria-expanded", String(expanded));
        el("edit").querySelector("span").textContent = expanded ? "Свернуть данные" : "Изменить данные";
        el("next").hidden = payback || el("views").hidden;
        if (!payback) text("context", "На аудите разберём причины ДТП, оценим экономию и выберем ТС для пилота.");
        update();
      };
      const switchTo = value => {
        payback = value;
        expanded = payback && snapshot?.loss === null;
        layout();
      };
      this.initialize = () => {
        const mode = this.getAttribute("mode");
        el("views").hidden = mode === "payback" || mode === "losses";
        switchTo(mode === "payback" || (!el("views").hidden && this.getAttribute("start") === "payback"));
      };
      el("lossesTab").onclick = () => switchTo(false);
      el("paybackTab").onclick = () => switchTo(true);
      el("next").onclick = () => {
        switchTo(true);
        el("paybackTab").focus({preventScroll:true});
        section.scrollIntoView({block:"start"});
      };
      el("edit").onclick = () => { expanded = !expanded; layout(); };
      section.addEventListener("input", update);
      el("fromMix").onclick = event => {
        customUnit = false;
        update(event);
      };
      el("autoDamage").onclick = event => {
        manualDamage = false;
        update(event);
        el("damage").focus({preventScroll:true});
      };
      el("reset").onclick = () => {
        for (const input of root.querySelectorAll("section input")) {
          if (input.type === "checkbox") input.checked = input.defaultChecked;
          else input.value = input.defaultValue;
        }
        started = false;
        manualDamage = shareEdited = customUnit = false;
        weights = mix = initialMix;
        for (const details of section.querySelectorAll("details")) details.open = false;
        update();
      };
      for (const id of ["damage","unitDamage","average","severeKm","severeExtra","indirectUnit"]) {
        el(id).addEventListener("blur", () => {
          const value = Number(el(id).value.replace(/\s/g,""));
          if (el(id).value.trim() && el(id).getAttribute("aria-invalid") !== "true" && Number.isSafeInteger(value)) {
            el(id).value = number.format(value);
          }
        });
      }
      for (const id of ["plus","minus"]) {
        el(id).onclick = event => {
          const current = read("fleet",999999999) ?? 0;
          el("fleet").value = Math.max(1, Math.min(999999999, current + (id === "plus" ? 1 : -1)));
          update(event);
        };
      }
      el("plan").onclick = () => {
        el("steps").replaceChildren(...pilotSteps(snapshot).map(step => {
          const item = document.createElement("li");
          item.textContent = step;
          return item;
        }));
        el("pilot").showModal();
        track("plan");
      };
      el("closePlan").onclick = () => el("pilot").close();
      el("planPdf").onclick = () => { el("pilot").close(); el("pdf").click(); };
      el("pdf").onclick = async () => {
        const current = snapshot;
        try {
          await Promise.all([image.decode(),document.fonts.ready]);
          downloadReport(current,image);
          track("pdf");
        } catch {
          el("pdfStatus").hidden = false;
          text("pdfStatus","Не удалось создать PDF. Проверьте загрузку логотипа и повторите попытку.");
        }
      };

      const safeUrl = attribute => {
        const path = this.getAttribute(attribute);
        if (!path) return null;
        try {
          const url = new URL(path, document.baseURI);
          return url.protocol === "https:" || (url.protocol === "http:" && ["localhost", "127.0.0.1"].includes(url.hostname))
            ? url.href : null;
        } catch { return null; }
      };
      let pending = false;
      let request;
      const requestConsultation = () => {
        const policy = safeUrl("policy-url");
        const enabled = policy && safeUrl("endpoint");
        if (pending) return;
        track("open");
        request = {...snapshot};
        if (!payback) {
          for (const key of ["months","total","target","threshold","requiredDamage","base","spread","scenarios","checked"]) {
            delete request[key];
          }
        }
        text("auditTitle", payback ? "Обсудить пилот" : "Аудит автопарка");
        if (!this.hasAttribute("endpoint") && typeof window.skaiShowFeedback === "function") {
          showSiteForm(request, track, payback ? el("plan") : el("open"));
          return;
        }
        el("send").disabled = !enabled;
        el("contactFields").hidden = !enabled;
        el("fallback").hidden = Boolean(enabled);
        el("policy").hidden = !policy;
        if (policy) el("policy").href = policy;
        el("preview").textContent = snapshot.loss === null ? "Уточним исходные данные на аудите." :
          (snapshot.example ? "Пример · " : "") + snapshot.vehicles + " ТС · " + money(snapshot.loss) + " потерь в год"
          + (payback ? " · порог " + percent(snapshot.threshold) : "");
        el("status").textContent = "";
        dialog.showModal();
      };
      el("open").onclick = requestConsultation;
      el("request").onclick = () => {
        el("pilot").close();
        requestConsultation();
      };
      el("close").onclick = () => dialog.close();
      el("contact").oninput = () => el("contact").setCustomValidity("");
      form.onsubmit = async event => {
        event.preventDefault();
        const endpoint = safeUrl("endpoint"), policy = safeUrl("policy-url");
        if (!endpoint || !policy || pending || el("send").disabled) return;
        const fields = Object.fromEntries(new FormData(form));
        const contact = fields.contact.trim();
        const email = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(contact);
        const phone = /^\+?[0-9 ()-]+$/.test(contact) && /^\d{7,15}$/.test(contact.replace(/\D/g, ""));
        if (!email && !phone) {
          el("contact").setCustomValidity("Укажите телефон или электронную почту.");
          el("contact").reportValidity();
          return;
        }
        pending = true;
        el("send").disabled = true;
        el("status").textContent = "Отправляем…";
        track("submit");
        try {
          const response = await fetch(endpoint, {
            method: "POST", headers: {"Content-Type":"application/json"}, redirect: "error",
            signal: AbortSignal.timeout(15000),
            body: JSON.stringify({...fields, contact, consent:true, policy, calculation:request})
          });
          if (!response.ok || (await response.json()).success !== true) throw new Error();
          form.reset();
          el("status").textContent = "Заявка принята. Спасибо!";
          track("success");
        } catch {
          el("status").textContent = "Не удалось подтвердить отправку. Проверьте соединение и повторите попытку.";
          el("send").disabled = false;
          track("error");
        } finally {
          pending = false;
        }
      };
    }
  }

  customElements.define("skai-calculator", SkaiCalculator);
})();
