"use strict";

(() => {
  const { students, rows, excerpt } = window.ARENA;
  const $ = (id) => document.getElementById(id);
  const fg = "#f6f6f0",
    soft = "#a9afbf",
    grid = "#363946",
    pale = "#818ba7",
    lime = "#ceff63",
    ice = "#71dafa";
  const palette = [ice, "#ffae6c", "#b9a2ff", lime, "#ff818e"];
  const fmt = (n, d = 0) =>
    n.toLocaleString("de-DE", { minimumFractionDigits: d, maximumFractionDigits: d });
  const seats = ["Weiß", "Schwarz", "Rot", "Blau", "Grün"];
  const text = (x, y, label, fill = soft, anchor = "start", size = 14) =>
    `<text x="${x}" y="${y}" fill="${fill}" text-anchor="${anchor}" font-size="${size}">${label}</text>`;
  const line = (x, y, x2, y2, c = grid, w = 1) =>
    `<line x1="${x}" x2="${x2}" y1="${y}" y2="${y2}" stroke="${c}" stroke-width="${w}"/>`;
  const rect = (x, y, w, h, c) =>
    `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="2" fill="${c}"/>`;
  const dot = (x, y, c, r = 5) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${c}"/>`;
  const path = (points, c, w = 3) =>
    `<polyline points="${points.join(" ")}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linejoin="round" stroke-linecap="round"/>`;
  function plot(id, desc, content, height = 245, width = 540) {
    $(id).innerHTML =
      `<svg role="img" aria-label="${desc}" viewBox="0 0 ${width} ${height}" font-family="Segoe UI, sans-serif">${content}</svg>`;
  }

  function progress() {
    const series = students.map((_, i) => {
      let score = 0;
      const points = [0];
      rows.forEach((row, n) => {
        if (row[3] === i) score++;
        if (n % 5 === 4) points.push(score);
      });
      return points;
    });
    const limit = Math.ceil(Math.max(...series.map((a) => a.at(-1))) / 10) * 10;
    const x = (i) => 36 + (i * 488) / (rows.length / 5);
    const y = (n) => 208 - (183 * n) / limit;
    let svg = "";
    for (let i = 0; i <= limit; i += 10) {
      svg += line(36, y(i), 524, y(i)) + text(25, y(i) + 5, i, soft, "end");
    }
    for (let i = 0; i <= rows.length; i += 50) svg += text(x(i / 5), 233, i, soft, "middle");
    for (let i = 0; i < series.length; i++) {
      const values = series[i],
        c = palette[i];
      svg += path(
        values.map((v, k) => [x(k), y(v)]),
        c,
      );
      svg += dot(524, y(values.at(-1)), c, 4);
    }
    plot("trend", "Kumulierte Siege aller fünf Netze", svg);
    $("trend-key").innerHTML = students
      .map(
        (s, i) =>
          `<span><i class="swatch" style="--series:${palette[i]}"></i>${s.name} · ${series[i].at(-1)}</span>`,
      )
      .join("");
  }

  function durations() {
    const list = rows.map((r) => r[4] / 10000).sort((a, b) => a - b);
    $("median").textContent =
      "Median " + fmt((list[list.length / 2] + list[list.length / 2 - 1]) / 2, 1) + " s";
    const groups = Array.from({ length: 10 }, () => [0, 0]);
    for (const row of rows)
      groups[Math.min(groups.length - 1, Math.floor(row[4] / 300000))][Number(row[3] === -1)]++;
    const peak = Math.max(...groups.map(([a, b]) => a + b));
    const scale = 167 / peak;
    let svg = line(5, 207, 530, 207);
    groups.forEach(([wins, draws], i) => {
      const x = 10 + i * 53,
        total = wins + draws;
      if (wins) svg += rect(x, 207 - wins * scale, 39, wins * scale, lime);
      if (draws) svg += rect(x, 207 - total * scale, 39, draws * scale, pale);
      svg +=
        text(x + 19, 195 - total * scale, total, fg, "middle", 16) +
        text(x + 19, 232, "&lt;" + (i + 1) * 30, soft, "middle", 13);
    });
    plot("duration", "Verteilung nach Dauer in Sekunden", svg);
  }

  function quality() {
    let ci = "",
      similarity = "";
    const ceiling = Math.max(25, Math.ceil(Math.max(...students.map((s) => s.estimate[1])) / 5) * 5);
    const x = (v) => 152 + (326 * v) / ceiling;
    for (let t = 0; t <= ceiling; t += 5)
      ci += line(x(t), 7, x(t), 221) + text(x(t), 240, t + "%", soft, "middle", 13);
    students.forEach((s, i) => {
      const y = 25 + 43 * i,
        c = palette[i];
      const wins = rows.filter((r) => r[3] === i).length;
      const pct = (wins / rows.length) * 100;
      const [a, b] = s.estimate.map(x);
      const label = text(2, y + 5, s.name, fg, "start", 17);
      ci +=
        label +
        line(a, y, b, y, c, 4) +
        line(a, y - 7, a, y + 7, c, 2) +
        line(b, y - 7, b, y + 7, c, 2) +
        dot(x(pct), y, c, 7) +
        dot(x(pct), y, "#121622", 3);
      ci += text(536, y + 5, fmt(pct, 1) + "%", c, "end", 15);
      similarity += label;
      [s.agree, s.final].forEach((value, k) => {
        const h = y + 11 * k - 10;
        similarity += rect(140, h, (295 * value) / 100, 9, k ? lime : pale);
      });
      similarity += text(533, y + 5, fmt(s.agree, 1) + " → " + fmt(s.final, 1), fg, "end", 14);
    });
    plot("limits-chart", "Anteil gewonnener Spiele und Gruppenspannweite", ci);
    plot("agreement-chart", "Anteil identischer Antworten vor und nach Selbstspiel", similarity, 226);
  }

  function stillness() {
    const longRuns = rows
      .map((r) => [r[0], ((r[22] - 1) * 2048) / 121673])
      .filter(([, duration]) => duration >= 30)
      .sort((a, b) => b[1] - a[1]);
    let svg = "";
    longRuns.forEach(([match, duration], index) => {
      const y = index * 28 + 17;
      const color = index === 0 ? lime : ice;
      svg += text(0, y + 5, "#" + match, fg, "start", 16);
      svg += rect(55, y - 6, 395, 12, grid);
      svg += rect(55, y - 6, (duration * 395) / 250, 12, color);
      svg += text(516, y + 5, fmt(duration, 1), color, "end", 16);
    });
    plot(
      "unchanged",
      "Längste Phase mit unveränderten erkannten Positionen je auffälliger Partie",
      svg,
      longRuns.length * 28 + 5,
      520,
    );
  }

  function trainingLength() {
    const budgets = [5000, 10000, 25000, 50000];
    const byBudget = budgets.map((n) => window.ARENA.learning.filter((r) => r[2] === n));
    const rates = students.map((_, i) =>
      byBudget.map((group) => group.reduce((sum, r) => sum + r[3 + i], 0) / (10 * group.length)),
    );
    const x = (n) => 55 + ((n - 5000) * 423) / 45000;
    const y = (v) => 264 - 6 * v;
    let svg = "";
    for (let n = 0; n <= 40; n += 10) {
      svg += line(55, y(n), 478, y(n)) + text(40, y(n) + 5, n, soft, "end", 15);
    }
    for (const n of budgets) {
      svg += text(x(n), 291, fmt(n), soft, "middle", 14);
    }
    for (const [i, values] of rates.entries()) {
      const points = values.map((value, k) => [x(budgets[k]), y(value)]);
      svg += path(points, palette[i], 2.8);
      for (const [a, b] of points) svg += dot(a, b, palette[i], 4);
    }
    svg += text(465, 74, fmt(rates[1][3], 2) + " %", palette[1], "end", 17);
    plot("longer", "Siegquoten nach vier Trainingsdauern gegen feste Gegner", svg, 300, 514);
    const head = budgets.map((n) => `<th scope="col">${fmt(n)}</th>`).join("");
    const body = students
      .map(
        (s, i) =>
          `<tr><td><i class="swatch" style="--series:${palette[i]}"></i> ${s.name}</td>${rates[i].map((v) => `<td>${fmt(v, 2)}</td>`).join("")}</tr>`,
      )
      .join("");
    $("length-rates").innerHTML =
      `<thead><tr><th scope="col">Spiele</th>${head}</tr></thead><tbody>${body}</tbody>`;
  }

  function showPaths() {
    const button = $("animate");
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    function change(enabled) {
      $("traces").src = "screens/paths." + (enabled ? "gif" : "png");
      button.textContent = enabled ? "Standbild anzeigen" : "Laufwege abspielen";
      button.setAttribute("aria-pressed", String(enabled));
    }
    change(!media.matches);
    button.onclick = () => change(button.getAttribute("aria-pressed") !== "true");
    media.addEventListener("change", () => change(!media.matches));
  }

  function pairedTransfer() {
    const matches = window.ARENA.transfer;
    const lineFor = (key, label) => {
      const tiles = matches.map(([id, after]) => {
        const win = (key === "before" ? rows[id - 1][3] : after) === 1;
        const summary = win ? "Sieg" : "Kein Sieg";
        return `<span class="${win ? "won" : ""}" title="Partie ${id} · ${summary}" aria-label="Partie ${id} · ${summary}">${win ? "✓" : "–"}</span>`;
      });
      return `<div class="pair-row"><b>${label}</b><div>${tiles.join("")}</div></div>`;
    };
    $("pairs").innerHTML =
      '<div class="line"><strong>Siege des Llama-Netzes</strong><span class="mono">25 Paare</span></div>' +
      lineFor("before", "5.000 Spiele") +
      lineFor("after", "50.000 Spiele") +
      '<p class="small">Je ein Feld pro Partie. Gleiche Spalte, gleiche Bedingungen. Ein Haken steht für einen Sieg.</p>';
  }

  function timing() {
    const clock = rows.filter((r) => r[11] === 1);
    const sum = (r, first, last) => r.slice(first, last).reduce((a, b) => a + b, 0);
    const measures = [
      ["Planung und Netze · p95", "ms", (r) => r[9] / 1000, 3, true],
      ["Fünf Netze · p95", "ms", (r) => r[8] / 1000, 3, true],
      ["Über 66,7 ms", "Schritte", (r) => r[10], 0, true],
      ["Aufnahmedauer", "s", (r) => r[4] / 10000, 1],
      ["Emulatorbilder", "Bilder", (r) => r[5], 0],
      ["Entscheidungsschritte", "Schritte", (r) => r[6], 0],
      ["Ausgaben mit Auswahl", "Ausgaben", (r) => r[7], 0],
      ["Anteil mit Auswahl", "%", (r) => (100 * r[7]) / (5 * r[6]), 1],
      ["Feuerbefehle", "Befehle", (r) => sum(r, 12, 17), 0],
      ["Aktive Bilder aller Plätze", "Platzbilder", (r) => sum(r, 17, 22), 0],
      ...seats.map((s, i) => ["Feuer · " + s, "Befehle", (r) => r[12 + i], 0]),
      ...seats.map((s, i) => ["Aktive Bilder · " + s, "Bilder", (r) => r[17 + i], 0]),
    ];
    $("measure").innerHTML = measures
      .map(([title], i) => `<option value="${i}">${title}</option>`)
      .join("");
    function draw() {
      const idx = Number($("measure").value);
      const [title, unit, read, digits, paced] = measures[idx];
      const source = paced ? clock : rows;
      const values = source.map(read);
      const min = Math.min(...values),
        max = Math.max(...values);
      const x = (i) => 64 + (885 * i) / (values.length - 1);
      const y = (v) => 199 - (166 * v) / (max || 1);
      let svg = "";
      for (let j = 0; j <= 4; j++) {
        const val = (max * j) / 4;
        svg +=
          line(64, y(val), 949, y(val)) +
          text(54, y(val) + 4, fmt(val, digits || Number(max < 6)), soft, "end", 13);
      }
      for (const i of [0, 0.2, 0.4, 0.6, 0.8, 1]) {
        const index = Math.max(0, Math.round(i * source.length) - 1);
        svg += text(x(index), 221, "#" + (1 + index), soft, "middle", 13);
      }
      svg += path(
        values.map((v, i) => [x(i), y(v)]),
        ice,
        2.4,
      );
      if (paced)
        values.forEach((v, i) => {
          svg += dot(x(i), y(v), ice, 4);
        });
      plot("spark", title + " pro Partie", svg + '<g id="cursor"></g>', 232, 980);
      $("range").textContent = `Min. ${fmt(min, digits)} · Max. ${fmt(max, digits)} ${unit}`;
      $("metric-note").textContent = paced
        ? idx === 2
          ? "Überschreitungen je Partie, synchronisiert mit der Uhr."
          : "95. Perzentil je Partie. Nur die 30 uhrsynchronisierten Läufe."
        : "Alle Partien in der Reihenfolge von Zufallswert und Startplatzwechsel. Die letzten zwei Gruppen von Messgrößen zeigen einzelne Plätze.";
      let index = values.indexOf(max);
      const el = $("spark").firstElementChild;
      el.setAttribute("tabindex", "0");
      function focus(i) {
        index = Math.max(0, Math.min(values.length - 1, i));
        $("cursor").innerHTML =
          line(x(index), 23, x(index), 199, lime) + dot(x(index), y(values[index]), lime, 6);
        $("point").textContent = `Partie ${index + 1} · ${fmt(values[index], digits)} ${unit}`;
      }
      el.onpointermove = (e) =>
        focus(
          Math.round(
            ((((e.clientX - el.getBoundingClientRect().left) / el.getBoundingClientRect().width) * 980 -
              64) /
              885) *
              (values.length - 1),
          ),
        );
      el.onkeydown = (e) => {
        if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
          e.preventDefault();
          focus(index + (e.key === "ArrowRight" ? 1 : -1));
        }
      };
      focus(index);
    }
    const colors = [ice, lime, "#ffae6c", "#b9a2ff", "#ff818e"];
    const seatColors = ["#fff7e2", "#acb4d7", "#ff818e", "#76bcff", "#77e5a0"];
    measures.forEach(([title, unit, read, digits, paced], index) => {
      const values = (paced ? clock : rows).map(read);
      const peak = Math.max(...values);
      const high = fmt(peak, digits);
      const low = fmt(Math.min(...values), digits);
      const color = (index < 10 ? colors : seatColors)[index % 5];
      const points = values.map((value, i) => [
        3 + (244 * i) / (values.length - 1),
        66 - (61 * value) / (peak || 1),
      ]);
      const item = document.createElement("button");
      item.type = "button";
      item.setAttribute("aria-controls", "inspector");
      item.setAttribute("aria-label", title + ", " + low + " bis " + high + " " + unit + " im Detail");
      item.innerHTML = `<strong>${title}</strong>
        <span>${low} – ${high} ${unit}</span>
        <svg viewBox="0 0 250 88" aria-hidden="true">
        ${line(3, 5, 247, 5)}${line(3, 36, 247, 36)}${line(3, 66, 247, 66)}
        <polygon fill="${color}" opacity="0.09" points="3,66 ${points.join(" ")} 247,66"/>
        ${path(points, color, paced ? 2.4 : 1.25)}
        ${text(3, 84, "#1", soft, "start", 12)}
        ${text(247, 84, "#" + values.length, soft, "end", 12)}
        </svg>`;
      item.onclick = () => {
        $("measure").value = String(index);
        draw();
        $("inspector").scrollIntoView({ block: "center" });
        $("spark").firstElementChild.focus({ preventScroll: true });
      };
      $("all-series").append(item);
    });
    $("measure").onchange = draw;
    draw();
  }

  function replay() {
    const labels = ["#fff7e2", "#c3c4db", "#ff7b82", "#76bcff", "#77e5a0"];
    const icons = { U: "↑", D: "↓", R: "→", L: "←", F: "✹", "-": "·" };
    const slider = $("input-position");
    const toggle = $("input-toggle");
    let timer = null;
    function display(n) {
      const index = Math.max(0, Math.min(excerpt.length - 1, n));
      slider.value = index;
      const start = Math.max(0, Math.min(index - 10, excerpt.length - 21));
      $("input-readout").textContent =
        "Bild " + excerpt[index][0] + " · " + fmt((excerpt[index][0] * 2048) / 121673, 3) + " s";
      $("input-rows").innerHTML = seats
        .map((seat, k) => {
          const current = excerpt[index][k + 1];
          const player = students[(k + 5 - rows[3][2]) % 5];
          const lane = excerpt
            .map((keys, j) => {
              const act = keys[k + 1];
              const cls =
                (act === "F" ? "shot" : act === "-" ? "quiet" : "") +
                (j === index ? " marked" : "") +
                (j >= start && j < start + 21 ? " visible" : "");
              return `<i class="${cls}" title="Bild ${keys[0]}">${icons[act]}</i>`;
            })
            .join("");
          return `<div class="lane" style="--slot:${labels[k]}"><label>${player.name}<span>${seat}</span></label><div class="keys">${lane}</div><b class="${current === "F" ? "shot" : ""}">${icons[current]}</b></div>`;
        })
        .join("");
    }
    function stop() {
      clearInterval(timer);
      timer = null;
      toggle.textContent = "Abspielen";
    }
    toggle.onclick = () => {
      if (timer !== null) {
        stop();
        return;
      }
      display(0);
      toggle.textContent = "Pause";
      timer = setInterval(() => {
        display(Number(slider.value) + 1);
        if (Number(slider.value) === excerpt.length - 1) stop();
      }, 4000 / 15);
    };
    slider.oninput = () => {
      stop();
      display(Number(slider.value));
    };
    $("input-prev").onclick = () => {
      stop();
      display(Number(slider.value) - 1);
    };
    $("input-next").onclick = () => {
      stop();
      display(Number(slider.value) + 1);
    };
    display(39);
  }
  showPaths();
  trainingLength();
  pairedTransfer();
  progress();
  durations();
  quality();
  stillness();
  timing();
  replay();
})();
