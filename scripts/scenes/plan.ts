// The page as one map, in page units. One tube runs through every panel, so each leaves where the next begins.
// Keep project claims in step with the portfolio's data/projects.ts.
export type Mode = "wide" | "narrow";
export const WIDTH = { wide: 1000, narrow: 640 }, EDGE = { wide: 70, narrow: 46 }, LOOP = 8, GAP = 320, FPS = 15;
export interface Panel { id: string; wide: number; narrow: number; still: number | Record<Mode, number>; hue: [number, number]; title?: string; body?: string; note?: string; action?: string; words: { wide: number; narrow: number } }
export const PANELS: Panel[] = [
  { id: "hero", wide: 700, narrow: 660, still: .3, hue: [0, 1], words: { wide: 466, narrow: 318 } },
  { id: "globeradio", wide: 690, narrow: 850, still: .2, hue: [1, .84], words: { wide: 444, narrow: 430 }, title: "GlobeRadio", body: "Spin a globe, pick a country and listen to its live radio stations.", note: "Team project. I built the secure sign-in, with salted PBKDF2 password hashing, HttpOnly session cookies and TOTP two-factor codes, plus the listening-session database and its API.", action: "View code" },
  { id: "nyc-taxi-insight-agent", wide: 680, narrow: 930, still: .45, hue: [.84, .64], words: { wide: 412, narrow: 440 }, title: "NYC Taxi Insight Agent", body: "Ask about New York taxi trips in plain English. An agent picks SQL, zone lookup, statistics or document search to answer.", note: "Team of four. I built the agent, its API and the guard that limits SQL to read queries.", action: "View code" },
  { id: "medix-ai", wide: 650, narrow: 880, still: .3, hue: [.64, .42], words: { wide: 382, narrow: 392 }, title: "Medix AI", body: "A learning platform for medical students with AI explanations, adaptive quizzes and a 3D anatomy viewer.", note: "Team project in a private repository. I worked across the React app and the Express API, including caching and the dashboard endpoint.", action: "Ask for a walkthrough" },
  { id: "orbit-edge-x", wide: 640, narrow: 850, still: .62, hue: [.42, .2], words: { wide: 372, narrow: 372 }, title: "Orbit-Edge X", body: "Laptops watch camera feeds and share short text records instead of video. When someone leaves one camera and never reaches the next, it says where to look.", note: "Team of four. I built the coordinator, arrival monitoring and the React dashboard.", action: "View code" },
  { id: "tools", wide: 1130, narrow: 2080, still: .5, hue: [.2, .1], words: { wide: 0, narrow: 0 } },
  { id: "year", wide: 690, narrow: 640, still: 0, hue: [.1, .03], words: { wide: 0, narrow: 0 } },
  { id: "contact", wide: 600, narrow: 1010, still: .72, hue: [.03, 0], words: { wide: 92, narrow: 86 }, title: "Open a connection", body: "I’m studying Computer Science and Engineering at Amrita Vishwa Vidyapeetham, 2024 to 2028, with a CGPA of 9.23 out of 10. Top 500 in the Amazon ML Challenge 2026.", note: "Open to backend, full-stack and AI work.", action: "Email me" },
];
export const top = (id: string, mode: Mode) => { let y = 0; for (const p of PANELS) { if (p.id === id) return y; y += p[mode]; } return y; };
export const TOOLS: [string, [string, string][]][] = ([
  ["Languages", "Java-Dark:Java Python-Dark:Python C:C CPP:C++ TypeScript:TypeScript JavaScript:JavaScript Haskell-Dark:Haskell Matlab-Dark:MATLAB Bash-Dark:Bash HTML:HTML CSS:CSS"],
  ["Backend", "Spring-Dark:Spring_Boot FastAPI:FastAPI NodeJS-Dark:Node.js ExpressJS-Dark:Express flask:Flask Prisma:Prisma Hibernate-Dark:Hibernate GraphQL-Dark:GraphQL"],
  ["AI", "langgraph:LangGraph langchain:LangChain huggingface:Hugging_Face groq:Groq PyTorch-Dark:PyTorch TensorFlow-Dark:TensorFlow ScikitLearn-Dark:scikit-learn OpenCV-Dark:OpenCV pandas:Pandas numpy:NumPy streamlit:Streamlit"],
  ["Data", "PostgreSQL-Dark:PostgreSQL MySQL-Dark:MySQL MongoDB:MongoDB SQLite:SQLite Supabase-Dark:Supabase Redis-Dark:Redis DynamoDB-Dark:DynamoDB duckdb:DuckDB faiss:FAISS"],
  ["Frontend", "React-Dark:React NextJS-Dark:Next.js Vite-Dark:Vite TailwindCSS-Dark:Tailwind ThreeJS-Dark:Three.js Redux:Redux framermotion:Framer shadcnui:shadcn/ui"],
  ["Systems", "Git:Git Github-Dark:GitHub GithubActions-Dark:Actions Docker:Docker AWS-Dark:AWS vercel:Vercel render:Render Linux-Dark:Linux Ubuntu-Dark:Ubuntu Windows-Dark:Windows wireshark:Wireshark"],
  ["Workbench", "Arduino:Arduino Figma-Dark:Figma Postman:Postman VSCode-Dark:VS_Code Idea-Dark:IntelliJ Eclipse-Dark:Eclipse cursor:Cursor"],
] as [string, string][]).map(([name, list]) => [name, list.split(" ").map(s => s.replace("_", " ").split(":") as [string, string])]);
const STOPS = ["#7a4dff", "#2f8fff", "#12cfc4", "#8ee04a", "#ffd23f", "#ff8243", "#ff3d77"].map(c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)));
export function spectrum(u: number) { const x = Math.max(0, Math.min(.9999, u)) * 6, i = Math.floor(x), k = x - i; return "#" + STOPS[i].map((v, c) => Math.round(v + (STOPS[i + 1][c] - v) * k).toString(16).padStart(2, "0")).join(""); }
