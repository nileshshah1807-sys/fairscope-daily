import type React from "react";
import { Audio } from "@remotion/media";
import { AbsoluteFill, Composition, Img, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { SCENES, TOTAL_SECONDS } from "./generated";
import contentJson from "./content.json";
import { C, CARD, FONT, a } from "./theme";
import { Card, Count, Grad, Grow, Pill, Pop, Rise } from "./ui";

// Long YouTube video, 1920x1080. Words and numbers come from content.json (pipeline/build_long.py).
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const content = contentJson as any;
const S = content.scenes;
const FPS = 30;
const COLOR: Record<string, string> = { orange: C.orangeText, teal: C.tealText, num2: C.num2, coral: C.coralText };

const Stage: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <AbsoluteFill style={{ padding: "150px 130px 120px", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", textAlign: "center", color: C.ink }}>
    {children}
  </AbsoluteFill>
);
const H: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <Rise delay={0.1}><h2 style={{ ...CARD, margin: "0 0 30px", padding: "6px 44px", fontSize: 72, fontWeight: 800, lineHeight: 1.2 }}>{children}</h2></Rise>
);

const Stat: React.FC<{ label: string; value: string; i: number }> = ({ label, value, i }) => (
  <Pop delay={0.5 + i * 0.15}>
    <Card style={{ padding: "28px 20px", height: "100%", boxSizing: "border-box" }}>
      <div style={{ fontSize: 30, color: C.dim, fontWeight: 600 }}>{label}</div>
      <div style={{ fontSize: value.length > 22 ? 32 : value.length > 12 ? 42 : 58, fontWeight: 900, marginTop: 8, lineHeight: 1.2 }}><Grad warm={i % 2 === 0}>{value}</Grad></div>
    </Card>
  </Pop>
);
const Grid: React.FC<{ stats: string[][] }> = ({ stats }) => (
  <div style={{ display: "grid", gridTemplateColumns: `repeat(${stats.length % 4 === 0 ? 4 : 3},1fr)`, gap: 26, width: "100%" }}>
    {stats.map(([l, v], i) => <Stat key={l} label={l} value={v} i={i} />)}
  </div>
);

const Title = () => (
  <Stage>
    <Pop delay={0.1}><Img src={staticFile("logo_fairscope.png")} style={{ width: 170, height: 170, marginBottom: 24, filter: `drop-shadow(0 18px 40px ${a(C.teal, 0.45)})` }} /></Pop>
    <Pill delay={0.4}>Fair value deep dive</Pill>
    <Rise delay={0.6}>
      <Card style={{ padding: "26px 70px" }}>
        <h1 style={{ margin: 0, fontSize: 120, fontWeight: 900, lineHeight: 1.05 }}><Grad>{content.company}</Grad></h1>
        <Rise delay={1.0} style={{ fontSize: 44, color: C.dim, marginTop: 24 }}>{S.title.sub}</Rise>
        <Rise delay={1.3} style={{ fontSize: 32, color: C.dim, marginTop: 14 }}>{S.title.date}</Rise>
      </Card>
    </Rise>
  </Stage>
);

// eslint-disable-next-line @typescript-eslint/no-explicit-any
const About: React.FC<{ s: any }> = ({ s }) => (
  <Stage>
    <Pill>{s.pill}</Pill>
    <H>{s.heading}</H>
    <Rise delay={0.5} style={{ width: "100%" }}>
      <Card style={{ padding: "44px 56px", fontSize: s.text.length > 500 ? 36 : 42, lineHeight: 1.55, textAlign: "left" }}>{s.text}</Card>
    </Rise>
  </Stage>
);

// eslint-disable-next-line @typescript-eslint/no-explicit-any
const Facts: React.FC<{ s: any }> = ({ s }) => (
  <Stage>
    <Pill>{s.pill}</Pill>
    <H>{s.heading}</H>
    <Grid stats={s.stats} />
    {s.box ? (
      <Pop delay={1.6}>
        <div style={{ marginTop: 34, padding: "22px 40px", borderRadius: 28, fontSize: 38, fontWeight: 800, lineHeight: 1.4, background: C.note, border: `2px solid ${a(C.coral, 0.45)}` }}>
          {s.box.map((l: string) => <div key={l}>{l}</div>)}
        </div>
      </Pop>
    ) : null}
  </Stage>
);

// eslint-disable-next-line @typescript-eslint/no-explicit-any
const Trend: React.FC<{ s: any }> = ({ s }) => (
  <Stage>
    <Pill>{s.pill}</Pill>
    <H>{s.heading}</H>
    <Card style={{ width: "100%", padding: "30px 50px 24px", boxSizing: "border-box" }}>
      <div style={{ display: "flex", gap: 50, alignItems: "flex-end", height: 470, justifyContent: "center" }}>
        {/* eslint-disable-next-line @typescript-eslint/no-explicit-any */}
        {s.bars.map((b: any, i: number) => (
          <div key={b.year} style={{ display: "flex", flexDirection: "column", alignItems: "center", flex: 1, height: "100%", justifyContent: "flex-end" }}>
            <div style={{ display: "flex", gap: 14, alignItems: "flex-end", height: "100%" }}>
              {[[b.hr, b.rev, C.teal, C.tealText], [b.hn, b.net, C.coral, C.coralText]].map(([h, v, col, text], j) => (
                <div key={j} style={{ display: "flex", flexDirection: "column", justifyContent: "flex-end", alignItems: "center", height: "100%", width: 110 }}>
                  <Rise delay={1 + i * 0.2} style={{ fontSize: 24, fontWeight: 800, color: text as string, marginBottom: 8, whiteSpace: "nowrap" }}>{v as string}</Rise>
                  <Grow delay={0.5 + i * 0.2} style={{ width: "100%", height: Math.max(6, 340 * (h as number)), borderRadius: "16px 16px 6px 6px", background: `linear-gradient(${col},${a(col as string, 0.55)})` }} />
                </div>
              ))}
            </div>
            <div style={{ fontSize: 32, fontWeight: 700, marginTop: 12 }}>{b.year}</div>
          </div>
        ))}
      </div>
      <div style={{ display: "flex", gap: 40, justifyContent: "center", fontSize: 30, fontWeight: 700, marginTop: 14 }}>
        <span style={{ color: C.tealText }}>■ Revenue</span><span style={{ color: C.coralText }}>■ Net profit</span>
        {s.note ? <span>• {s.note}</span> : null}
      </div>
    </Card>
  </Stage>
);

const Methods = () => (
  <Stage>
    <Pill>{S.methods.pill}</Pill>
    <H><Grad>{S.methods.heading[0]}</Grad>{S.methods.heading[1]}</H>
    <div style={{ display: "flex", gap: 30, width: "100%" }}>
      {/* eslint-disable-next-line @typescript-eslint/no-explicit-any */}
      {S.methods.items.map((m: any, i: number) => (
        <Rise key={m.name} delay={0.6 + i * 0.3} style={{ flex: 1 }}>
          <Card style={{ padding: "34px 34px", textAlign: "left", height: "100%", boxSizing: "border-box" }}>
            <div style={{ fontSize: 44, fontWeight: 800 }}>{m.name}</div>
            <div style={{ fontSize: 84, fontWeight: 900, marginTop: 10 }}><Grad warm={i === 1}>{m.value}</Grad></div>
            <div style={{ height: 22, borderRadius: 12, background: a(C.ink, 0.08), marginTop: 18, overflow: "hidden" }}>
              <Grow horizontal delay={1.1 + i * 0.3} style={{ width: `${m.weight * 100}%`, height: "100%", borderRadius: 12, background: `linear-gradient(90deg,${C.teal},${C.orange},${C.coral})` }} />
            </div>
            <div style={{ fontSize: 30, color: C.dim, marginTop: 14, lineHeight: 1.4 }}>{m.why}</div>
          </Card>
        </Rise>
      ))}
    </div>
  </Stage>
);

const CASE = [`linear-gradient(${C.coralLight},${C.coral})`, `linear-gradient(${C.yellow},${C.orange})`, `linear-gradient(${C.tealLight},${C.teal})`];
const CASE_TEXT = [C.coralText, C.orangeText, C.tealText];
const Scenarios = () => (
  <Stage>
    <H>{S.scenarios.heading[0]}<Grad>{S.scenarios.heading[1]}</Grad></H>
    <div style={{ display: "flex", gap: 60, width: "100%", alignItems: "center" }}>
      <Card style={{ flex: 1.3, display: "flex", gap: 40, alignItems: "flex-end", height: 560, boxSizing: "border-box", padding: "20px 36px" }}>
        {/* eslint-disable-next-line @typescript-eslint/no-explicit-any */}
        {S.scenarios.cases.map((c: any, i: number) => (
          <div key={c.name} style={{ flex: 1, height: "100%", display: "flex", flexDirection: "column", justifyContent: "flex-end" }}>
            <Rise delay={1.1 + i * 0.2} style={{ fontSize: 50, fontWeight: 900, color: CASE_TEXT[i], marginBottom: 12 }}>{c.value}</Rise>
            <Grow delay={0.5 + i * 0.2} style={{ height: 380 * c.h, borderRadius: "22px 22px 8px 8px", background: CASE[i] }} />
            <div style={{ fontSize: 38, fontWeight: 700, marginTop: 14 }}>{c.name}</div>
          </div>
        ))}
      </Card>
      <Rise delay={2} style={{ flex: 1 }}>
        <Card style={{ padding: "50px 40px" }}>
          <div style={{ fontSize: 40, color: C.dim, fontWeight: 600 }}>{S.scenarios.fvLabel}</div>
          <div style={{ fontSize: 120, fontWeight: 900, lineHeight: 1.1 }}>
            <Grad><Count to={S.scenarios.fv} decimals={S.scenarios.decimals} locale={content.locale} delay={2.3} prefix={S.scenarios.prefix} /></Grad>
          </div>
        </Card>
      </Rise>
    </div>
  </Stage>
);

const Verdict = () => (
  <Stage>
    <H><Grad>{S.verdict.heading}</Grad></H>
    <div style={{ display: "flex", gap: 50, width: "100%", alignItems: "center" }}>
      <Rise delay={0.4} style={{ flex: 1.4 }}>
        <Card style={{ padding: "22px 48px" }}>
          {S.verdict.rows.map(([label, value, color]: string[], i: number) => (
            <Rise key={label} delay={0.6 + i * 0.2}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: 40, padding: "14px 0", borderBottom: i < S.verdict.rows.length - 1 ? `2px dashed ${a(C.ink, 0.15)}` : "none" }}>
                <span>{label}</span><b style={{ fontSize: 52, fontWeight: 900, color: COLOR[color] ?? C.num }}>{value}</b>
              </div>
            </Rise>
          ))}
        </Card>
      </Rise>
      <Pop delay={1.9} style={{ flex: 1 }}>
        <div style={{ padding: "40px 36px", borderRadius: 28, fontSize: 44, fontWeight: 800, lineHeight: 1.4, background: C.note, border: `2px solid ${a(C.coral, 0.45)}` }}>
          {S.verdict.box.map((l: string) => <div key={l}>{l}</div>)}
        </div>
      </Pop>
    </div>
  </Stage>
);

