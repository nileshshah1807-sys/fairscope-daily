import "./fonts";
import content from "./content.json";

// Poppins for Latin letters and digits; Gujarati / Hindi glyphs fall through to Noto Sans.
export const FONT = `Poppins, "Noto Sans Gujarati", "Noto Sans Devanagari", sans-serif`;

/** "#RRGGBB" + alpha -> rgba() */
export const a = (hex: string, alpha: number) =>
  `rgba(${parseInt(hex.slice(1, 3), 16)},${parseInt(hex.slice(3, 5), 16)},${parseInt(hex.slice(5, 7), 16)},${alpha})`;

// Colour roles keep their old names: teal = positive/2nd accent, orange = main accent, coral = negative/3rd, yellow = 4th.
const THEMES = {
  sunny: { // Sunny & fresh
    bgTop: "#FFFFFF", paper: "#FFF8EF", bgBottom: "#FFEBD2",
    teal: "#00B4A6", tealLight: "#2DD4BF", orange: "#FF7A00", coral: "#FF4D6D", coralLight: "#FF7A93", yellow: "#FFC300",
    ink: "#1B1F3B", num: "#F25C05", num2: "#009C90",
    card: "rgba(255,255,255,.88)", note: "linear-gradient(135deg,#FFE3B8,#FFD3DC)", blob: 0.22, veil: 0.8,
  },
  neon: { // Neon pop on dark
    bgTop: "#1A0B2E", paper: "#0D0B1F", bgBottom: "#05050F",
    teal: "#00E5FF", tealLight: "#7CF4FF", orange: "#FF2E97", coral: "#B14DFF", coralLight: "#D49BFF", yellow: "#C6FF00",
    ink: "#F5F7FF", num: "#FF4FAE", num2: "#22EBFF",
    card: "rgba(13,11,31,.55)", note: "linear-gradient(135deg,rgba(255,46,151,.28),rgba(0,229,255,.22))", blob: 0.35, veil: 0.7,
  },
  vibrant: { // Rich & vibrant gradient
    bgTop: "#C2185B", paper: "#6A11CB", bgBottom: "#2A0B5E",
    teal: "#00F5D4", tealLight: "#8DFCEB", orange: "#FFB300", coral: "#FF5C8A", coralLight: "#FF9BB5", yellow: "#FFE66D",
    ink: "#FFE066", num: "#FF8A3D", num2: "#3DFFE0", onAccent: "#2A0B5E", capText: "#FFE066", capHigh: "#3DFFE0",
    card: "rgba(42,11,94,.42)", note: "linear-gradient(135deg,rgba(255,179,0,.35),rgba(255,92,138,.35))", blob: 0.4, veil: 0.66,
  },
  liberty: { // US videos: navy + red + sky blue, gold text (no white text)
    bgTop: "#0B3D91", paper: "#0A1F4D", bgBottom: "#050D24",
    teal: "#4CC9F0", tealLight: "#A0E7FF", orange: "#FF4D6D", coral: "#F72585", coralLight: "#FF8FB8", yellow: "#FFD166",
    ink: "#FFD166", num: "#FF6B81", num2: "#4CE0FF", onAccent: "#050D24", capText: "#FFD166", capHigh: "#4CE0FF",
    card: "rgba(5,13,36,.48)", note: "linear-gradient(135deg,rgba(76,201,240,.30),rgba(247,37,133,.30))", blob: 0.38, veil: 0.66,
  },
  money: { // Green & money
    bgTop: "#FFFFFF", paper: "#F1FBF4", bgBottom: "#DDF3E4",
    teal: "#00A651", tealLight: "#4CD787", orange: "#C99A06", coral: "#E5484D", coralLight: "#F28A8D", yellow: "#F5C518",
    ink: "#0B2E1F", num: "#A87F00", num2: "#008F45",
    card: "rgba(255,255,255,.92)", note: "linear-gradient(135deg,#FFF1C2,#D7F5E1)", blob: 0.2, veil: 0.8,
  },
  sky: { // Morning sky: light blue, navy text, orange (no white text)
    bgTop: "#F4FAFF", paper: "#E2F0FF", bgBottom: "#BBD9FF",
    teal: "#12A876", tealLight: "#5FD3AB", orange: "#FF7A1A", coral: "#F4637A", coralLight: "#F9A3B1", yellow: "#FFB800",
    tealText: "#08714E", orangeText: "#B84A00", coralText: "#B81D3C", // darker, to read on the light background
    ink: "#0B1F4B", num: "#1D4ED8", num2: "#08714E", onAccent: "#0B1F4B", capText: "#0B1F4B", capHigh: "#1D4ED8",
    card: "rgba(240,248,255,.90)", note: "linear-gradient(135deg,#FFE0B8,#C9E4FF)", blob: 0.2, veil: 0, // photos stay clear; text sits on cards
  },
};

export type ThemeName = keyof typeof THEMES;
const chosen = (content as { theme?: string }).theme;
export const THEME_NAME: ThemeName = chosen && chosen in THEMES ? (chosen as ThemeName) : "sunny";
const T = THEMES[THEME_NAME];

export const C = { onAccent: "#FFFFFF", capText: "#FFFFFF", capHigh: T.orange, tealText: T.teal, orangeText: T.orange, coralText: T.coral, ...T, dim: a(T.ink, 0.72), line: a(T.ink, 0.14) };
export const CARD: React.CSSProperties = {
  background: T.card,
  border: `2px solid ${a(T.orange, 0.3)}`,
  borderRadius: 36,
  boxShadow: `0 24px 60px ${a(T.orange, 0.18)}`,
  backdropFilter: "blur(18px)", // keeps card text readable over busy background photos
};
