import { AbsoluteFill, Img, Still, staticFile } from "remotion";
import contentJson from "./content.json";
import { C, CARD, FONT, a } from "./theme";

// YouTube cover (thumbnail) for long videos, 1280x720: company photo, name, price vs fair value.
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const content = contentJson as any;

const Cover = () => {
  const rows: string[][] = content.scenes?.verdict?.rows ?? [];
  const price = rows[0]?.[1] ?? "";
  const fv = rows[1]?.[1] ?? "";
  const up = content.numbers.upside_pct as number;
  const verdict = up >= 0 ? "BELOW FAIR VALUE?" : "ABOVE FAIR VALUE?";
  const photo = content.photos?.[0]?.file ?? `bg/${content.market}/scene1.jpg`;
  const name: string = content.company;
  return (
    <AbsoluteFill style={{ fontFamily: FONT, color: C.ink, background: C.bgBottom }}>
      <Img src={staticFile(photo)} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
      <div style={{ position: "absolute", top: 28, left: 48, display: "flex", alignItems: "center", gap: 14, padding: "6px 26px 6px 8px", borderRadius: 40, background: a(C.bgBottom, 0.92), fontSize: 26, fontWeight: 800, letterSpacing: 3 }}>
        <Img src={staticFile("logo_fairscope.png")} style={{ width: 54, height: 54 }} />
        STOCKS FAIRSCOPE
      </div>
      <div style={{ ...CARD, position: "absolute", left: 48, top: 122, maxWidth: 700, boxSizing: "border-box", padding: "26px 36px 30px" }}>
        <div style={{ fontSize: name.length > 30 ? 56 : name.length > 22 ? 64 : name.length > 14 ? 76 : 96, fontWeight: 900, lineHeight: 1.02, color: C.num }}>{name}</div>
        <div style={{ display: "inline-block", marginTop: 24, padding: "10px 30px", borderRadius: 50, fontSize: 32, fontWeight: 800, color: C.onAccent, background: `linear-gradient(90deg,${C.orange},${C.coral})` }}>
          {content.market === "india" ? "NSE" : "US"}: {content.symbol}
        </div>
        <div style={{ marginTop: 30, fontSize: 50, fontWeight: 900, lineHeight: 1.12 }}>FAIR VALUE &amp;<br /><span style={{ color: C.num2 }}>INTRINSIC VALUE</span><br />EXPLAINED</div>
      </div>
      <div style={{ position: "absolute", right: 48, top: 150, width: 400, padding: "30px 34px", borderRadius: 32, background: a(C.bgBottom, 0.92), border: `3px solid ${a(C.orange, 0.6)}` }}>
        <div style={{ fontSize: 28, fontWeight: 700, color: C.dim }}>Price</div>
        <div style={{ fontSize: 64, fontWeight: 900, color: C.num }}>{price}</div>
        <div style={{ fontSize: 28, fontWeight: 700, color: C.dim, marginTop: 10 }}>Fair value</div>
        <div style={{ fontSize: 64, fontWeight: 900, color: C.num2 }}>{fv}</div>
      </div>
      <div style={{ position: "absolute", right: 48, top: 520, width: 468, textAlign: "center", padding: "16px 0", borderRadius: 20, fontSize: 36, fontWeight: 900,
        color: C.onAccent, background: up >= 0 ? C.teal : C.coral, boxShadow: `0 10px 30px ${a(C.bgBottom, 0.6)}` }}>
        {verdict}
      </div>
    </AbsoluteFill>
  );
};

export const CoverComposition = () => <Still id="Cover" component={Cover} width={1280} height={720} />;
