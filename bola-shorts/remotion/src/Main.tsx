import React from "react";
import {
  AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, delayRender, continueRender,
  interpolate, random, spring, staticFile, useCurrentFrame, useVideoConfig,
} from "remotion";

export type Word = { text: string; start: number; end: number; hl: boolean };
export type Chunk = { start: number; end: number; words: Word[] };
export type Media = {
  type: "photo" | "video"; src: string; focus?: [number, number]; zoom?: number;
  vstart?: number; credit?: string; label?: string;
};
export type Bg =
  | Media
  | { type: "panels"; layout: "diag" | "rows"; panels: Media[] };
export type Stat = { big: string; label?: string; tag?: string; pos?: "top" | "mid" | "low" };
export type Sticker = { text: string; color?: string; rot?: number; pos?: "tl" | "tr" | "c" };
export type SceneT = { start: number; end: number; bg: Bg; stat?: Stat; sticker?: Sticker; boom?: boolean };
export type Props = {
  durationSec: number; brand: string; voice: string; sfx: string; bgm?: string;
  scenes: SceneT[]; chunks: Chunk[];
};

const YELLOW = "#FFE600";
const FONT = "Anton, Impact, 'Arial Narrow', sans-serif";
const strokeText = (px: number): React.CSSProperties => ({
  WebkitTextStroke: `${px}px #000`, paintOrder: "stroke fill",
  textShadow: "0 10px 28px rgba(0,0,0,.55)",
});

/* ---------- media (cover penuh 9:16) ---------- */
const MediaView: React.FC<{ m: Media; scale: number; tx?: number; ty?: number }> = ({ m, scale, tx = 0, ty = 0 }) => {
  const [fx, fy] = m.focus ?? [0.5, 0.5];
  const style: React.CSSProperties = {
    position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover",
    objectPosition: `${fx * 100}% ${fy * 100}%`,
    transformOrigin: `${fx * 100}% ${fy * 100}%`,
    transform: `translate(${tx}px, ${ty}px) scale(${scale * (m.zoom ?? 1)})`,
    filter: "contrast(1.14) saturate(1.18) brightness(.92)",
  };
  return m.type === "video"
    ? <OffthreadVideo src={staticFile(m.src)} startFrom={Math.round((m.vstart ?? 0) * 30)} muted style={style} />
    : <Img src={staticFile(m.src)} style={style} />;
};

const Label: React.FC<{ text: string; style?: React.CSSProperties }> = ({ text, style }) => (
  <div style={{
    position: "absolute", fontFamily: FONT, fontSize: 76, color: "#fff", letterSpacing: 2,
    textTransform: "uppercase", ...strokeText(10), ...style,
  }}>{text}</div>
);

/* ---------- panel (split diagonal / baris) ---------- */
const Panels: React.FC<{ bg: Extract<Bg, { type: "panels" }>; f: number; scale: number; tx: number; ty: number }> =
  ({ bg, f, scale, tx, ty }) => {
    const { fps } = useVideoConfig();
    if (bg.layout === "diag") {
      const [a, b] = bg.panels;
      const x = 66 * spring({ frame: f, fps, config: { damping: 14, stiffness: 120 } });
      const lean = 14;
      return (
        <AbsoluteFill>
          <AbsoluteFill style={{ clipPath: `polygon(0 0, ${x}% 0, ${x - lean}% 100%, 0 100%)` }}>
            <MediaView m={a} scale={scale} tx={tx} ty={ty} />
          </AbsoluteFill>
          <AbsoluteFill style={{ clipPath: `polygon(${x + 0.4}% 0, 100% 0, 100% 100%, ${x - lean + 0.4}% 100%)` }}>
            <MediaView m={b} scale={scale * 1.02} tx={-tx} ty={-ty} />
          </AbsoluteFill>
          <svg viewBox="0 0 100 100" preserveAspectRatio="none" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
            <line x1={x} y1={0} x2={x - lean} y2={100} stroke={YELLOW} strokeWidth={9} vectorEffect="non-scaling-stroke" />
          </svg>
          {a.label && <Label text={a.label} style={{ left: 44, bottom: 640 }} />}
          {b.label && <Label text={b.label} style={{ right: 44, bottom: 640 }} />}
        </AbsoluteFill>
      );
    }
    const n = bg.panels.length, h = 1920 / n;
    return (
      <AbsoluteFill>
        {bg.panels.map((p, i) => {
          const dir = i % 2 === 0 ? -1 : 1;
          const e = spring({ frame: f - i * 4, fps, config: { damping: 15, stiffness: 130 } });
          return (
            <div key={i} style={{ position: "absolute", left: 0, width: 1080, top: i * h, height: h, overflow: "hidden",
              transform: `translateX(${dir * 1080 * (1 - e)}px)`, borderBottom: i < n - 1 ? `8px solid ${YELLOW}` : undefined }}>
              <div style={{ position: "absolute", inset: 0, top: -i * h, height: 1920 }} />
              <div style={{ position: "absolute", left: 0, top: 0, width: 1080, height: h }}>
                <MediaView m={p} scale={scale} tx={tx * dir} ty={ty} />
              </div>
              {p.label && <Label text={p.label} style={{ left: 44, top: 70, fontSize: 84 }} />}
            </div>
          );
        })}
      </AbsoluteFill>
    );
  };