const Range = () => {
  const r = S.range;
  const lo = Math.min(r.price, r.p10) * 0.9, hi = Math.max(r.price, r.p90) * 1.1;
  const x = (v: number) => 60 + ((v - lo) / (hi - lo)) * 1380;
  const peak = x(r.p50);
  // keeps the outer numbers from being cut off at the chart edge (21 = widest digit)
  const inside = (px: number, label: string, anchor: string) => anchor === "end" ? Math.max(px, label.length * 21) : anchor === "start" ? Math.min(px, 1500 - label.length * 21) : px;
  return (
    <Stage>
      <H>{r.heading[0]}<Grad>{r.heading[1]}</Grad>{r.heading[2]}</H>
      <Rise delay={0.4} style={{ width: "100%" }}>
        <Card style={{ padding: "30px 40px 20px" }}>
          <svg viewBox="0 0 1500 400" style={{ width: "100%", height: 390 }}>
            <defs><linearGradient id="bellL" x1="0" x2="1"><stop offset="0" stopColor={C.coral} /><stop offset=".45" stopColor={C.orange} /><stop offset="1" stopColor={C.teal} /></linearGradient></defs>
            <path d={`M${x(r.p10) - 200},340 C${x(r.p10)},338 ${peak - 250},80 ${peak},70 C${peak + 250},60 ${x(r.p90)},330 ${x(r.p90) + 200},338`} fill="none" stroke="url(#bellL)" strokeWidth={10} strokeLinecap="round" />
            {([[x(r.p10), r.labels[0], C.coral, "end"], [x(r.p50), r.labels[1], C.orange, "middle"], [x(r.p90), r.labels[2], C.teal, "start"]] as const).map(([px, label, color, anchor], i) => (
              <g key={label}>
                <line x1={px} y1={60} x2={px} y2={340} stroke={color} strokeWidth={3} strokeDasharray="8 8" />
                <text x={inside(px, label, anchor)} y={i === 1 ? 392 : 372} fill={C.ink} fontSize={32} fontWeight={800} textAnchor={anchor}>{label}</text>
              </g>
            ))}
            <line x1={x(r.price)} y1={40} x2={x(r.price)} y2={340} stroke={C.ink} strokeWidth={5} />
            <text x={Math.min(Math.max(x(r.price), 180), 1320)} y={32} fill={C.ink} fontSize={34} fontWeight={800} textAnchor="middle">{r.priceLabel}</text>
          </svg>
          <div style={{ fontSize: 30, fontWeight: 700 }}>{r.axis}</div>
        </Card>
      </Rise>
      <Rise delay={1.8} style={{ width: "100%" }}>
        <Card style={{ marginTop: 26, padding: "22px 34px", fontSize: 38, lineHeight: 1.4 }}>
          <b><Grad>{r.prob}</Grad></b>{r.note[0]}{r.note[1] ? <> • {r.note[1]}</> : null}
        </Card>
      </Rise>
    </Stage>
  );
};

