import { AbsoluteFill, Img, Still, staticFile } from "remotion";
import { DIGITS } from "./Composition";
import contentJson from "./content.json";
import { C, FONT, a } from "./theme";

// YouTube cover for Shorts, 1080x1920: same look as the video, in the video's own language and digits.
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const content = contentJson as any;
const digits = DIGITS[content.digits];
const native = (s: string) => (digits ? s.replace(/[0-9]/g, (d) => digits[+d]) : s);

const Value: React.FC<{ row: string[]; color: string }> = ({ row, color }) => (
  <div style={{ flex: 1, padding: "34px 10px 30px", borderRadius: 40, background: a(C.bgBottom, 0.82), border: `4px solid ${a(color, 0.7)}` }}>
    <div style={{ fontSize: 46, fontWeight: 700 }}>{row[0]}</div>
    <div style={{ fontSize: Math.min(124, 620 / row[1].length), fontWeight: 900, lineHeight: 1.2, color }}>{native(row[1])}</div>
  </div>
);

const ShortCover = () => {
  const { title, verdict } = content.scenes;
  const up = content.numbers.upside_pct as number;
  const longest = Math.max(...`${title.name1} ${title.name2}`.split(" ").map((w: string) => w.length));
  const total = title.name1.length + title.name2.length;
  const size = Math.min(total > 30 ? 92 : total > 16 ? 136 : 190, 1500 / longest);
  return (
    <AbsoluteFill style={{ fontFamily: FONT, color: C.ink, background: C.bgBottom, textAlign: "center" }}>
      <Img src={staticFile(content.photos?.[0]?.file ?? `bg/${content.market}/scene1.jpg`)} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
      <AbsoluteFill style={{ background: `linear-gradient(180deg,${a(C.bgBottom, 0.8)} 0%,${a(C.paper, 0.62)} 50%,${a(C.bgBottom, 0.9)} 100%)` }} />
      {/* everything important stays between 250 and 1600px: YouTube crops the ends and puts the view count at the bottom */}
      <AbsoluteFill style={{ top: 250, height: 1300, padding: "0 56px", justifyContent: "space-evenly", alignItems: "center" }}>
        <div>
          <div style={{ fontSize: size, fontWeight: 900, lineHeight: 1.06, textShadow: `0 8px 30px ${a(C.bgBottom, 0.9)}` }}>{title.name1} {title.name2}</div>
          <div style={{ display: "inline-block", marginTop: 30, padding: "10px 40px", borderRadius: 60, fontSize: 48, fontWeight: 800, color: C.onAccent, background: `linear-gradient(90deg,${C.orange},${C.coral})` }}>
            {content.market === "india" ? "NSE" : "US"}: {content.symbol}
          </div>
        </div>
        <div style={{ padding: "34px 40px", width: "100%", borderRadius: 44, fontSize: 104, fontWeight: 900, lineHeight: 1.16, color: C.onAccent, background: up >= 0 ? C.teal : C.coral, boxShadow: `0 20px 60px ${a(C.bgBottom, 0.7)}`, textWrap: "balance" }}>
          {native(title.pill)}
        </div>
        <div style={{ display: "flex", gap: 32, width: "100%" }}>
          <Value row={verdict.rows[0]} color={C.num} />
          <Value row={verdict.rows[1]} color={C.num2} />
        </div>
      </AbsoluteFill>
      <div style={{ position: "absolute", bottom: 230, width: "100%", display: "flex", justifyContent: "center", alignItems: "center", gap: 16, fontSize: 38, fontWeight: 800, letterSpacing: 4 }}>
        <Img src={staticFile("logo_fairscope.png")} style={{ width: 64, height: 64, borderRadius: 16 }} />
        STOCKS FAIRSCOPE
      </div>
    </AbsoluteFill>
  );
};

export const ShortCoverComposition = () => <Still id="ShortCover" component={ShortCover} width={1080} height={1920} />;
