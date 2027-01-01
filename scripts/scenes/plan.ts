// Sizes and words for each panel. Keep project claims in step with the portfolio's data/projects.ts.
export type Mode = "wide" | "narrow";
export const WIDTH = { wide: 1000, narrow: 640 };
interface Panel { id: string; seconds: number; still: number; stage: Record<Mode, number>; height: Record<Mode, number>; title?: string; body?: string; note?: string; action?: string; color?: string }
export const PANELS: Panel[] = [
  { id: "hero", seconds: 10, still: .62, stage: { wide: 470, narrow: 400 }, height: { wide: 640, narrow: 620 } },
  { id: "orbit-edge-x", seconds: 8, still: .62, stage: { wide: 430, narrow: 400 }, height: { wide: 660, narrow: 850 }, color: "#19d3b0", title: "Orbit-Edge X", body: "Laptops watch camera feeds and share short text records instead of video. Search asks every laptop at once and names the ones that did not answer.", note: "Team of four. I built the coordinator, search across laptops, arrival monitoring and the React dashboard.", action: "View code" },
  { id: "nyc-taxi-insight-agent", seconds: 9, still: .75, stage: { wide: 450, narrow: 420 }, height: { wide: 680, narrow: 890 }, color: "#ffd23f", title: "NYC Taxi Insight Agent", body: "Ask about New York taxi trips in plain English. An agent picks SQL, zone lookup, statistics or document search, and DuckDB reads the Parquet files directly.", note: "Team of four. I built the agent, its API and the guard that limits SQL to read queries.", action: "View code" },
  { id: "sciverify", seconds: 8, still: .3, stage: { wide: 450, narrow: 420 }, height: { wide: 660, narrow: 850 }, color: "#ff8a4c", title: "SciVerify", body: "Enter a biomedical claim and see whether the evidence supports it, contradicts it or is not enough to say.", note: "Team of four. I built most of the React interface and the interactive evidence graph.", action: "View code" },
  { id: "globeradio", seconds: 10, still: .06, stage: { wide: 480, narrow: 440 }, height: { wide: 690, narrow: 850 }, color: "#7f8cff", title: "GlobeRadio", body: "Spin a globe, pick a country and listen to its live radio stations.", note: "Team project. I built the listening-session database model, its API and the tracking in the player.", action: "View code" },
  { id: "tools", seconds: 6, still: .5, stage: { wide: 0, narrow: 0 }, height: { wide: 1060, narrow: 1900 } },
  { id: "contact", seconds: 7, still: .75, stage: { wide: 0, narrow: 0 }, height: { wide: 520, narrow: 940 }, color: "#ff5c8a", title: "Open a connection", body: "I’m in the B.Tech program in Computer Science and Engineering at Amrita Vishwa Vidyapeetham, 2024 to 2028. Top 500 in the Amazon ML Challenge 2026.", note: "Open to work on AI agents, backends and open-source tools.", action: "Email me" },
];
export const TOOLS: [string, [string, string][]][] = ([
  ["Languages", "Java-Dark:Java Python-Dark:Python C:C CPP:C++ TypeScript:TypeScript JavaScript:JavaScript Haskell-Dark:Haskell Matlab-Dark:MATLAB Bash-Dark:Bash HTML:HTML CSS:CSS"],
  ["Backend", "Spring-Dark:Spring_Boot FastAPI:FastAPI NodeJS-Dark:Node.js ExpressJS-Dark:Express flask:Flask Prisma:Prisma Hibernate-Dark:Hibernate GraphQL-Dark:GraphQL"],
  ["AI", "langgraph:LangGraph langchain:LangChain huggingface:Hugging_Face groq:Groq PyTorch-Dark:PyTorch TensorFlow-Dark:TensorFlow ScikitLearn-Dark:scikit-learn OpenCV-Dark:OpenCV pandas:Pandas numpy:NumPy streamlit:Streamlit"],
  ["Data", "PostgreSQL-Dark:PostgreSQL MySQL-Dark:MySQL MongoDB:MongoDB SQLite:SQLite Supabase-Dark:Supabase Redis-Dark:Redis DynamoDB-Dark:DynamoDB duckdb:DuckDB faiss:FAISS"],
  ["Frontend", "React-Dark:React NextJS-Dark:Next.js Vite-Dark:Vite TailwindCSS-Dark:Tailwind ThreeJS-Dark:Three.js Redux:Redux framermotion:Framer shadcnui:shadcn/ui"],
  ["Systems", "Git:Git Github-Dark:GitHub GithubActions-Dark:Actions Docker:Docker AWS-Dark:AWS vercel:Vercel render:Render Linux-Dark:Linux Ubuntu-Dark:Ubuntu Windows-Dark:Windows wireshark:Wireshark"],
  ["Workbench", "Arduino:Arduino Figma-Dark:Figma Postman:Postman VSCode-Dark:VS_Code Idea-Dark:IntelliJ Eclipse-Dark:Eclipse cursor:Cursor"],
] as [string, string][]).map(([name, list]) => [name, list.split(" ").map(s => s.replace("_", " ").split(":") as [string, string])]);
const STOPS = ["#6a4dff", "#2f9bff", "#16cfc0", "#9be04a", "#ffd23f", "#ff8243", "#ff3d77"].map(c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)));
export function spectrum(u: number) { const x = Math.max(0, Math.min(.9999, u)) * 6, i = Math.floor(x), k = x - i; return "#" + STOPS[i].map((v, c) => Math.round(v + (STOPS[i + 1][c] - v) * k).toString(16).padStart(2, "0")).join(""); }
