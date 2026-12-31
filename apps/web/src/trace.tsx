import { useState } from "react";
import { AudioLines } from "lucide-react";
import type { Models } from "./client";

export function Timing({ trace: t }: { trace: Models["Trace"] }) {
  const clocks = Array.from(t.bits, (_, i) => i);
  const [index, set] = useState((t.first_divergence || 1) - 1);
  const tracks = [
    ["Input", t.bits],
    ["Expected", t.expected],
    ["Observed", t.observed],
  ];
  const width = 500 / t.bits.length;
  return (
    <section className="instrument">
      <div className="sectionTitle">
        <h2>
          <AudioLines /> Timing diagram
        </h2>
        <span className="mono">PATTERN {t.pattern}</span>
      </div>
      <div className="wave">
        <svg
          viewBox="0 0 640 303"
          role="group"
          aria-label={
            "Timing diagram. First divergence at clock " + t.first_divergence
          }
        >
          <defs>
            <pattern
              id="dots"
              width="10"
              height="10"
              patternUnits="userSpaceOnUse"
            >
              <circle cx="5" cy="5" r="0.8" fill="currentColor" opacity=".19" />
            </pattern>
          </defs>
          <rect x="120" y="42" width="500" height="194" fill="url(#dots)" />
          {clocks.map((i) => (
            <g key={i}>
              <rect
                x={120 + width * i}
                y="10"
                width={width}
                height="226"
                fill={
                  i + 1 === t.first_divergence
                    ? "var(--red)"
                    : i === index
                      ? "currentColor"
                      : "transparent"
                }
                opacity=".085"
              />
              <path d={"M" + (120 + width * i) + " 42v194"} className="grid" />
              <text
                x={120 + width * (i + 0.5)}
                y="30"
                textAnchor="middle"
                className={i + 1 === t.first_divergence ? "danger" : ""}
              >
                {String(i + 1).padStart(2, "0")}
              </text>
            </g>
          ))}
          <text x="4" y="30">
            Clock
          </text>
          {tracks.map(([name, bits], j) => (
            <g key={name} transform={"translate(0 " + (j * 64 + 54) + ")"}>
              <text x="4" y="23">
                {name}
              </text>
              <path d="M120 34H620" className="grid" />
              <path
                className="track"
                d={clocks
                  .map(
                    (i) =>
                      (i ? "V" : "M120 ") +
                      (bits[i] === "1" ? 4 : 34) +
                      "h" +
                      width,
                  )
                  .join("")}
              />
              {clocks.map((i) => (
                <text
                  className={
                    t.expected[i] !== t.observed[i] && j > 0 ? "danger" : ""
                  }
                  key={i}
                  x={120 + (i + 0.5) * width}
                  y="23"
                  textAnchor="middle"
                >
                  {bits[i]}
                </text>
              ))}
            </g>
          ))}
          {t.windows.map(({ start: a, end: b }, i) => (
            <g
              key={a}
              transform={
                "translate(" +
                (120 + (a - 1) * width + 2) +
                " " +
                (243 + (i % 2) * 29) +
                ")"
              }
            >
              <path
                d={"M0 0v5h" + ((b - a + 1) * width - 4) + "v-5"}
                className="bracket"
              />
              <text x={(width * (b - a + 1)) / 2} y="24" textAnchor="middle">
                Match {a}–{b}
              </text>
            </g>
          ))}
          {clocks.map((i) => (
            <rect
              key={i}
              x={120 + i * width + 1}
              y="10"
              width={width - 2}
              height="225"
              role="button"
              tabIndex={0}
              aria-label={"Inspect clock " + (i + 1)}
              aria-pressed={index === i}
              className="probe"
              onFocus={() => set(i)}
              onMouseEnter={() => set(i)}
              onClick={() => set(i)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  set(i);
                }
              }}
            />
          ))}
        </svg>
      </div>
      <div className="readout" aria-live="polite">
        <b>CLK {index + 1}</b>
        {tracks.map(([label, bits]) => (
          <span key={label}>
            {label} <b>{bits[index]}</b>
          </span>
        ))}
        <strong>
          {t.expected[index] !== t.observed[index] ? "Mismatch" : "Match"}
        </strong>
      </div>
      <details>
        <summary>Clock values · {t.source}</summary>
        <table>
          <thead>
            <tr>
              <th>Clock</th>
              {clocks.map((i) => (
                <th key={i}>{i + 1}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {tracks.map(([label, bits]) => (
              <tr key={label}>
                <th>{label}</th>
                {Array.from(bits, (b, i) => (
                  <td key={i}>{b}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </section>
  );
}
