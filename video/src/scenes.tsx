import type React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import content from "./content.json";
import { C, a } from "./theme";
import { Card, Count, Grad, Grow, Heading, Pill, Pop, Rise } from "./ui";

// All words and numbers come from content.json (written by pipeline/build_content.py; edit it to change the video).
const S = content.scenes;

// Content stays between y≈200 and y≈1460; the captions own the strip below.
const Stage: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <AbsoluteFill style={{ padding: "210px 80px 470px", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", textAlign: "center", color: C.ink }}>
    {children}
  </AbsoluteFill>
);
const sub: React.CSSProperties = { fontSize: 44, color: C.dim, marginTop: 26, lineHeight: 1.4 };
const note: React.CSSProperties = { marginTop: 40, padding: "28px 34px", fontSize: 44, lineHeight: 1.45, width: "100%" };
const COLOR: Record<string, string> = { orange: C.orangeText, teal: C.tealText, num2: C.num2, coral: C.coralText };

export const TitleScene = () => (
  <Stage>
    <Pop delay={0.1}>
      <Img src={staticFile("logo_fairscope.png")} style={{ width: 200, height: 200, marginBottom: 30, filter: `drop-shadow(0 18px 40px ${a(C.teal, 0.45)})` }} />
    </Pop>
    <Pill delay={0.4}>{S.title.pill}</Pill>
    <Rise delay={0.6}>
      <Card style={{ padding: "34px 44px" }}>
        <h1 style={{ margin: 0, fontSize: S.title.size, fontWeight: 900, lineHeight: 1.08 }}>
          {S.title.name1}
          {S.title.name2 ? <><br /><Grad>{S.title.name2}</Grad></> : null}
        </h1>
        <Rise delay={1.0} style={sub}>{S.title.sub}</Rise>
        <Rise delay={1.4} style={{ ...sub, fontSize: 32 }}>{S.title.date}</Rise>
      </Card>
    </Rise>
  </Stage>
);

const Stat: React.FC<{ label: string; value: string; warm?: boolean; delay: number }> = ({ label, value, warm, delay }) => (
  <Pop delay={delay}>
    <Card style={{ padding: "34px 20px" }}>
      <div style={{ fontSize: 36, color: C.dim, fontWeight: 600 }}>{label}</div>
      <div style={{ fontSize: value.length > 9 ? 52 : 72, fontWeight: 900, marginTop: 6 }}><Grad warm={warm}>{value}</Grad></div>
    </Card>
  </Pop>
);

export const SnapshotScene = () => (
  <Stage>
    <Heading>{S.snapshot.heading[0]}<Grad>{S.snapshot.heading[1]}</Grad></Heading>
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 28, width: "100%", marginTop: 50 }}>
      {S.snapshot.stats.map(([label, value], i) => (
        <Stat key={label} label={label} value={value} warm={i % 2 === 0} delay={0.5 + i * 0.2} />
      ))}
    </div>
    {S.snapshot.note ? (
      <Rise delay={1.8} style={{ width: "100%" }}>
        <Card style={note}>
          {S.snapshot.note}
          <div style={{ display: "flex", gap: 14, justifyContent: "center", marginTop: 18, fontSize: 34 }}>
            {(S.snapshot.chips as string[][]).map(([y, v]) => (
              <span key={y} style={{ padding: "10px 16px", borderRadius: 16, fontWeight: 800, background: a(C.teal, 0.22) }}>{y}<br />{v}</span>
            ))}
          </div>
        </Card>
      </Rise>
    ) : null}
  </Stage>
);

