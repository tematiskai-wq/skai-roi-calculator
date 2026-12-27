// Standalone calculator with optional SKAI Bitrix24 or HTTP form integration.
(() => {
  if (customElements.get("skai-calculator")) return;
  const logo = new URL("../assets/skai-logo.svg", document.currentScript.src);
  const number = new Intl.NumberFormat("ru-RU", {maximumFractionDigits: 0});
  const money = n => n === null ? "—" : number.format(n) + " ₽";
  const template = document.createElement("template");
  template.innerHTML = `
    <style>
      :host{display:block;container-type:inline-size;--ink:#162e48;--blue:#166eff;--fog:#e6f1ff;
        color:var(--ink);font-size:18px;font-weight:400;line-height:1.35;font-family:"TT Firs Neue",-apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;font-synthesis:none;color-scheme:light}
      *{box-sizing:border-box}
      :host{background:radial-gradient(ellipse at 85% 8%,#d8e8fb85,transparent 58%),linear-gradient(145deg,#f6f9fd,#edf3fa)}
      section{max-width:1440px;margin:auto;padding:clamp(16px,3.2cqw,42px)}
      header,.line,.controls,.choice,footer{display:flex;align-items:center}
      header{gap:20px;font-size:clamp(15px,2.1cqw,24px);font-weight:600}
      header img{width:clamp(88px,11cqw,130px)}
      header span{border-left:3px solid var(--blue);padding-left:20px}
      h1,h2,p{margin:0}h1,h2,h3{font-weight:600}
      h1{font-size:clamp(32px,5.25cqw,65px);line-height:1.07;letter-spacing:-.05em;margin: .58em 0 .22em}
      .subtitle{font-size:clamp(18px,2.55cqw,32px);color:#50667f;margin-bottom:1.1em}
      .cards{display:grid;grid-template-columns: minmax(0,.96fr) minmax(0,1.04fr);gap:16px}
      article{display:flex;flex-direction:column;gap:clamp(14px,1.65cqw,22px);border-radius:24px;
        padding:clamp(20px,3.1cqw,40px);background:var(--fog);box-shadow:0 12px 44px #24446b08;min-width:0}
      h2{font-size:clamp(23px,2.62cqw,34px);line-height:1.1;letter-spacing:-.025em}
      label,.choice,.hint{color:#50667f;font-size:clamp(15px,1.55cqw,20px)}
      label{display:block}
      .controls,input:not([type=checkbox],[type=range]){background:white;border-radius:15px;min-width:0}
      .controls{padding-right:16px;font-weight:600;font-size:clamp(21px,2.1cqw,28px);margin-top:7px}
      input,button{font:inherit;color:inherit;border:0;accent-color:var(--blue)}
      input:not([type=checkbox],[type=range]){width:100%;padding:.55em .78em}
      button{cursor:pointer;background:transparent;padding:0}
      button:focus-visible,input:focus-visible,a:focus-visible{outline:3px solid #5495ff;outline-offset:2px}
      button:disabled{opacity:.5;cursor:default}
      .controls button{min-width:44px;height:44px;font-size:1.1em}
      .line{justify-content:space-between;gap:6px;flex-wrap:wrap}
      .choice{gap:6px;cursor:pointer;font-size:clamp(14px,1.24cqw,16px)}
      input[type=checkbox]{width:17px;height:17px;margin:0;flex-shrink:0}
      input[type=range]{width:100%;margin:12px 0 0;height:24px;cursor:pointer}
      input:disabled{opacity:.6}
      .result{background:radial-gradient(ellipse at 78% 22%,#23476b3b,transparent 64%),linear-gradient(145deg,#0d1b2e,#12253a);color:#fff}
      .value{font-size:clamp(30px,4.35cqw,58px);letter-spacing:-.03em;line-height:1.15;font-weight:600;
        font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
      .value small{font-size:.39em;letter-spacing:0;font-weight:400;white-space:nowrap;color:white}
      .mint{color:#78ffba}
      .segments{display:flex;gap:6px;margin:.2em 0 .5em}
      .segments i{height:10px;border-radius:10px;flex:1;background:#5c79a5}
      .segments i:first-child{background:#1affad}
      .result h3{margin:0 0 .5em;font-size:clamp(18px,2cqw,25px)}
      .result p{margin-top:.45em;font-size:clamp(15px,1.55cqw,20px)}
      .result .note{color:#a7cef5}
      .result .warning{color:#ffd574}
      .cta{color:white;background:linear-gradient(135deg,#277bff,#1260eb);box-shadow:0 8px 24px #166eff20;font-size:clamp(18px,1.7cqw,24px);font-weight:600;
        border-radius:12px;min-height:48px;padding:.82em 1em;margin-top:auto;width:100%}
      .cta:hover:enabled{filter:brightness(1.04);box-shadow:0 12px 30px #166eff35}
      .cta span{margin-left:10px}
      footer{gap:18px;margin:1.25em .6em 0;color:#465b7c;font-size:clamp(15px,1.65cqw,22px)}
      footer svg{flex:none;color:var(--blue);width:32px}
      .hint{font-size:14px;margin-top:8px}
      dialog{color:inherit;background:var(--fog);padding:24px;border:0;border-radius:22px;width:min(92%,480px)}
      dialog::backdrop{background:#020c2ec2}
      form{display:grid;gap:16px}
      form input{margin-top:5px;color:var(--ink)}
      form a{color:var(--blue)}
      #close{width:44px;height:44px;font-size:28px}
      form .line{flex-wrap:nowrap}
      form .choice{align-items:flex-start}
      [hidden]{display:none!important}
      @container(max-width:780px){
        .cards{grid-template-columns:1fr}
        .value{font-size:clamp(28px,8.2cqw,50px)}
        article{border-radius:18px}
        footer{align-items:flex-start;gap:12px;margin-inline:0}
        header{gap:12px}header span{padding-left:12px}
        .choice{min-height:30px}
      }
    </style>
    <section>
      <header><img alt="SKAI"><span>Видеоаналитика</span></header>
      <h1>Сколько ваш парк теряет из-за ДТП?</h1>
      <p class="subtitle">Оцените, что даст снижение потерь на&nbsp;10%.</p>
      <div class="cards">
        <article id="calculator">
          <h2>Данные за 12 месяцев</h2>
          <div>
            <label for="fleet">Машин в расчёте</label>
            <div class="controls"><input id="fleet" inputmode="numeric" value="40" maxlength="9">
              <button id="minus" aria-label="Убрать машину">−</button>
              <button id="plus" aria-label="Добавить машину">+</button>
            </div>
          </div>
          <div>
            <div class="line"><label for="damage">Ущерб от ДТП за вычетом страховки</label>
              <label class="choice"><input type="checkbox" id="unknownDamage">Не знаю</label></div>
            <div id="exact" class="controls"><input id="damage" value="9 840 000" inputmode="numeric" maxlength="19">₽</div>
            <div id="estimate" hidden>
              <p class="hint">Для оценки укажите число ДТП и средний ущерб после выплат. Можно оставить пустыми.</p>
              <div class="controls"><input aria-label="Число ДТП" id="events" placeholder="Число ДТП" inputmode="numeric" maxlength="8"></div>
              <div class="controls"><input aria-label="Средний ущерб" id="average" placeholder="Средний ущерб" inputmode="numeric" maxlength="15">₽</div>
            </div>
          </div>
          <div>
            <div class="line"><label for="share">Доля ущерба по вине водителей</label>
              <label class="choice"><input type="checkbox" id="unknownShare">Не знаю</label></div>
            <div class="controls"><input id="share" value="70" inputmode="numeric" maxlength="3">%</div>
            <input id="range" type="range" aria-label="Доля ущерба, %" min="0" max="100" value="70">
            <p class="hint" id="assumption">Начальные значения — пример. Замените их своими.</p>
          </div>
        </article>
        <article class="result">
          <h2>Потери по вине водителей</h2>
          <div aria-live="polite" aria-atomic="true">
            <div class="value"><span id="loss"></span> <small>в год</small></div>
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
          <button class="cta" id="open">Запросить аудит автопарка <span aria-hidden="true">→</span></button>
        </article>
      </div>
      <footer>
        <svg viewBox="0 0 32 40" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" aria-hidden="true">
          <rect x="2" y="6" width="28" height="32" rx="3"/><rect x="10" y="2" width="12" height="8" fill="white" rx="3"/>
          <path d="M9 17h14M9 23h14M9 29h14"/>
        </svg>
        Разберём причины ваших ДТП, определим наиболее рискованные группы транспорта, рассчитаем потенциал экономии и предложим программу пилотного проекта.
      </footer>
    </section>
    <dialog aria-labelledby="auditTitle">
      <form>
        <div class="line"><h2 id="auditTitle">Аудит автопарка</h2><button type="button" aria-label="Закрыть" id="close">×</button></div>
        <p id="preview"></p>
        <label>Имя<input name="name" required autocomplete="given-name" maxlength="100" pattern=".*\\S.*"></label>
        <label>Компания<input name="company" required autocomplete="organization" maxlength="160" pattern=".*\\S.*"></label>
        <label>Телефон или электронная почта<input id="contact" name="contact" required maxlength="200"></label>
        <label class="choice"><input type="checkbox" name="consent" required>
          <span>Соглашаюсь на обработку персональных данных и передачу расчёта. <a id="policy" target="_blank" rel="noopener">Условия обработки</a></span></label>
        <button class="cta" id="send">Отправить заявку</button>
        <p role="status" id="status"></p>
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
    modal.setAttribute("aria-label", "Запросить аудит автопарка");
    modal.innerHTML = `
      <button class="skai-feedback-close" aria-label="Закрыть" type="button">×</button>
      <div class="skai-feedback">
        <div class="skai-feedback-intro"><h2>Запросить аудит автопарка</h2><p></p></div>
        <div class="skai-feedback-fields"></div>
      </div>`;
    const intro = modal.querySelector("p");
    const detail = [
      "Аудит автопарка за 12 мес.", calculation.example ? "Пример" : "",
      (calculation.vehicles ?? "—") + " ТС",
      "ущерб " + money(calculation.damage) + (calculation.estimated ? " (оценка)" : ""),
      calculation.estimated ? (calculation.accidents ?? "—") + " ДТП × " + money(calculation.average) : "",
      "доля " + (calculation.share ?? "—") + "%" + (calculation.assumption ? " (гипотеза)" : ""),
      "потери " + money(calculation.loss), "экономия до затрат при 10% " + money(calculation.saving10),
      "при 30% " + money(calculation.saving30)
    ].filter(Boolean).join(" · ");
    intro.textContent = detail;
    active = {track, populate() {
      if (!crm) return;
      try {
        crm.setProperty("skai_roi", detail);
      } catch {
        intro.textContent = detail + ". Автозаполнение недоступно. Укажите данные в комментарии.";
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

  class SkaiCalculator extends HTMLElement {
    constructor() {
      super();
      const root = this.attachShadow({mode: "open"});
      root.append(template.content.cloneNode(true));
      root.querySelector("img").src = logo.href;
      const el = id => root.getElementById(id);
      const form = root.querySelector("form");
      const dialog = root.querySelector("dialog");
      const track = step => this.dispatchEvent(new CustomEvent("skai:conversion", {
        detail: {step}, bubbles: true, composed: true
      }));
      let started = false, snapshot;
      const read = (id, max, min = 0) => {
        const input = el(id);
        const text = input.value.replace(/\s/g,"");
        const valid = /^\d+$/.test(text) && Number(text) >= min && Number(text) <= max;
        input.setAttribute("aria-invalid", String(!valid));
        return valid ? Number(text) : null;
      };
      const update = event => {
        if (event && !started) {
          started = true;
          track("start");
        }
        const vehicles = read("fleet", 999999999, 1);
        const estimated = el("unknownDamage").checked;
        const assumption = el("unknownShare").checked;
        el("exact").hidden = estimated;
        el("estimate").hidden = !estimated;
        const accidents = estimated ? read("events", 99999999) : null;
        const average = estimated ? read("average", 1e12) : null;
        let damage = estimated ? (accidents === 0 ? 0 :
          accidents !== null && average !== null ? accidents * average : null) : read("damage", 1e14);
        if (!Number.isSafeInteger(damage)) damage = null;
        if (event?.target === el("range")) el("share").value = el("range").value;
        const share = read("share", 100);
        if (share !== null) el("range").value = share;
        const loss = damage === null || share === null || vehicles === null ? null : damage * (share / 100);
        const saving10 = loss === null ? null : loss * .1;
        const saving30 = loss === null ? null : loss * .3;
        snapshot = {vehicles, damage, accidents, average, estimated, share, assumption,
          loss, saving10, saving30, currency: "RUB", periodMonths: 12, example: !started};
        el("assumption").textContent = assumption
          ? "Доля — гипотеза для обсуждения. Меняйте её ползунком и проверьте по реестру ДТП."
          : "Начальные значения — пример. Замените их своими.";
        el("loss").textContent = money(loss);
        el("perCar").textContent = loss === null ? "" : money(loss / vehicles) + " на машину";
        el("ten").textContent = money(saving10);
        el("thirty").textContent = saving30 === null ? "" : "При снижении на 30% — " + money(saving30) + " в год";
        el("warning").textContent = vehicles === null ? "Укажите хотя бы одну машину." :
          share === null ? "Укажите долю от 0 до 100%." :
          damage === null ? "Для оценки нужен ущерб. Если данных нет, уточним его на аудите." :
          [estimated ? "Расчётный ущерб — " + money(damage) + "." : "",
           assumption ? "Допущение о доле — " + share + "%." : ""].join(" ").trim();
        el("warning").hidden = !el("warning").textContent;
      };
      el("calculator").addEventListener("input", update);
      for (const id of ["damage", "average"]) {
        el(id).addEventListener("blur", () => {
          const n = read(id, 1e14);
          if (n !== null) el(id).value = number.format(n);
        });
      }
      for (const id of ["plus", "minus"]) {
        el(id).onclick = event => {
          const current = read("fleet", 999999999) ?? 0;
          el("fleet").value = Math.max(1, Math.min(999999999, current + (id === "plus" ? 1 : -1)));
          update(event);
        };
      }
      update();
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
      el("open").onclick = () => {
        const policy = safeUrl("policy-url");
        const enabled = policy && safeUrl("endpoint");
        if (pending) return;
        track("open");
        if (!this.hasAttribute("endpoint") && typeof window.skaiShowFeedback === "function") {
          showSiteForm(snapshot, track, el("open"));
          return;
        }
        el("send").disabled = !enabled;
        el("policy").hidden = !policy;
        if (policy) el("policy").href = policy;
        el("preview").textContent = snapshot.loss === null ? "Уточним исходные данные на аудите." :
          (snapshot.example ? "Пример · " : "") + snapshot.vehicles + " ТС · " + money(snapshot.loss) + " потерь в год";
        el("status").textContent = enabled ? "" : "Форма пока не подключена. Отправка недоступна.";
        dialog.showModal();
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
            body: JSON.stringify({...fields, contact, consent:true, policy, calculation:snapshot})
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
