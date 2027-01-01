// Words, colours and movement for each band. Keep project claims in step with the portfolio's data/projects.ts.
import * as THREE from "three";

type Box = [x: number, y: number, width: number, height: number];
type Signals = typeof import("@portfolio/app/world/signals").signals;
export interface Band {
  ground: string; title: string; body: string; note?: string; action?: string;
  /** Edge where the line comes in. The model stands on that side. */
  side: "left" | "right";
  height: number; tall: number; seconds: number;
  model?: string; turn?: number; box: Box; boxTall: Box;
  text: [x: number, y: number, width: number]; textTall: [x: number, y: number, width: number];
  titleSize?: number; titleTall?: number;
  setup?(model: THREE.Group): void;
  play?(t: number, signals: Signals, model: THREE.Group): void;
  time?(t: number): number;
  after?(t: number, model: THREE.Group): void;
}
const smooth = THREE.MathUtils.smoothstep;
const right = { side: "right" as const, height: 540, tall: 920, box: [545, 60, 330, 350] as Box, boxTall: [60, 36, 450, 350] as Box, text: [70, 40, 440] as [number, number, number], textTall: [50, 400, 480] as [number, number, number] };
const left = { side: "left" as const, height: 540, tall: 920, box: [125, 60, 330, 350] as Box, boxTall: [125, 36, 450, 350] as Box, text: [510, 40, 390] as [number, number, number], textTall: [108, 400, 480] as [number, number, number] };

export const BANDS: Record<string, Band> = {
  hero: {
    ...left, ground: "#ffc629", height: 690, tall: 660, seconds: 0,
    title: "I build backends\nand AI software.",
    body: "Computer science student at Amrita Vishwa Vidyapeetham. My team once built a robot that follows a line. Follow it to see my work.",
    text: [70, 418, 770], textTall: [40, 280, 500], titleSize: 74, titleTall: 50,
  },
  "orbit-edge-x": {
    ...right, ground: "#97dcc4", model: "orbit-edge-x", turn: -.42, seconds: 7, tall: 950,
    title: "Orbit-Edge X",
    body: "Laptops watch camera feeds and share short text records instead of video. When someone leaves one camera and never reaches the next, it says where to look.",
    note: "Team of four. I built the coordinator, arrival monitoring and the React dashboard.",
    action: "View code",
    // Someone stops on the stairs, the alarm runs, then they arrive.
    play(t, signals) {
      signals.arrival.walker = t < 2.2 ? .5 * smooth(t, .3, 2.2) : .5 + .5 * smooth(t, 4.2, 5.9);
      signals.arrival.alarm = t > 2.7 && t < 4.3;
    },
    after(t, model) { model.children.at(-1)!.scale.setScalar(Math.max(.001, smooth(t, 0, .3) * (1 - smooth(t, 6.6, 6.95)))); },
  },
  "nyc-taxi-insight-agent": {
    ...left, ground: "#8dbbff", model: "nyc-taxi-insight-agent", turn: .4, seconds: 9, tall: 965,
    title: "NYC Taxi Insight Agent", titleSize: 50,
    body: "Ask about New York taxi trips in plain English. An agent picks SQL, zone lookup, statistics or document search to answer.",
    note: "Team of four. I built the agent, its API and the guard that limits SQL to read queries.",
    action: "View code",
    time: t => t / 9 / .055,
    // The first query may pass. The second is refused and backs out.
    after(t, model) {
      const query = model.children.at(-1)!, post = model.children.at(-2)!, arm = post.children[2], lamp = (post.children[1] as THREE.Mesh).material as THREE.MeshLambertMaterial;
      const pass = t < 4.5, stop = -.75, out = -7.4;
      const x = pass ? (t < 1.9 ? out + (stop - out) * (1 - (1 - Math.min(1, t / 1.3)) ** 2) : stop + (t - 1.9) ** 2 * 3)
        : t < 7.6 ? out + (stop - out) * (1 - (1 - THREE.MathUtils.clamp((t - 4.5) / 1.3, 0, 1)) ** 2) : stop + (out - stop) * smooth(t, 7.6, 8.9);
      query.position.set(x, .16, 3.55);
      query.scale.setScalar(Math.max(.001, smooth(x, -7, -6) * (1 - smooth(x, 5.6, 6.4))));
      arm.rotation.x = 1.35 * smooth(t, 1.3, 1.8) * (1 - smooth(t, 3.6, 4.2));
      const refused = t > 5.8 && t < 8.2;
      arm.rotation.z = refused && t < 6.4 ? Math.sin(t * 45) * .07 : 0;
      lamp.color.set(refused ? "#ff4433" : "#39d47a");
      lamp.emissive.set(refused ? "#e02a1a" : "#1fb45c");
    },
  },
  sciverify: {
    ...right, ground: "#f5a9c9", model: "sciverify", seconds: 6, height: 500, tall: 950, box: [525, 40, 370, 330],
    setup(model) { model.rotation.y = 0; },
    title: "SciVerify",
    body: "Enter a biomedical claim and see whether the evidence supports it, contradicts it or is not enough to say.",
    note: "Team of four. I built most of the React interface and the interactive evidence graph.",
    action: "View code",
    play(t, signals) {
      const [supports, contradicts] = t < 1.2 ? [1, 1] : t < 2.7 ? [3, 1] : t < 4.2 ? [3, 3] : t < 5.5 ? [1, 3] : [1, 1];
      Object.assign(signals.scale, { supports, contradicts });
    },
  },
  globeradio: {
    ...left, ground: "#b7a5ff", model: "globeradio", seconds: 7.25, height: 500, tall: 860, box: [112, 44, 270, 320], boxTall: [150, 36, 350, 340],
    title: "GlobeRadio",
    body: "Spin a globe, pick a country and listen to its live radio stations.",
    note: "Team project. I built the listening-session database model, its API and the tracking in the player.",
    action: "View code",
    play(t, signals) { signals.radio.on = true; signals.radio.city = [0, 1, 3][Math.min(2, Math.floor(t / 7.25 * 3))]; },
    time: t => t / 7.25 * 4 / .55,
  },
  more: {
    ...right, ground: "#ff9d73", model: "more", turn: -.3, seconds: 3.15,
    title: "More projects", titleSize: 56,
    body: "A Light Up puzzle game in Java, a chatbot for long PDFs, a sign reader, an address checker and the robot on this page.",
    note: "Course work, experiments and team builds.",
    action: "See all repositories",
    time: t => t / 3.15 * Math.PI,
    after(t, model) { model.children[3].position.y = .06 + Math.abs(Math.sin(t / 3.15 * Math.PI * 2)) * .28; },
  },
  about: {
    ...right, ground: "#8ed7ec", model: "about", turn: -.25, seconds: 3.95, height: 500, tall: 860,
    box: [555, 50, 310, 320],
    title: "Studying at Amrita", titleSize: 56,
    body: "B.Tech in Computer Science and Engineering, 2024 to 2028. Top 500 in the Amazon ML Challenge 2026.",
    action: "Connect on LinkedIn",
    time: t => t / 3.95 * 2 * Math.PI / 1.6,
  },
  contact: {
    ...left, ground: "#ffc629", model: "contact", turn: -.1, seconds: 4, height: 440, tall: 660,
    box: [735, 60, 190, 330], boxTall: [385, 300, 190, 290],
    text: [140, 44, 560], textTall: [108, 36, 490],
    title: "Tell me what you’re building", titleSize: 58,
    body: "I’m open to work on AI agents, backends and open-source tools.",
    action: "Send me an email",
    play(t, signals) { signals.mail = t > .6 && t < 3; },
  },
};