export const MethodsScene = () => (
  <Stage>
    <Pill>{S.methods.pill}</Pill>
    <Heading size={78}><Grad>{S.methods.heading[0]}</Grad>{S.methods.heading[1]}</Heading>
    <div style={{ display: "flex", flexDirection: "column", gap: 24, width: "100%", marginTop: 40 }}>
      {S.methods.items.map((m, i) => (
        <Rise key={m.name} delay={0.6 + i * 0.3}>
          <Card style={{ padding: "26px 34px", textAlign: "left" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", fontSize: 44, fontWeight: 800 }}>
              <span>{m.name}</span>
              <span style={{ fontSize: 58, fontWeight: 900 }}><Grad warm={i === 1}>{m.value}</Grad></span>
            </div>
            <div style={{ height: 20, borderRadius: 12, background: a(C.ink, 0.08), marginTop: 14, overflow: "hidden" }}>
              <Grow horizontal delay={1.1 + i * 0.3} style={{ width: `${m.weight * 100}%`, height: "100%", borderRadius: 12, background: `linear-gradient(90deg,${C.teal},${C.orange},${C.coral})` }} />
            </div>
            <div style={{ fontSize: 30, color: C.dim, marginTop: 10 }}>{m.why}</div>
          </Card>
        </Rise>
      ))}
    </div>
  </Stage>
);

const CASE_STYLE = [
  { color: `linear-gradient(${C.coralLight},${C.coral})`, text: C.coralText },
  { color: `linear-gradient(${C.yellow},${C.orange})`, text: C.orangeText },
  { color: `linear-gradient(${C.tealLight},${C.teal})`, text: C.tealText },
];

export const ScenariosScene = () => (
  <Stage>
    <Heading>{S.scenarios.heading[0]}<Grad>{S.scenarios.heading[1]}</Grad></Heading>
    <Card style={{ display: "flex", gap: 30, alignItems: "flex-end", height: 510, width: "100%", marginTop: 30, padding: "20px 30px" }}>
      {S.scenarios.cases.map((c, i) => (
        <div key={c.name} style={{ flex: 1, height: "100%", display: "flex", flexDirection: "column", justifyContent: "flex-end" }}>
          <Rise delay={1.1 + i * 0.2} style={{ fontSize: c.value.length > 7 ? 38 : 48, fontWeight: 900, color: CASE_STYLE[i].text, marginBottom: 12 }}>{c.value}</Rise>
          <Grow delay={0.5 + i * 0.2} style={{ height: 340 * c.h, borderRadius: "22px 22px 8px 8px", background: CASE_STYLE[i].color }} />
          <div style={{ fontSize: 38, fontWeight: 700, marginTop: 16 }}>{c.name}</div>
        </div>
      ))}
    </Card>
    <Rise delay={2} style={{ width: "100%" }}>
      <Card style={{ marginTop: 34, padding: "30px 40px" }}>
        <div style={{ fontSize: 40, color: C.dim, fontWeight: 600 }}>{S.scenarios.fvLabel}</div>
        <div style={{ fontSize: 130, fontWeight: 900, lineHeight: 1.1 }}>
          <Grad><Count to={S.scenarios.fv} decimals={S.scenarios.decimals} locale={content.locale} delay={2.3} prefix={S.scenarios.prefix} /></Grad>
        </div>
      </Card>
    </Rise>
  </Stage>
);

export const VerdictScene = () => (
  <Stage>
    <Heading><Grad>{S.verdict.heading}</Grad></Heading>
    <Rise delay={0.4} style={{ width: "100%" }}>
      <Card style={{ padding: "26px 44px", marginTop: 36 }}>
        {S.verdict.rows.map(([label, value, color], i) => (
          <Rise key={label} delay={0.6 + i * 0.2}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: 42, padding: "16px 0", borderBottom: i < S.verdict.rows.length - 1 ? `2px dashed ${a(C.ink, 0.15)}` : "none" }}>
              <span style={{ textAlign: "left" }}>{label}</span>
              <b style={{ fontSize: 54, fontWeight: 900, color: COLOR[color] ?? C.num }}>{value}</b>
            </div>
          </Rise>
        ))}
      </Card>
    </Rise>
    <Pop delay={1.9}>
      <div style={{ marginTop: 34, padding: "24px 34px", borderRadius: 28, fontSize: 42, fontWeight: 800, lineHeight: 1.4, background: C.note, border: `2px solid ${a(C.coral, 0.45)}` }}>
        {S.verdict.box.map((line) => <div key={line}>{line}</div>)}
      </div>
    </Pop>
  </Stage>
);