const Closing = () => (
  <Stage>
    <div style={{ display: "flex", gap: 44, width: "100%", alignItems: "stretch" }}>
      <Rise delay={0.1} style={{ flex: 1.4 }}>
        <Card style={{ padding: "40px 48px", border: `2px solid ${a(C.coral, 0.45)}`, height: "100%", boxSizing: "border-box" }}>
          <div style={{ fontSize: 70 }}>⚠️</div>
          <div style={{ fontSize: 64, fontWeight: 800 }}><Grad warm>{S.closing.title}</Grad></div>
          <div style={{ fontSize: 38, lineHeight: 1.5, marginTop: 16 }}>
            {S.closing.lines.map((l: string) => <div key={l}>{l}</div>)}
            <b>{S.closing.bold}</b>
          </div>
        </Card>
      </Rise>
      <Pop delay={1.6} style={{ flex: 1 }}>
        <Card style={{ padding: "50px 40px", height: "100%", boxSizing: "border-box", display: "flex", flexDirection: "column", justifyContent: "center", background: `linear-gradient(135deg,${C.teal},${C.orange} 60%,${C.coral})`, border: "2px solid rgba(255,255,255,.6)", color: C.onAccent }}>
          <div style={{ fontSize: 48, fontWeight: 800, lineHeight: 1.3 }}>{S.closing.cta1}</div>
          <div style={{ fontSize: 60, fontWeight: 900, marginTop: 18 }}>{S.closing.cta2}</div>
          <div style={{ fontSize: 40, fontWeight: 800, marginTop: 30 }}>👍 Like & Subscribe</div>
        </Card>
      </Pop>
    </div>
  </Stage>
);