/* ---------- stat overlay: angka counting-up di atas foto ---------- */
const StatView: React.FC<{ st: Stat; f: number }> = ({ st, f }) => {
  const { fps } = useVideoConfig();
  const pop = spring({ frame: f - 3, fps, config: { damping: 11, stiffness: 150, mass: 0.7 } });
  const count = Math.min(1, spring({ frame: f - 2, fps, config: { damping: 40, stiffness: 55 } }));
  const numeric = /^\d+$/.test(st.big);
  const shown = numeric ? String(Math.round(parseInt(st.big, 10) * count)) : st.big;
  const top = st.pos === "low" ? 660 : st.pos === "mid" ? 480 : 230;
  const slide = interpolate(spring({ frame: f - 1, fps, config: { damping: 16, stiffness: 150 } }), [0, 1], [-700, 0]);
  const size = shown.length > 4 ? 300 : shown.length > 2 ? 380 : 470;
  return (
    <div style={{ position: "absolute", top, left: 0, width: 1080, display: "flex", flexDirection: "column", alignItems: "center" }}>
      {st.tag && (
        <div style={{ transform: `translateX(${slide}px) skewX(-12deg)`, background: "#000", padding: "10px 34px", marginBottom: 6, borderLeft: `14px solid ${YELLOW}` }}>
          <span style={{ display: "inline-block", transform: "skewX(12deg)", fontFamily: FONT, fontSize: 54, color: YELLOW, textTransform: "uppercase", letterSpacing: 2 }}>{st.tag}</span>
        </div>
      )}
      <div style={{ fontFamily: FONT, fontSize: size, lineHeight: 1, color: YELLOW, transform: `scale(${0.4 + 0.6 * pop})`, opacity: Math.min(1, pop * 1.4), ...strokeText(16) }}>{shown}</div>
      {st.label && (
        <div style={{ transform: `translateX(${-slide}px) skewX(-12deg)`, background: "#fff", padding: "8px 30px", marginTop: 4 }}>
          <span style={{ display: "inline-block", transform: "skewX(12deg)", fontFamily: FONT, fontSize: 70, color: "#000", textTransform: "uppercase" }}>{st.label}</span>
        </div>
      )}
    </div>
  );
};

const StickerView: React.FC<{ s: Sticker; f: number }> = ({ s, f }) => {
  const { fps } = useVideoConfig();
  const p = spring({ frame: f - 10, fps, config: { damping: 7, stiffness: 190, mass: 0.6 } });
  const pos = s.pos ?? "tr";
  const where: React.CSSProperties = pos === "tl" ? { left: 50, top: 130 } : pos === "tr" ? { right: 50, top: 130 } : { left: 0, right: 0, margin: "0 auto", top: 700, width: "fit-content" };
  return (
    <div style={{ position: "absolute", ...where, transform: `scale(${p}) rotate(${(s.rot ?? -6)}deg)`, background: s.color ?? YELLOW, border: "8px solid #000",
      borderRadius: 26, padding: "10px 36px", boxShadow: "12px 12px 0 #000", fontFamily: FONT, fontSize: 92, color: "#000", textTransform: "uppercase", whiteSpace: "nowrap" }}>
      {s.text}
    </div>
  );
};