export const RangeScene = () => {
  const r = S.range;
  // x positions: the price and the three percentiles spread over the 900-wide chart
  const lo = Math.min(r.price, r.p10) * 0.9, hi = Math.max(r.price, r.p90) * 1.1;
  const x = (v: number) => 40 + ((v - lo) / (hi - lo)) * 820;
  const peak = x(r.p50);
  // keeps the outer numbers from being cut off at the chart edge (20 = widest digit)
  const inside = (px: number, label: string, anchor: string) => anchor === "end" ? Math.max(px, label.length * 20) : anchor === "start" ? Math.min(px, 900 - label.length * 20) : px;
  return (
    <Stage>
      <Heading>{r.heading[0]}<Grad>{r.heading[1]}</Grad>{r.heading[2]}</Heading>
      <Rise delay={0.4} style={{ width: "100%" }}>
        <Card style={{ padding: "34px 36px 26px", marginTop: 36 }}>
          <svg viewBox="0 0 900 380" style={{ width: "100%", height: 360 }}>
            <defs>
              <linearGradient id="bell" x1="0" x2="1">
                <stop offset="0" stopColor={C.coral} />
                <stop offset=".45" stopColor={C.orange} />
                <stop offset="1" stopColor={C.teal} />
              </linearGradient>
            </defs>
            <path d={`M${x(r.p10) - 120},330 C${x(r.p10)},328 ${peak - 150},80 ${peak},70 C${peak + 150},60 ${x(r.p90)},320 ${x(r.p90) + 120},328`} fill="none" stroke="url(#bell)" strokeWidth={10} strokeLinecap="round" />
            {([
              [x(r.p10), r.labels[0], C.coral, "end"],
              [x(r.p50), r.labels[1], C.orange, "middle"],
              [x(r.p90), r.labels[2], C.teal, "start"],
            ] as const).map(([px, label, color, anchor], i) => (
              <g key={label}>
                <line x1={px} y1={60} x2={px} y2={330} stroke={color} strokeWidth={3} strokeDasharray="8 8" />
                {/* outer labels lean away from the middle one; the middle one drops a line so close values don't overlap */}
                <text x={inside(px, label, anchor)} y={i === 1 ? 372 : 352} fill={C.ink} fontSize={30} fontWeight={800} textAnchor={anchor}>{label}</text>
              </g>
            ))}
            <line x1={x(r.price)} y1={40} x2={x(r.price)} y2={330} stroke={C.ink} strokeWidth={5} />
            <text x={x(r.price)} y={32} fill={C.ink} fontSize={32} fontWeight={800} textAnchor={x(r.price) > 600 ? "end" : x(r.price) < 300 ? "start" : "middle"}>{r.priceLabel}</text>
          </svg>
          <div style={{ fontSize: 32, fontWeight: 700, marginTop: 12 }}>{r.axis}</div>
        </Card>
      </Rise>
      <Rise delay={1.8} style={{ width: "100%" }}>
        <Card style={note}>
          <b><Grad>{r.prob}</Grad></b>{r.note[0]}
          {r.note[1] ? <><br />{r.note[1]}</> : null}
        </Card>
      </Rise>
    </Stage>
  );
};

export const ClosingScene = () => (
  <Stage>
    <Rise delay={0.1} style={{ width: "100%" }}>
      <Card style={{ padding: "44px 48px", border: `2px solid ${a(C.coral, 0.45)}` }}>
        <div style={{ fontSize: 80 }}>⚠️</div>
        <div style={{ fontSize: 70, fontWeight: 800 }}><Grad warm>{S.closing.title}</Grad></div>
        <div style={{ fontSize: 44, lineHeight: 1.45, marginTop: 18 }}>
          {S.closing.lines.map((l) => <div key={l}>{l}</div>)}
          <b>{S.closing.bold}</b>
        </div>
      </Card>
    </Rise>
    <Pop delay={1.6} style={{ width: "100%" }}>
      <Card style={{ marginTop: 40, padding: "40px 40px", background: `linear-gradient(135deg,${C.teal},${C.orange} 60%,${C.coral})`, border: "2px solid rgba(255,255,255,.6)", color: C.onAccent }}>
        <div style={{ fontSize: 50, fontWeight: 800, lineHeight: 1.3 }}>{S.closing.cta1}</div>
        <div style={{ fontSize: 60, fontWeight: 900, marginTop: 18 }}>{S.closing.cta2}</div>
      </Card>
    </Pop>
  </Stage>
);