// eslint-disable-next-line @typescript-eslint/no-explicit-any
const SLIDE: Record<string, React.FC<{ s: any }>> = {
  title: Title, about: About, facts: Facts, summary: Facts, trend: Trend,
  methods: Methods, scenarios: Scenarios, verdict: Verdict, range: Range, closing: Closing,
};

const Background = () => (
  <AbsoluteFill style={{ background: `radial-gradient(120% 90% at 50% 0%,${C.bgTop} 0%,${C.paper} 50%,${C.bgBottom} 100%)` }} />
);
const Photo: React.FC<{ src: string; frames: number }> = ({ src, frames }) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ opacity: interpolate(frame, [0, 12, frames - 12, frames], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }), overflow: "hidden" }}>
      <Img src={staticFile(src)} style={{ width: "100%", height: "100%", objectFit: "cover", scale: interpolate(frame, [0, frames], [1.05, 1.15]) }} />
      <AbsoluteFill style={{ background: `linear-gradient(180deg,${a(C.bgTop, C.veil)} 0%,${a(C.paper, C.veil + 0.08)} 50%,${a(C.bgBottom, C.veil)} 100%)` }} />
    </AbsoluteFill>
  );
};
const Shell: React.FC<{ seconds: number; children: React.ReactNode }> = ({ seconds, children }) => {
  const frame = useCurrentFrame();
  const end = seconds * FPS;
  return (
    <AbsoluteFill style={{ opacity: interpolate(frame, [0, 12, end - 12, end], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }), scale: interpolate(frame, [0, 18], [1.03, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) }}>
      {children}
    </AbsoluteFill>
  );
};
const Progress = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  return (
    <div style={{ position: "absolute", left: 130, right: 130, bottom: 50, height: 10, borderRadius: 10, background: a(C.bgTop, 0.75), overflow: "hidden" }}>
      <div style={{ height: "100%", background: `linear-gradient(90deg,${C.teal},${C.yellow},${C.orange},${C.coral})`, transformOrigin: "left", scale: `${frame / durationInFrames} 1` }} />
    </div>
  );
};