/* ---------- satu scene ---------- */
const SceneView: React.FC<{ s: SceneT; idx: number }> = ({ s, idx }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const dur = Math.max(1, Math.round((s.end - s.start) * fps));
  const punch = spring({ frame: f, fps, config: { damping: 9, stiffness: 190, mass: 0.55 } });
  const kb = interpolate(f, [0, dur], idx % 2 === 0 ? [1.04, 1.16] : [1.16, 1.04], { extrapolateRight: "clamp" });
  const scale = kb * (1 + 0.2 * (1 - punch));
  const amp = s.boom ? 16 * Math.max(0, 1 - f / 12) : 5 * Math.max(0, 1 - f / 6);
  const tx = (random(`x${idx}-${f}`) - 0.5) * 2 * amp, ty = (random(`y${idx}-${f}`) - 0.5) * 2 * amp;
  const flash = interpolate(f, [0, 7], [0.8, 0], { extrapolateRight: "clamp" });
  const wipeX = interpolate(f, [0, 10], [-140, 150], { extrapolateRight: "clamp" });
  const credits: string[] = [];
  const collect = (m: Media) => m.credit && credits.push(m.credit);
  if (s.bg.type === "panels") s.bg.panels.forEach(collect); else collect(s.bg);

  return (
    <AbsoluteFill style={{ background: "#000" }}>
      {s.bg.type === "panels"
        ? <Panels bg={s.bg} f={f} scale={scale} tx={tx} ty={ty} />
        : <MediaView m={s.bg} scale={scale} tx={tx} ty={ty} />}
      {/* gradasi + vignette */}
      <AbsoluteFill style={{ background: "linear-gradient(to top, rgba(0,0,0,.88) 0%, rgba(0,0,0,0) 46%), linear-gradient(to bottom, rgba(0,0,0,.6) 0%, rgba(0,0,0,0) 30%)" }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at center, rgba(0,0,0,0) 52%, rgba(0,0,0,.6) 100%)" }} />
      {s.stat && <StatView st={s.stat} f={f} />}
      {s.sticker && <StickerView s={s.sticker} f={f} />}
      {credits.length > 0 && (
        <div style={{ position: "absolute", left: 28, bottom: 26, fontFamily: "Arial, sans-serif", fontSize: 21, color: "rgba(255,255,255,.72)", textShadow: "0 1px 3px #000", maxWidth: 1000 }}>
          {credits.join("  •  ")}
        </div>
      )}
      {/* grain */}
      <AbsoluteFill style={{ backgroundImage: `url(${staticFile("grain.png")})`, backgroundSize: "512px 512px", backgroundPosition: `${(random(`gx${f}`)) * 512}px ${(random(`gy${f}`)) * 512}px`, opacity: 0.16, mixBlendMode: "overlay" }} />
      {/* transisi: flash + wipe kuning */}
      {idx > 0 && f < 11 && (
        <div style={{ position: "absolute", top: -100, bottom: -100, left: "15%", width: "70%", background: idx % 2 ? YELLOW : "#fff", transform: `translateX(${wipeX}%) skewX(-18deg)`, opacity: 0.95 }} />
      )}
      <AbsoluteFill style={{ background: "#fff", opacity: flash }} />
    </AbsoluteFill>
  );
};

/* ---------- subtitle kata-per-kata ---------- */
const Subs: React.FC<{ chunks: Chunk[] }> = ({ chunks }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  let idx = -1;
  for (let i = 0; i < chunks.length; i++) { if (chunks[i].start <= t + 0.02) idx = i; else break; }
  if (idx < 0) return null;
  const c = chunks[idx];
  const nextStart = chunks[idx + 1]?.start ?? Infinity;
  if (t > c.end + 0.35 && t < nextStart) return null;
  const spoken = c.words.filter((w) => w.start <= t + 0.02);
  const last = spoken.length - 1;
  return (
    <div style={{ position: "absolute", left: 40, right: 40, bottom: 400, display: "flex", flexWrap: "wrap", justifyContent: "center", gap: "0px 34px" }}>
      {spoken.map((w, i) => {
        const age = (t - w.start) * fps;
        const pop = i === last ? spring({ frame: age, fps, config: { damping: 8, stiffness: 260, mass: 0.5 } }) : 1;
        const sc = i === last ? 0.6 + 0.4 * pop + 0.05 * Math.sin(Math.min(1, age / 6) * Math.PI) : 1;
        return (
          <span key={i} style={{ fontFamily: FONT, fontSize: 118, lineHeight: 1.04, textTransform: "uppercase",
            color: w.hl ? YELLOW : "#fff", transform: `scale(${sc}) rotate(${i === last ? (1 - pop) * -4 : 0}deg)`, display: "inline-block", transformOrigin: "50% 80%", ...strokeText(13) }}>
            {w.text}
          </span>
        );
      })}
    </div>
  );
};

/* ---------- root ---------- */
export const Main: React.FC<Props> = (p) => {
  const f = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const [handle] = React.useState(() => delayRender("font"));
  React.useEffect(() => {
    const ff = new FontFace("Anton", `url(${staticFile("fonts/Anton-Regular.ttf")})`);
    ff.load().then(() => { document.fonts.add(ff); continueRender(handle); }).catch(() => continueRender(handle));
  }, [handle]);

  return (
    <AbsoluteFill style={{ background: "#000" }}>
      {p.scenes.map((s, i) => (
        <Sequence key={i} from={Math.round(s.start * fps)} durationInFrames={Math.max(1, Math.round((s.end - s.start) * fps)) + 1}>
          <SceneView s={s} idx={i} />
        </Sequence>
      ))}
      <Subs chunks={p.chunks} />
      {/* progress bar + brand */}
      <div style={{ position: "absolute", left: 0, top: 0, height: 10, width: `${(f / durationInFrames) * 100}%`, background: YELLOW }} />
      <div style={{ position: "absolute", left: 36, top: 52, background: "rgba(0,0,0,.6)", padding: "6px 22px", borderRadius: 22, fontFamily: FONT, fontSize: 38, color: YELLOW, letterSpacing: 1 }}>{p.brand}</div>
      <Audio src={staticFile(p.voice)} />
      <Audio src={staticFile(p.sfx)} volume={0.6} />
      {p.bgm && <Audio src={staticFile(p.bgm)} volume={0.16} loop />}
    </AbsoluteFill>
  );
};
