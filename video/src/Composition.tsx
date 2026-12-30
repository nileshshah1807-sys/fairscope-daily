import type React from "react";
import { useLayoutEffect, useRef } from "react";
import { Audio } from "@remotion/media";
import { AbsoluteFill, Composition, Img, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { SCENES, TOTAL_SECONDS } from "./generated";
import content from "./content.json";
import { ClosingScene, MethodsScene, RangeScene, ScenariosScene, SnapshotScene, TitleScene, VerdictScene } from "./scenes";
import { C, FONT, a } from "./theme";

const FPS = 30;

/** Slow drifting colour glows behind everything. */
const Background = () => {
  const frame = useCurrentFrame();
  const blob = (color: string, size: number, x: number, y: number, speed: number, opacity: number): React.CSSProperties => ({
    position: "absolute", width: size, height: size, borderRadius: "50%", background: color, filter: "blur(110px)", opacity,
    left: x + 110 * Math.sin(frame / (speed * 30)), top: y + 130 * Math.cos(frame / (speed * 34)),
  });
  return (
    <AbsoluteFill style={{ background: `radial-gradient(120% 80% at 50% 0%,${C.bgTop} 0%,${C.paper} 45%,${C.bgBottom} 100%)`, overflow: "hidden" }}>
      <div style={blob(C.coral, 700, -260, -160, 5, C.blob)} />
      <div style={blob(C.teal, 680, 640, 520, 6, C.blob)} />
      <div style={blob(C.yellow, 620, -220, 1350, 7, C.blob)} />
      <div style={blob(C.orange, 440, 760, 1500, 4, C.blob)} />
    </AbsoluteFill>
  );
};

/** Business photo behind a scene: slow zoom, under a theme-coloured veil so text stays readable. */
const ScenePhoto: React.FC<{ src: string; frames: number }> = ({ src, frames }) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ opacity: interpolate(frame, [0, 12, frames - 12, frames], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }), overflow: "hidden" }}>
      <Img src={staticFile(src)} style={{ width: "100%", height: "100%", objectFit: "cover", scale: interpolate(frame, [0, frames], [1.05, 1.18]) }} />
      <AbsoluteFill style={{ background: `linear-gradient(180deg,${a(C.bgTop, C.veil)} 0%,${a(C.paper, C.veil + 0.08)} 45%,${a(C.bgBottom, C.veil)} 100%)` }} />
    </AbsoluteFill>
  );
};

const Progress = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  return (
    <div style={{ position: "absolute", left: 90, right: 90, bottom: 70, height: 10, borderRadius: 10, background: a(C.bgTop, 0.75), overflow: "hidden" }}>
      <div style={{ height: "100%", background: `linear-gradient(90deg,${C.teal},${C.yellow},${C.orange},${C.coral})`, transformOrigin: "left", scale: `${frame / durationInFrames} 1` }} />
    </div>
  );
};

/** Fades and settles each scene in, and lifts it out at its end. */
const SceneShell: React.FC<{ seconds: number; children: React.ReactNode }> = ({ seconds, children }) => {
  const frame = useCurrentFrame();
  const end = seconds * FPS;
  return (
    <AbsoluteFill
      style={{
        opacity: interpolate(frame, [0, 12, end - 12, end], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
        scale: interpolate(frame, [0, 18], [1.04, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
        translate: interpolate(frame, [end - 12, end], ["0px 0px", "0px -40px"], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
      }}
    >
      {children}
    </AbsoluteFill>
  );
};

const SCENE_COMPONENTS = [TitleScene, SnapshotScene, MethodsScene, ScenariosScene, VerdictScene, RangeScene, ClosingScene];
const SCENE_NAMES = ["Title", "Snapshot", "Methods", "Scenarios", "Verdict", "Simulations", "Disclaimer"];
export const DIGITS: Record<string, string> = { gu: "૦૧૨૩૪૫૬૭૮૯", hi: "०१२३४५६७८९" };

/** Gujarati/Hindi video: rewrites every on-screen digit to the script's own digits, including counters and captions, whenever the text changes. */
const useNativeDigits = (digits?: string) => {
  const ref = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    const root = ref.current;
    if (!root || !digits) return;
    const fix = () => {
      const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
      while (w.nextNode()) {
        const n = w.currentNode;
        const v = n.nodeValue!.replace(/[0-9]/g, (d) => digits[+d]);
        if (v !== n.nodeValue) n.nodeValue = v;
      }
    };
    fix();
    const mo = new MutationObserver(fix);
    mo.observe(root, { subtree: true, childList: true, characterData: true });
    return () => mo.disconnect();
  }, [digits]);
  return ref;
};

export const DailyVideo: React.FC = () => {
  const { fps } = useVideoConfig();
  const digitsRef = useNativeDigits(DIGITS[content.digits]);
  return (
    <>
      <AbsoluteFill ref={digitsRef} style={{ fontFamily: FONT, color: C.ink, textAlign: "center" }}>
        <Background />
        {SCENES.map((scene, i) => (
          // runs 12 frames into the next scene so the next photo cross-fades over it
          <Sequence key={`bg${i}`} name={`${SCENE_NAMES[i]} photo`} from={Math.round(scene.start * fps)} durationInFrames={Math.round(scene.duration * fps) + 12}>
            <ScenePhoto src={(content as { photos?: { file: string }[] }).photos?.[i]?.file ?? `bg/${content.market}/scene${i + 1}.jpg`} frames={Math.round(scene.duration * fps) + 12} />
          </Sequence>
        ))}
        {/* brand badge under the scene cards (they end 470px up), above the Shorts/Reels title strip */}
        <div style={{ position: "absolute", bottom: 392, left: 0, right: 0, display: "flex", justifyContent: "center" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 14, padding: "10px 30px 10px 12px", borderRadius: 60, background: a(C.bgBottom, 0.92), border: `2px solid ${a(C.teal, 0.5)}`, boxShadow: `0 8px 28px ${a(C.bgBottom, 0.45)}`, fontWeight: 800, letterSpacing: 4, fontSize: 30, color: C.ink }}>
            <Img src={staticFile("logo_fairscope.png")} style={{ width: 52, height: 52, borderRadius: 14 }} />
            DR. NILESH SHAH • <span style={{ color: C.capHigh }}>STOCKS FAIRSCOPE</span>
          </div>
        </div>
        {SCENES.map((scene, i) => {
          const Scene = SCENE_COMPONENTS[i];
          return (
            <Sequence key={SCENE_NAMES[i]} name={SCENE_NAMES[i]} from={Math.round(scene.start * fps)} durationInFrames={Math.round(scene.duration * fps)}>
              <SceneShell seconds={scene.duration}>
                <Scene />
              </SceneShell>
            </Sequence>
          );
        })}
        <Progress />
        <Audio name="Voice + beat" src={staticFile("audio.wav")} />
      </AbsoluteFill>
    </>
  );
};

export const MyComposition = () => (
  <Composition
    id="Daily"
    component={DailyVideo}
    durationInFrames={Math.ceil(TOTAL_SECONDS * FPS)}
    fps={FPS}
    width={1080}
    height={1920}
  />
);
