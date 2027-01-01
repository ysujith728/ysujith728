// The page as one map. Everything circles the sun in the first panel, so sizes here decide where orbits cross.
export const SUN = { wide: [500, 318], narrow: [320, 300] };
export const PANELS = [
  { id: "hero", kind: 0, wide: 700, narrow: 660 },
  { id: "orbit-edge-x", kind: 1, wide: 500, narrow: 900 },
  { id: "nyc-taxi-insight-agent", kind: 2, wide: 520, narrow: 990 },
  { id: "sciverify", kind: 3, wide: 500, narrow: 830 },
  { id: "globeradio", kind: 4, wide: 520, narrow: 890 },
  { id: "tools", kind: 6, wide: 1110, narrow: 1890 },
  { id: "star", wide: 900, narrow: 860 },
  { id: "contact", kind: 7, wide: 490, narrow: 850 },
];
export const top = (id, mode) => { let y = 0; for (const p of PANELS) { if (p.id === id) return y; y += p[mode]; } };
// Centre and radius of each body, inside its own panel.
export const BODIES = {
  hero: { wide: [[500, 318, 172]], narrow: [[320, 300, 150]] },
  "orbit-edge-x": { wide: [[730, 250, 112]], narrow: [[330, 215, 104]] },
  "nyc-taxi-insight-agent": { wide: [[170, 260, 236]], narrow: [[320, 232, 190]] },
  sciverify: { wide: [[158, 250, 100], [842, 250, 100]], narrow: [[170, 190, 92], [470, 190, 92]] },
  globeradio: { wide: [[500, 255, 178]], narrow: [[320, 240, 172]] },
  tools: { wide: [], narrow: [] },
  contact: { wide: [[735, 225, 62]], narrow: [[330, 220, 62]] },
};
const ACCENTS = { "orbit-edge-x": "#7fe6d3", "nyc-taxi-insight-agent": "#ffbd59", sciverify: "#ff9a5c", globeradio: "#8fc4ff", contact: "#ffd9a0" };
const view = "View code";
export const WORDS = {
  "orbit-edge-x": { accent: ACCENTS["orbit-edge-x"], title: "Orbit-Edge X", body: "Laptops watch camera feeds and share short text records instead of video. When someone leaves one camera and never reaches the next, it says where to look.", note: "Team of four. I built the coordinator, arrival monitoring and the React dashboard.", action: view, wide: [70, 84, 400], narrow: [56, 440, 528] },
  "nyc-taxi-insight-agent": { accent: ACCENTS["nyc-taxi-insight-agent"], title: "NYC Taxi\nInsight Agent", body: "Ask about New York taxi trips in plain English. An agent picks SQL, zone lookup, statistics or document search to answer.", note: "Team of four. I built the agent, its API and the guard that limits SQL to read queries.", action: view, wide: [520, 62, 410], narrow: [56, 462, 528] },
  sciverify: { accent: ACCENTS.sciverify, title: "SciVerify", center: true, body: "Enter a biomedical claim and see whether the evidence supports it, contradicts it or is not enough to say.", note: "Team of four. I built most of the React interface and the interactive evidence graph.", action: view, wide: [500, 92, 390], narrow: [320, 370, 528] },
  globeradio: { accent: ACCENTS.globeradio, title: "GlobeRadio", body: "Spin a globe, pick a country and listen to its live radio stations.", note: "Team project. I built the listening-session database model, its API and the tracking in the player.", action: view, wide: [60, 150, 225], split: [722, 150, 220], narrow: [56, 470, 528] },
  contact: { accent: ACCENTS.contact, title: "Send a signal", body: "I study Computer Science and Engineering at Amrita Vishwa Vidyapeetham, and placed in the top 500 of the Amazon ML Challenge 2026.", note: "Open to work on AI agents, backends and open-source tools.", action: "Email me", wide: [70, 84, 400], narrow: [56, 385, 528] },
};
export const TOOLS = [
  ["Languages", "Java-Dark:Java Python-Dark:Python C:C CPP:C++ TypeScript:TypeScript JavaScript:JavaScript Haskell-Dark:Haskell Matlab-Dark:MATLAB Bash-Dark:Bash HTML:HTML CSS:CSS"],
  ["Backend", "Spring-Dark:Spring FastAPI:FastAPI NodeJS-Dark:Node.js ExpressJS-Dark:Express flask:Flask Prisma:Prisma Hibernate-Dark:Hibernate GraphQL-Dark:GraphQL"],
  ["AI and machine learning", "langgraph:LangGraph langchain:LangChain huggingface:Hugging_Face groq:Groq PyTorch-Dark:PyTorch TensorFlow-Dark:TensorFlow ScikitLearn-Dark:scikit-learn OpenCV-Dark:OpenCV pandas:Pandas numpy:NumPy streamlit:Streamlit"],
  ["Data", "PostgreSQL-Dark:PostgreSQL MySQL-Dark:MySQL MongoDB:MongoDB SQLite:SQLite Supabase-Dark:Supabase Redis-Dark:Redis DynamoDB-Dark:DynamoDB duckdb:DuckDB faiss:FAISS"],
  ["Frontend", "React-Dark:React NextJS-Dark:Next.js Vite-Dark:Vite TailwindCSS-Dark:Tailwind ThreeJS-Dark:Three.js Redux:Redux framermotion:Framer shadcnui:shadcn/ui"],
  ["Cloud and systems", "Git:Git Github-Dark:GitHub GithubActions-Dark:Actions Docker:Docker AWS-Dark:AWS vercel:Vercel render:Render Linux-Dark:Linux Ubuntu-Dark:Ubuntu Windows-Dark:Windows wireshark:Wireshark"],
  ["Workbench", "Arduino:Arduino Figma-Dark:Figma Postman:Postman VSCode-Dark:VS_Code Idea-Dark:IntelliJ Eclipse-Dark:Eclipse cursor:Cursor"],
].map(([name, list]) => [name, list.split(" ").map(s => { const [icon, label] = s.split(":"); return { icon, label: label.replace("_", " ") }; })]);
export const toolRows = mode => TOOLS.flatMap(([name, items]) => { const per = mode === "wide" ? 11 : 6, rows = []; for (let i = 0; i < items.length; i += per) rows.push([i ? null : name, items.slice(i, i + per)]); return rows; });
// Orbit radii: one through each body, and one under each row of tools.
export function orbitRadii(mode) {
  const [sx, sy] = SUN[mode], out = [];
  for (const id of ["orbit-edge-x", "nyc-taxi-insight-agent", "sciverify", "globeradio", "contact"]) { const [x, y] = BODIES[id][mode][0]; out.push(Math.hypot(x - sx, y + top(id, mode) - sy)); }
  return out;
}
export function toolArcs(mode) { // a new group needs room for its name
  let y = top("tools", mode) - SUN[mode][1] + (mode === "wide" ? 105 : 82);
  return toolRows(mode).map(([name]) => y += mode === "wide" ? 131 : name ? 148 : 98);
}
