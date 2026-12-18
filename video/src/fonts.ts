import { cancelRender, continueRender, delayRender, staticFile } from "remotion";

// Fonts ship in public/fonts (same files @remotion/google-fonts used) so renders never fetch
// fonts.gstatic.com: sandboxes behind a TLS proxy (Claude cloud) can't reach it.
const LATIN = "U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD";
const GUJARATI = "U+0951-0952, U+0964-0965, U+0A80-0AFF, U+200C-200D, U+20B9, U+25CC, U+A830-A839";
const DEVANAGARI = "U+0900-097F, U+1CD0-1CF4, U+1CF7-1CF9, U+200C-200D, U+20A8, U+20B9, U+20F0, U+25CC, U+A830-A839, U+A8E0-A8FF, U+11B00-11B0A";

const FACES: [family: string, file: string, weight: string, unicodeRange: string][] = [
  ...["400", "600", "700", "800", "900"].map((w): [string, string, string, string] => ["Poppins", `poppins-${w}.woff2`, w, LATIN]),
  ["Noto Sans Gujarati", "noto-gujarati.woff2", "100 900", GUJARATI],
  ["Noto Sans Gujarati", "noto-gujarati-latin.woff2", "100 900", LATIN],
  ["Noto Sans Devanagari", "noto-devanagari.woff2", "100 900", DEVANAGARI],
  ["Noto Sans Devanagari", "noto-devanagari-latin.woff2", "100 900", LATIN],
];

const handle = delayRender("Loading bundled fonts");
export const fontsReady = Promise.all(
  FACES.map(([family, file, weight, unicodeRange]) => {
    const face = new FontFace(family, `url('${staticFile(`fonts/${file}`)}') format('woff2')`, { weight, unicodeRange });
    document.fonts.add(face);
    return face.load();
  }),
).then(
  () => continueRender(handle),
  (e) => cancelRender(e instanceof Error ? e : new Error(String(e))),
);
