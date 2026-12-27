"use strict";

(() => {
  const { students, rows } = window.ARENA;
  const games = rows.map((row) => {
    const [id, seed, rotation, winner, elapsed, frames, ticks, distinct, network, step, late, paced] =
      row;
    return {
      id,
      seed,
      rotation,
      winner,
      frames,
      ticks,
      distinct,
      network,
      step,
      late,
      paced,
      seconds: elapsed / 10000,
      fires: row.slice(12, 17),
      active: row.slice(17, 22),
    };
  });

  const $ = (id) => document.getElementById(id);
  const number = (value, decimals = 0) =>
    value.toLocaleString("de-DE", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    });
  const percent = (value) => number(value * 100, 1) + " %";
  const sum = (data, fn) => data.reduce((s, item) => s + fn(item), 0);
  const pad = (n, len = 2) => String(n).padStart(len, "0");
  const count = games.length;
  const palette = ["#6bdaf6", "#ffae6c", "#b9a2ff", "#ceff63", "#ff818e"];
  const colors = ["Weiß", "Schwarz", "Rot", "Blau", "Grün"];
  const seatColors = ["#fffaf0", "#939ab0", "#ff6d74", "#6db3ff", "#64e8aa"];
  const seatOf = (game, student) => (student + game.rotation) % 5;
  const studentAt = (game, seat) => (seat + 5 - game.rotation) % 5;
  const color = (key) => palette[key] || "#858d9f";
  const name = (key) => students[key]?.name || "Remis";
  const dot = (value) => `<i class="swatch" style="--series:${value}"></i>`;
  const stats = students.map((student, key) => {
    const won = games.filter((g) => g.winner === key);
    return {
      ...student,
      key,
      wins: won.length,
      starts: colors.map((_, seat) => won.filter((g) => seatOf(g, key) === seat).length),
      fire: sum(games, (g) => g.fires[seatOf(g, key)]),
    };
  });
  const ranking = stats.slice().sort((a, b) => b.wins - a.wins || a.key - b.key);
  const draws = games.filter((g) => g.winner === -1).length;
  const track = (width, bg) =>
    `<span class="track" style="--series:${bg}"><i style="width:${width}%"></i></span>`;
  const metrics = (id, items) => {
    $(id).innerHTML = items
      .map(([value, label]) => `<div><b>${value}</b><span>${label}</span></div>`)
      .join("");
  };

  document.querySelectorAll("[data-n]").forEach((el) => {
    el.textContent = number(count);
  });
  $("leaders").innerHTML = ranking
    .map(({ name, key, wins }) => {
      const rank = 1 + ranking.findIndex((s) => s.wins === wins);
      return `<div class="leader" style="--series:${color(key)}">
      <span class="rank">${pad(rank)}</span>
      <div><div class="line"><b>${name}</b><span class="mono">${percent(wins / count)}</span></div>
      ${track((100 * wins) / Math.max(1, ranking[0].wins), color(key))}</div>
      <div class="number">${wins}</div></div>`;
    })
    .join("");
  $("draws").textContent = number(draws) + " Remis · " + percent(draws / count);
  $("decided").textContent = number(count - draws) + " entschiedene Partien";
  const totalTicks = sum(games, (g) => g.ticks);
  const distinct = sum(games, (g) => g.distinct);
  const allFires = sum(stats, (s) => s.fire);
  metrics("totals", [
    [number(count), "Amiga-Partien"],
    [number(totalTicks), "Entscheidungszeitpunkte"],
    [number(allFires), "Feuerbefehle"],
    [number(sum(games, (g) => g.seconds) / 3600, 1) + " h", "emulierte Aufnahmezeit"],
  ]);

  let selected = 3;
  let filter = null;
  const buttons = games.map((g, index) => {
    const button = document.createElement("button");
    button.style.setProperty("--series", color(g.winner));
    button.classList.toggle("draw", g.winner === -1);
    button.title = "Partie " + g.id + " · " + name(g.winner);
    button.setAttribute("aria-label", button.title);
    button.addEventListener("click", () => selectMatch(index));
    button.addEventListener("keydown", (event) => {
      const cols = getComputedStyle($("squares")).gridTemplateColumns.split(" ").length;
      const jump = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: cols, ArrowUp: -cols }[event.key];
      if (!jump) return;
      event.preventDefault();
      const next = index + jump;
      if (buttons[next]) {
        selectMatch(next);
        buttons[next].focus();
      }
    });
    $("squares").append(button);
    return button;
  });
  $("series").textContent = count / 5 + " Gruppen × 5";
  const keys = [...ranking.map((s) => s.key), -1];
  function highlight(key) {
    filter = key;
    buttons.forEach((b, i) => b.classList.toggle("dim", key !== null && games[i].winner !== key));
    [...$("legend").children].forEach((b, i) => b.setAttribute("aria-pressed", keys[i] === key));
    $("filter-note").textContent =
      key === null
        ? "Farbe zum Hervorheben wählen. Mit den Pfeiltasten durch die Partien gehen."
        : number(games.filter((g) => g.winner === key).length) +
          " hervorgehoben. Erneut klicken, um alle anzuzeigen.";
  }
  for (const key of keys) {
    const button = document.createElement("button");
    button.style.setProperty("--series", color(key));
    button.innerHTML = dot(color(key)) + name(key);
    button.addEventListener("click", () => highlight(filter === key ? null : key));
    $("legend").append(button);
  }

  const fireTotal = (game) => sum(game.fires, (shots) => shots);
  const unchangedSeconds = (row) => ((row[22] - 1) * 2048) / 121673;
  const pair = [219, 78].map((id) => games[id - 1]);
  const topCount = Math.max(...pair.map(fireTotal));
  $("pair-stats").innerHTML = pair
    .map((game, i) => {
      const total = fireTotal(game);
      const duration = number(unchangedSeconds(rows[game.id - 1]), 1);
      return `<a href="#match-${game.id}" class="shot-compare">
        <span>Partie ${game.id} <span aria-hidden="true">↗</span></span>
        <span class="small">${duration} s unverändert</span>
        ${track((100 * total) / topCount, i === 0 ? palette[3] : palette[0])}
        <b>${number(total)} × Feuer</b>
      </a>`;
    })
    .join("");

  function selectMatch(index) {
    const g = games[index];
    if (!g) return;
    selected = index;
    buttons.forEach((b, i) => {
      b.classList.toggle("chosen", index === i);
      b.tabIndex = index === i ? 0 : -1;
      b.setAttribute("aria-pressed", index === i);
    });
    $("match-num").textContent = "Partie " + pad(g.id, 3) + " / " + count;
    $("match-winner").style.color = color(g.winner);
    $("match-winner").textContent = g.winner === -1 ? "Unentschieden" : name(g.winner) + " gewinnt";
    $("match-info").textContent =
      `${number(g.seconds, 1)} s · ${number(g.ticks)} Spielzüge · Seed ${g.seed}`;
    $("seats").innerHTML = colors
      .map((c, i) => {
        const k = studentAt(g, i);
        const won = k === g.winner;
        return `<tr class="${won ? "winner" : ""}"><td>${dot(seatColors[i])}${c}</td>
        <td>${name(k)}${won ? " ✓" : ""}</td><td>${g.fires[i]}</td></tr>`;
      })
      .join("");
    $("match-info").textContent +=
      " · Positionen konstant bis " + number(unchangedSeconds(rows[index]), 1) + " s";
    $("fire-sum").textContent = number(fireTotal(g)) + " Feuerbefehle gesamt";
    $("permalink").href = "#match-" + g.id;
    $("permalink").setAttribute("aria-label", "Direktlink zu Partie " + g.id);
    $("prev").disabled = index === 0;
    $("next").disabled = index === count - 1;
  }
  $("prev").onclick = () => selectMatch(selected - 1);
  $("next").onclick = () => selectMatch(selected + 1);
  function showMatch(index) {
    highlight(null);
    selectMatch(index);
    $("selection").scrollIntoView({ block: "center" });
  }
  $("sample").onclick = () => showMatch(3);
  $("inspect-outlier").onclick = () => showMatch(218);
  highlight(null);
  selectMatch(selected);

  // A fragment works for both a local ZIP and a static web host.
  function followMatch() {
    const match = /^#match-([1-9]\d{0,2})$/.exec(location.hash);
    if (!match) return;
    const index = Number(match[1]) - 1;
    if (index >= count) return;
    showMatch(index);
    $("selection").focus({ preventScroll: true });
  }
  window.addEventListener("load", followMatch);
  window.addEventListener("hashchange", followMatch);
  for (const link of document.querySelectorAll('#pair-stats a, #permalink')) {
    link.addEventListener("click", (event) => {
      if (link.hash !== location.hash || event.ctrlKey || event.metaKey || event.shiftKey) return;
      event.preventDefault();
      followMatch();
    });
  }

  const peak = Math.max(1, ...stats.flatMap((s) => s.starts));
  const totals = colors.map((_, i) => sum(stats, (s) => s.starts[i]));
  const top = totals.indexOf(Math.max(...totals));
  const head = colors.map((c) => `<th>${c}</th>`).join("");
  const heat = (value) => {
    const intensity = value / peak;
    const bg = "rgba(206,255,99," + (0.06 + 0.86 * intensity) + ")";
    const fg = intensity > 0.48 ? "#121610" : "#f6f6f0";
    return `<td style="background:${bg};color:${fg}">${value}</td>`;
  };
  $("heat").innerHTML = `<thead><tr><th>Lehrmodell</th>${head}</tr></thead><tbody>${ranking
    .map((s) => `<tr><td>${s.name}</td>${s.starts.map(heat).join("")}</tr>`)
    .join(
      "",
    )}</tbody><tfoot><tr><td>Siege gesamt</td>${totals.map((n) => `<td>${n}</td>`).join("")}</tr></tfoot>`;
  $("seat-find").textContent =
    `${colors[top]} erreicht mit ${totals[top]} Siegen den höchsten Wert. Jedes Netz startete ${count / 5}-mal auf jedem Platz.`;

  const switchers = [...$("comparison-switch").children];
  function comparison(mode) {
    const paired = mode === "paired";
    switchers.forEach((b, i) => b.setAttribute("aria-pressed", i === (paired ? 0 : 1)));
    $("bars").innerHTML = stats
      .map((student) => {
        const [a, b] = student[mode];
        const delta = b - a;
        const bars = [a, b]
          .map(
            (value, i) =>
              `<i class="${i ? "post" : "pre"}" style="width:${value / 3}%"><span>${value}</span></i>`,
          )
          .join("");
        return `<div class="bar-row"><strong>${student.name}</strong><div class="bar-pair">${bars}</div><b class="${delta > 0 ? "up" : delta < 0 ? "down" : ""}">${delta > 0 ? "+" : ""}${delta}</b></div>`;
      })
      .join("");
    $("training-caption").textContent = paired
      ? "Das Netz von Llama 3.1 legt um 185 Siege zu. Für jede Zeile spielte ein aktualisiertes Netz gegen die vier unveränderten Gegner. Die fünf Zeilen zeigen also verschiedene Aufstellungen."
      : "Hier ändern sich auch alle Gegner. Die fünf Netze spielen zunächst vor und dann nach dem Selbstspiel gegeneinander. Die Zahl der Unentschieden steigt von 332 auf 437.";
  }
  switchers.forEach((b, i) => {
    b.onclick = () => comparison(i ? "team" : "paired");
  });
  comparison("paired");
  $("agreement").innerHTML = stats
    .map(
      (s) =>
        `<tr><td>${s.id}</td><td>${number(s.agree, 1)} %</td><td>${number(s.final, 1)} %</td></tr>`,
    )
    .join("");

  const paced = games.filter((g) => g.paced);
  const time = (key) => number(Math.max(...paced.map((g) => g[key])) / 1000, 3) + " ms";
  $("paced-n").textContent = paced.length;
  metrics("latency", [
    [time("network"), "Fünf Netze · max. p95"],
    [time("step"), "Mit Planung · max. p95"],
    [number(sum(paced, (g) => g.late)), "Schritte über dem Zeitbudget"],
    [number(sum(paced, (g) => g.ticks)), "Gemessene Schritte"],
  ]);
  $("choice-copy").textContent =
    `Bei ${number(distinct)} von ${number(totalTicks * 5)} Ausgaben (${percent(distinct / (totalTicks * 5))}) standen mindestens zwei unterschiedlich beschriebene Züge zur Wahl. In den übrigen Fällen gab es nur eine Vorgabe oder gleich beschriebene Wege. Das schließt bereits ausgeschiedene Spieler ein.`;
  $("choice-bar").innerHTML = `<i style="width:${(distinct / (totalTicks * 5)) * 100}%"></i>`;
  const most = Math.max(...stats.map((s) => s.fire));
  $("fire").innerHTML = ranking
    .map(
      (s) =>
        `<div class="activity"><span>${s.name}</span>${track((s.fire / most) * 100, color(s.key))}<b>${number(s.fire)}</b></div>`,
    )
    .join("");
  $("limits").textContent =
    `Die ${count} Partien verwenden dieselbe Ausgangssituation mit ${count / 5} verschiedenen Zufallswerten für die Zugauswahl. Die fünf Netze stammen aus einem einzigen Training. Die Ergebnisse gelten für diese Netze mit diesem Planer und diesen Gegnern. Für eine allgemeine Rangliste von Sprachmodellen reichen sie nicht aus.`;
  $("intervals").innerHTML = ranking
    .map(
      (s) =>
        `<tr><td>${s.name}</td><td>${percent(s.wins / count)}</td><td>${s.estimate.map((p) => number(p, 1)).join(" – ")} %</td></tr>`,
    )
    .join("");
})();