export const LongVideo: React.FC = () => {
  const { fps } = useVideoConfig();
  const slides = content.slides ?? [];
  return (
    <AbsoluteFill style={{ fontFamily: FONT, color: C.ink, textAlign: "center" }}>
      <Background />
      {SCENES.map((scene, i) => (
        <Sequence key={`bg${i}`} from={Math.round(scene.start * fps)} durationInFrames={Math.round(scene.duration * fps) + 12}>
          <Photo src={content.photos?.[i % 7]?.file ?? `bg/${content.market}/scene${(i % 7) + 1}.jpg`} frames={Math.round(scene.duration * fps) + 12} />
        </Sequence>
      ))}
      <div style={{ position: "absolute", top: 36, left: 0, right: 0, fontWeight: 700, letterSpacing: 6, fontSize: 28, color: C.ink }}>
        <span style={{ display: "inline-block", padding: "8px 34px", borderRadius: 60, background: a(C.bgBottom, 0.92) }}>
          DR. NILESH SHAH • <span style={{ color: C.capHigh }}>STOCKS FAIRSCOPE</span>
        </span>
      </div>
      {SCENES.map((scene, i) => {
        const s = slides[i];
        const Slide = s ? SLIDE[s.type] : null;
        return Slide ? (
          <Sequence key={i} name={s.type} from={Math.round(scene.start * fps)} durationInFrames={Math.round(scene.duration * fps)}>
            <Shell seconds={scene.duration}><Slide s={s} /></Shell>
          </Sequence>
        ) : null;
      })}
      <Progress />
      <Audio src={staticFile("audio.wav")} />
    </AbsoluteFill>
  );
};

export const LongComposition = () => (
  <Composition id="Long" component={LongVideo} durationInFrames={Math.ceil(TOTAL_SECONDS * FPS)} fps={FPS} width={1920} height={1080} />
);
