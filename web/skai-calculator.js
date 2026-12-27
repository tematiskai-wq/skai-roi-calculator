// Standalone SKAI calculators. All amounts are in RUB, direct damage only.
(() => {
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

  // Matches VideoCase and scenarios in economics.py. Missing figures never become zero.
  function calculate({vehicles, damage, accidents, average, estimated, share, assumption,
                      equipment, subscription, months, base, spread, example}) {
    if (estimated) damage = accidents === 0 ? 0 :
      accidents !== null && average !== null ? accidents * average : null;
    if (!Number.isSafeInteger(damage) || damage > 1e14) damage = null;
    const loss = [vehicles, damage, share].includes(null) ? null : damage * share / 100;
    const annual = {vehicles, damage, accidents, average, estimated, share, assumption, example,
      loss, saving10: loss === null ? null : loss * .1, saving30: loss === null ? null : loss * .3,
      currency:"RUB", periodMonths:12};
    const valid = ![vehicles, equipment, subscription, months].includes(null);
    const initial = valid ? vehicles * equipment : null;
    const monthly = valid ? vehicles * subscription : null;
    const total = valid && Number.isSafeInteger(initial + monthly * months) ? initial + monthly * months : null;
    const target = total === null ? null : total * 12 / months;
    const threshold = target === null || loss === null ? null : !target ? 0 : loss ? target / loss * 100 : null;
    const rates = [Math.max(0, base - spread), base, Math.min(100, base + spread)];
    const scenarios = rates.map(rate => ({
      rate, net: total === null || loss === null ? null : (loss * rate / 100 * months / 12) - total
    }));
    return {...annual, equipment, subscription, months, initial, monthly, total, target, threshold, base, spread, scenarios};
  }

  function conclusion(c) {
    if (c.loss === null) return "Уточните данные за год, чтобы рассчитать порог окупаемости.";
    if (c.total === null) return "Проверьте срок и расходы на одно ТС.";
    if (!c.total) return "Затраты равны нулю. Проверьте стоимость оборудования и подписки.";
    if (!c.loss) return "При нулевых потерях снижение прямого ущерба не покроет затраты.";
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
            <div class="controls"><input id="fleet" inputmode="numeric" value="40" maxlength="9">
              <button id="minus" aria-label="Убрать одно ТС">−</button>
              <button id="plus" aria-label="Добавить одно ТС">+</button>
            </div>
          </div>
          <div>
            <div class="line"><label for="damage">Ущерб от ДТП за вычетом страховки</label>
              <label class="choice"><input type="checkbox" id="unknownDamage">Не знаю</label></div>
            <div id="exact" class="controls"><input id="damage" value="9 840 000" inputmode="numeric" maxlength="19">₽</div>
            <div id="estimate" hidden>
              <p class="hint">Оцените ущерб по числу ДТП и средним расходам после выплат. Если данных нет, оставьте поля пустыми.</p>
              <div class="controls"><input aria-label="Число ДТП" id="events" placeholder="Число ДТП" inputmode="numeric" maxlength="8"></div>
              <div class="controls"><input aria-label="Средний ущерб" id="average" placeholder="Средний ущерб" inputmode="numeric" maxlength="15">₽</div>
            </div>
          </div>
          <div>
            <div class="line"><label for="share">Доля ущерба по вине водителей</label>
              <label class="choice"><input type="checkbox" id="unknownShare">Не знаю</label></div>
            <div class="controls"><input id="share" value="70" inputmode="numeric" maxlength="3">%</div>
            <input id="range" type="range" aria-label="Доля ущерба, %" min="0" max="100" value="70">
          </div>
          <p class="hint with-icon">${icon("info")} <span id="assumption"></span></p>
        </article>
        <article class="result" id="losses">
          <div>
            <h2>Потери по вине водителей</h2>
            <div class="value" aria-live="polite"><span id="loss"></span> <small>в год</small></div>
            <p class="note" id="perCar"></p>
          </div>
          <div class="segments" aria-hidden="true">${"<i></i>".repeat(10)}</div>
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
          <h2>Условия внедрения</h2>
          ${field("equipment","Оборудование и монтаж на ТС","120 000","₽")}
          ${field("subscription","В месяц на ТС","2 000","₽")}
          ${field("months","Срок расчёта","36","мес.",3)}
          <p class="hint with-icon">${icon("info")} Тарифы приведены для примера. Укажите свои условия.</p>
        </article>
      </div>
      <div id="payback" hidden>
        <p id="paybackNotice" role="status" hidden></p>
        <article class="result" id="target">
          <div><h2>Порог окупаемости</h2><strong id="threshold" class="mint" aria-live="polite"></strong></div>
          <div><h3 id="interpretation"></h3><p class="note" id="goal"></p></div>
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
                <input type="range" id="base" min="1" max="99" value="40">
                <label for="spread">Отклонение от базы <output id="spreadLabel"></output></label>
                <input type="range" id="spread" min="1" max="50" value="20">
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
      pilot ? "Пилот видеоаналитики" : "Аудит автопарка за 12 мес.", calculation.example ? "Пример" : "",
      (calculation.vehicles ?? "—") + " ТС",
      "ущерб " + money(calculation.damage) + (calculation.estimated ? " (оценка)" : ""),
      calculation.estimated ? (calculation.accidents ?? "—") + " ДТП × " + money(calculation.average) : "",
      "доля " + (calculation.share ?? "—") + "%" + (calculation.assumption ? " (гипотеза)" : ""),
      "потери " + money(calculation.loss), "экономия до затрат при 10% " + money(calculation.saving10),
      "при 30% " + money(calculation.saving30),
      pilot ? (calculation.months ?? "—") + " мес., на ТС " + money(calculation.equipment)
        + " и " + money(calculation.subscription) + "/мес., всего " + money(calculation.total)
        + ", порог " + percent(calculation.threshold) : "",
      pilot ? calculation.scenarios.map(s => s.rate + "% → " + signed(s.net)).join(", ") : "",
      pilot && calculation.checked.length ? "Проверено: " + calculation.checked.join(", ") : ""
    ].filter(Boolean).join(" · ");
    intro.textContent = calculation.loss === null ? "Уточним исходные данные на аудите." :
      calculation.vehicles + " ТС · " + money(calculation.loss) + " потерь в год"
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
    text("summary", `${c.example ? "Пример · " : ""}${c.vehicles ?? "—"} ТС · Ущерб за год ${money(c.damage)}, по вине водителей ${c.share ?? "—"}%`);
    text("threshold", percent(c.threshold));
    el("threshold").classList.toggle("long", el("threshold").textContent.length > 7);
    el("threshold").classList.toggle("warning", !c.total || !c.loss || c.threshold > c.base);
    text("interpretation", conclusion(c));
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
    line(`${c.example ? "Пример · " : ""}${c.vehicles} ТС · Только прямой ущерб за 12 месяцев после страховых выплат`,
      36,121,13,muted);
    box(36,140,548,123,ink,18);
    line(roi ? "Порог окупаемости" : "Потери по вине водителей",56,167,16,"#ffffff",true);
    line(roi ? percent(c.threshold) : money(c.loss) + " в год",56,208,37,
      roi && (c.threshold > c.base || !c.loss || !c.total) ? "#ffd574" : "#71f7b7",true,502);
    line(roi ? `Необходимая экономия — ${money(c.target)} в год` : `На одно ТС — ${money(c.loss/c.vehicles)} в год`,56,240,15,"#a7d6ff",true,502);
    const rows = [
      [c.estimated ? "Расчётный ущерб" : "Ущерб за год",money(c.damage)],
      [c.assumption ? "Доля вины (гипотеза)" : "Доля вины водителей",c.share + "%"],
      [roi ? "Общие затраты" : "Потери в месяц",money(roi ? c.total : c.loss/12)]
    ];
    rows.forEach(([heading,amount],i) => {
      const x = 36 + i * 186;
      box(x,278,176,68,light,12);
      line(heading,x+12,301,12,muted,false,151);
      line(amount,x+12,329,18,ink,true,151);
    });
    let y = 369;
    if (c.estimated) {
      line(`Оценка ущерба — ${c.accidents} ДТП${c.accidents ? " × " + money(c.average) : ""}`,36,y,11,muted);
      y += 17;
    }
    if (roi) {
      line(`На одно ТС — ${money(c.equipment)} с монтажом и ${money(c.subscription)} в месяц. Срок — ${c.months} мес.`,36,y,12,muted);
      line(`Потери по вине водителей — ${money(c.loss)} в год. Старт — ${money(c.initial)}, в месяц — ${money(c.monthly)}.`,36,y+17,12,muted);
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
      wrap("Ущерб после страховых выплат умножаем на долю ущерба по вине водителей. Экономия — это доля этих потерь, которую удастся предотвратить.",36,y+202,548,13,muted);
      line("Что проверить на аудите",36,y+266,20,ink,true);
      checks.forEach((s,i) => line((i+1) + ". " + s,36,y+294+i*24,14));
      wrap("Сравните группы ТС по ущербу на 1 млн км и выберите сопоставимые маршруты для пилота. Уточните затраты на внедрение перед оценкой окупаемости.",36,y+386,548,13,muted);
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
      let payback = false, expanded = false, started = false, example = true, snapshot;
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
        if (event && el("calculator").contains(event.target)) example = false;
        if (event && !started) {
          started = true;
          track("start");
        }
        const estimated = el("unknownDamage").checked;
        const assumption = el("unknownShare").checked;
        el("exact").hidden = estimated;
        el("estimate").hidden = !estimated;
        if (event?.target === el("range")) el("share").value = el("range").value;
        const share = read("share", 100);
        if (share !== null) el("range").value = share;
        const accidents = estimated ? read("events", 99999999) : null;
        const average = estimated && accidents !== 0 ? read("average", 1e12) : null;
        el("average").disabled = accidents === 0;
        if (estimated && !el("events").value) el("events").removeAttribute("aria-invalid");
        if (estimated && !el("average").value) el("average").removeAttribute("aria-invalid");
        const c = calculate({
          vehicles:read("fleet", 999999999, 1), damage:estimated ? null : read("damage", 1e14),
          accidents, average, estimated, share, assumption, example,
          equipment:read("equipment", 1e9), subscription:read("subscription", 1e8), months:read("months",120,1),
          base:Number(el("base").value), spread:Number(el("spread").value)
        });
        snapshot = {...c, view:payback ? "payback" : "losses", checked:checks.filter((_,i)=>el("check"+i).checked)};
        for (const range of root.querySelectorAll("input[type=range]")) {
          const fill = (range.value - range.min) / (range.max - range.min);
          range.style.setProperty("--progress", fill * 100 + "%");
        }
        text("assumption", assumption ? "Доля — гипотеза. Меняйте её ползунком и проверьте по реестру ДТП." :
          example ? "Это пример. Введите данные своего парка." : "Учитываем только прямой ущерб после страховых выплат.");
        text("loss", money(c.loss));
        text("perCar", c.loss === null ? "" : money(c.loss / c.vehicles) + " на одно ТС");
        text("ten", money(c.saving10));
        text("thirty", c.saving30 === null ? "" : "При снижении на 30% — " + money(c.saving30) + " в год");
        const warning = c.vehicles === null ? "Укажите хотя бы одно ТС." :
          share === null ? "Укажите долю от 0 до 100%." :
          c.damage === null ? "Нужна сумма ущерба за год. Если данных нет, уточним её на аудите." :
          [estimated ? "Расчётный ущерб — " + money(c.damage) + "." : "",
           assumption ? "Допущение о доле — " + share + "%." : ""].filter(Boolean).join(" ");
        text("warning", warning);
        el("warning").hidden = !warning;
        const notice = c.loss === null ? warning : c.months === null ? "Укажите срок от 1 до 120 месяцев." :
          c.total === null ? "Проверьте тариф. Укажите целые суммы в рублях без знака минус." : warning;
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
        text("context", payback ?
          "Расчёт учитывает только прямой ущерб от ДТП. Тарифы и снижение потерь — примеры для оценки." :
          "На аудите разберём причины ДТП, оценим экономию и выберем ТС для пилота.");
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
      el("reset").onclick = () => {
        for (const input of root.querySelectorAll("section input")) {
          if (input.type === "checkbox") input.checked = false;
          else input.value = input.defaultValue;
        }
        started = false;
        example = true;
        update();
      };
      for (const id of ["damage","average","equipment","subscription"]) {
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
          for (const key of ["equipment","subscription","months","initial","monthly","total","target","threshold","base","spread","scenarios","checked"]) {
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
