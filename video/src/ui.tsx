import type React from "react";
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { C, CARD, a } from "./theme";

const spring = Easing.spring({ damping: 14 });
const out = Easing.bezier(0.16, 1, 0.3, 1);

/** Rises and fades in `delay` seconds after its scene starts. */
export const Rise: React.FC<{ delay?: number; style?: React.CSSProperties; children: React.ReactNode }> = ({ delay = 0, style, children }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div
      style={{
        opacity: interpolate(frame, [delay * fps, (delay + 0.6) * fps], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
        translate: interpolate(frame, [delay * fps, (delay + 0.8) * fps], ["0px 80px", "0px 0px"], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: out }),
        ...style,
      }}
    >
      {children}
    </div>
  );
};

/** Springs in from a small scale. */
export const Pop: React.FC<{ delay?: number; style?: React.CSSProperties; children: React.ReactNode }> = ({ delay = 0, style, children }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div
      style={{
        opacity: interpolate(frame, [delay * fps, (delay + 0.25) * fps], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
        scale: interpolate(frame, [delay * fps, (delay + 0.9) * fps], [0.4, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: spring, output: "perceptual-scale" }),
        ...style,
      }}
    >
      {children}
    </div>
  );
};

/** A bar that grows upward (vertical) or rightward (horizontal) from zero. */
export const Grow: React.FC<{ delay?: number; horizontal?: boolean; style?: React.CSSProperties }> = ({ delay = 0, horizontal, style }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = interpolate(frame, [delay * fps, (delay + 1) * fps], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: spring });
  return <div style={{ transformOrigin: horizontal ? "left" : "bottom", scale: horizontal ? `${p} 1` : `1 ${p}`, ...style }} />;
};

/** Counts from 0 to `to` (en-IN grouping for India, en-US for US). */
export const Count: React.FC<{ to: number; delay?: number; prefix?: string; decimals?: number; locale?: string }> = ({ to, delay = 0, prefix = "", decimals = 0, locale = "en-IN" }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const v = interpolate(frame, [delay * fps, (delay + 1.6) * fps], [0, to], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: out });
  return <>{prefix + v.toLocaleString(locale, { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}</>;
};

export const Grad: React.FC<{ warm?: boolean; children: React.ReactNode }> = ({ warm, children }) => (
  // solid colour: gradient-clipped text shows as a filled box in some players/previews
  <span style={{ color: warm ? C.num2 : C.num }}>{children}</span>
);

export const Card: React.FC<{ style?: React.CSSProperties; children: React.ReactNode }> = ({ style, children }) => (
  <div style={{ ...CARD, ...style }}>{children}</div>
);

export const Heading: React.FC<{ children: React.ReactNode; size?: number }> = ({ children, size = 84 }) => (
  <Rise delay={0.1}>
    <h2 style={{ ...CARD, margin: 0, padding: "10px 26px", fontSize: size, fontWeight: 800, lineHeight: 1.25, textAlign: "center", color: C.ink }}>{children}</h2>
  </Rise>
);

export const Pill: React.FC<{ children: React.ReactNode; delay?: number }> = ({ children, delay = 0 }) => (
  <Pop delay={delay}>
    <div style={{ padding: "14px 40px", borderRadius: 60, fontWeight: 800, fontSize: 34, color: C.onAccent, background: `linear-gradient(90deg,${C.orange},${C.coral})`, boxShadow: `0 10px 30px ${a(C.coral, 0.35)}`, marginBottom: 34 }}>
      {children}
    </div>
  </Pop>
);
