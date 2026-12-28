<p align="center">
  <img src="./assets/hero-name.svg" alt="Sri Sai Sujith Yalahmanchi · Full-stack developer, AI engineer and agent builder" width="100%">
</p>

<p align="center">
  <a href="https://github.com/ysujith728"><img src="./assets/github.svg" width="27%" alt="GitHub · ysujith728"></a>
  <a href="https://www.linkedin.com/in/sri-sai-sujith-yalahmanchi-3bb826217"><img src="./assets/linkedin.svg" width="27%" alt="LinkedIn · Sri Sai Sujith Yalahmanchi"></a>
  <a href="mailto:yalahmanchi.sujith@gmail.com"><img src="./assets/email.svg" width="27%" alt="Email Sujith"></a>
</p>

<p align="center">
  <b>B.Tech in Computer Science and Engineering</b><br>
  Amrita Vishwa Vidyapeetham &nbsp; · &nbsp; Open to collaboration
</p>

I’m **Sri Sai Sujith Yalahmanchi**. I build AI agents, Java backends and interactive web apps. I’m especially interested in how software turns messy inputs into decisions you can check, whether those inputs are taxi records, text on a street sign or a stack of research papers.

<details>
<summary><samp>sujith@developer-core ~ $ whoami</samp></summary>

```console
$ focus
Autonomous agents, retrieval and distributed systems
$ building
Multi-tool workflows, high-throughput APIs and 3D web apps
$ cat philosophy.txt
Build something real. Understand the mechanics.
Measure the bottlenecks. Test the failure modes. Ship.
```

</details>


## Featured projects

### [NYC Taxi Insight Agent](https://github.com/ysujith728/nyc-taxi-insight-agent)

*Which pickup zone had the most trips, and what does its location code mean?*

I built an agent that can answer both halves of that question. It runs SQL over millions of trips in Parquet files, then searches the data dictionary for definitions. It keeps conversational state so you can ask a follow-up without repeating the filters.

`LangGraph` `DuckDB` `FAISS` `FastAPI` `Groq`

### [GlobeRadio](https://github.com/ysujith728/GlobeRadio)

Spin a 3D globe, pick a country and tune in to one of **30,000+ radio stations**. I connected the WebGL interface to a Node.js backend that stores favorites and listening history and supports two-factor authentication.

`TypeScript` `React` `Three.js` `Express` `Prisma` `SQLite`

### [LP-SLAM-TECC](https://github.com/ysujith728/LP-SLAM-TECC)

A sign can tell a robot what a room is for. I combined scene-text recognition with robotic mapping so the robot can read signs, correct OCR errors and attach searchable labels to locations.

`Python` `EasyOCR` `OpenCV` `FAISS` `Sentence Transformers`

### [SafeRoute-CDS](https://github.com/ysujith728/SafeRoute-CDS)

I built a clinical decision support prototype that checks individual claims against retrieved passages. It revises unsupported claims and uses a threshold calibrated with split conformal prediction to decide when to withhold an answer.

`LangGraph` `PyTorch` `QLoRA` `FAISS` `Streamlit`

### More work

- **[SciVerify](https://github.com/ysujith728/SciVerify)** retrieves biomedical evidence and classifies claims as supported, contradicted or lacking evidence.
- **[Groq Chatbot RAG](https://github.com/ysujith728/groq-chatbot-rag)** answers questions about **300+ page PDFs** using Flask, Sentence Transformers and FAISS.
- **[ZENTRA](https://github.com/ysujith728/ZENTRA)** compares flight and rail combinations by time and cost, maps routes with CartoDB and adds travel suggestions from Gemini.
- **[DSA Drone Delivery System](https://github.com/ysujith728/DSA-Drone-Delivery-System-main)** simulates fleet dispatch in Java with graph routing, priority queues and load balancing.

## How I test my agents

<p align="center">
  <img src="./assets/agent.svg" width="100%" alt="FastAPI passes the request to LangGraph. The agent selects a SQL or search tool, checks the evidence and can retry, answer or defer.">
</p>

**Did the tools run?** The [taxi agent evaluation](https://github.com/ysujith728/nyc-taxi-insight-agent#readme) recorded responses for **6 of 6** test cases. That tells me the workflow completed. Checking each answer against the underlying trip records is a separate test.

**Did the model see the right evidence?** On [SciVerify’s eight held-out claims](https://github.com/ysujith728/SciVerify#readme), the classifier got **8 of 8** right with reference evidence. The full pipeline got **3 of 8** right. The extractor often chose background sentences and missed the findings. That gave me a specific place to improve retrieval.

<details>
<summary><b>Inside the agent loop</b></summary>

- **Route.** FastAPI receives a request. LangGraph maintains conversation state while a ReAct loop selects SQL, a zone lookup or an external API.
- **Retrieve.** I split documents into passages, embed them with Hugging Face models and index them in FAISS. LangChain connects tools to Llama 3 on Groq.
- **Verify.** In SafeRoute-CDS, a verification step returns unsupported claims for correction. A separate gate can defer a request for review.

</details>


## 💻 Tech Stack

### ⌨️ Languages
<p align="center">
  <img src="https://skillicons.dev/icons?i=java,python,c,cpp,js,ts,haskell,matlab,bash,html,css&theme=dark&perline=6" height="87" alt="Languages" />
</p>
<p align="center">
  <code>Java</code> &bull;
  <code>Python</code> &bull;
  <code>C / C++</code> &bull;
  <code>TypeScript</code> &bull;
  <code>JavaScript</code> &bull;
  <code>SQL</code> &bull;
  <code>Haskell</code> &bull;
  <code>MATLAB</code> &bull;
  <code>Bash</code> &bull;
  <code>HTML5 / CSS3</code>
</p>

---

### 🎨 Frontend Frameworks & Libraries
<p align="center">
  <img src="https://skillicons.dev/icons?i=react,nextjs,ts,js,vite,tailwind,threejs,redux,html,css&theme=dark&perline=5" height="87" alt="Frontend Stack" />
</p>
<p align="center">
  <img src="https://raw.githubusercontent.com/ysujith728/ysujith728/main/assets/icons/framermotion.svg" width="40" height="40" alt="Framer Motion" title="Framer Motion" />
  <img src="https://raw.githubusercontent.com/ysujith728/ysujith728/main/assets/icons/shadcnui.svg" width="40" height="40" alt="shadcn/ui" title="shadcn/ui" />
</p>
<p align="center">
  <code>React 18/19</code> &bull;
  <code>Next.js</code> &bull;
  <code>TypeScript</code> &bull;
  <code>JavaScript</code> &bull;
  <code>Vite</code> &bull;
  <code>Tailwind CSS</code> &bull;
  <code>Three.js (3D WebGL)</code> &bull;
  <code>Redux</code> &bull;
  <code>Framer Motion</code> &bull;
  <code>shadcn/ui</code>
</p>

---

### ⚙️ Backend Frameworks & Architectures
<p align="center">
  <img src="https://skillicons.dev/icons?i=java,spring,fastapi,nodejs,express,prisma,hibernate,graphql&theme=dark&perline=8" height="40" alt="Backend Stack" />
  <img src="https://raw.githubusercontent.com/ysujith728/ysujith728/main/assets/icons/flask.svg" width="40" height="40" alt="Flask" title="Flask" />
</p>
<p align="center">
  <code>Spring Boot</code> &bull;
  <code>FastAPI</code> &bull;
  <code>Node.js</code> &bull;
  <code>Express.js</code> &bull;
  <code>Prisma ORM</code> &bull;
  <code>Hibernate / JPA</code> &bull;
  <code>GraphQL</code> &bull;
  <code>Flask</code> &bull;
  <code>RESTful APIs</code> &bull;
  <code>Uvicorn</code>
</p>

---

### 🗄️ Databases & Storage
<p align="center">
  <img src="https://skillicons.dev/icons?i=postgres,mysql,mongodb,sqlite,supabase,redis,dynamodb&theme=dark&perline=7" height="40" alt="Databases" />
  <img src="https://raw.githubusercontent.com/ysujith728/ysujith728/main/assets/icons/duckdb.svg" width="40" height="40" alt="DuckDB" title="DuckDB" />
  <img src="https://raw.githubusercontent.com/ysujith728/ysujith728/main/assets/icons/faiss.svg" width="40" height="40" alt="FAISS" title="FAISS" />
</p>
<p align="center">
  <code>PostgreSQL</code> &bull;
  <code>MySQL</code> &bull;
  <code>MongoDB</code> &bull;
  <code>SQLite</code> &bull;
  <code>Supabase</code> &bull;
  <code>Redis</code> &bull;
  <code>DynamoDB</code> &bull;
  <code>DuckDB (In-Memory OLAP)</code> &bull;
  <code>FAISS (Vector Index)</code>
</p>

---

### 🧠 AI, Agentic & Machine Learning Frameworks
<p align="center">
  <img src="https://skillicons.dev/icons?i=python,pytorch,sklearn,tensorflow,opencv&theme=dark&perline=5" height="40" alt="AI & ML Frameworks" />
</p>
<p align="center">
  <img src="https://raw.githubusercontent.com/ysujith728/ysujith728/main/assets/icons/langgraph.svg" width="40" height="40" alt="LangGraph" title="LangGraph" />
  <img src="https://raw.githubusercontent.com/ysujith728/ysujith728/main/assets/icons/langchain.svg" width="40" height="40" alt="LangChain" title="LangChain" />
  <img src="https://raw.githubusercontent.com/ysujith728/ysujith728/main/assets/icons/huggingface.svg" width="40" height="40" alt="Hugging Face" title="Hugging Face" />
  <img src="https://raw.githubusercontent.com/ysujith728/ysujith728/main/assets/icons/groq.svg" width="40" height="40" alt="Groq LPU" title="Groq" />
  <img src="https://raw.githubusercontent.com/ysujith728/ysujith728/main/assets/icons/faiss.svg" width="40" height="40" alt="FAISS" title="FAISS" />
</p>
<p align="center">
  <img src="https://raw.githubusercontent.com/ysujith728/ysujith728/main/assets/icons/duckdb.svg" width="40" height="40" alt="DuckDB" title="DuckDB" />
  <img src="https://raw.githubusercontent.com/ysujith728/ysujith728/main/assets/icons/pandas.svg" width="40" height="40" alt="Pandas" title="Pandas" />
  <img src="https://raw.githubusercontent.com/ysujith728/ysujith728/main/assets/icons/numpy.svg" width="40" height="40" alt="NumPy" title="NumPy" />
  <img src="https://raw.githubusercontent.com/ysujith728/ysujith728/main/assets/icons/streamlit.svg" width="40" height="40" alt="Streamlit" title="Streamlit" />
</p>
<p align="center">
  <code>LangGraph</code> &bull;
  <code>LangChain</code> &bull;
  <code>PyTorch</code> &bull;
  <code>Scikit-Learn</code> &bull;
  <code>TensorFlow</code> &bull;
  <code>OpenCV</code> &bull;
  <code>Hugging Face</code> &bull;
  <code>Groq LPU API</code> &bull;
  <code>Sentence Transformers</code> &bull;
  <code>Pandas</code> &bull;
  <code>NumPy</code> &bull;
  <code>Streamlit</code>
</p>
<p align="center">
  <code>Agentic RAG</code> &bull;
  <code>Cyclic Claim Correction</code> &bull;
  <code>Split Conformal Prediction</code> &bull;
  <code>QLoRA Fine-Tuning</code> &bull;
  <code>Dense Semantic Search</code> &bull;
  <code>EasyOCR</code> &bull;
  <code>Computer Vision</code>
</p>

---

### ☁️ DevOps, Cloud & Networking
<p align="center">
  <img src="https://skillicons.dev/icons?i=git,github,githubactions,docker,aws,linux,ubuntu,windows&theme=dark&perline=8" height="40" alt="DevOps, Cloud & OS" />
  <img src="https://raw.githubusercontent.com/ysujith728/ysujith728/main/assets/icons/vercel.svg" width="40" height="40" alt="Vercel" title="Vercel" />
  <img src="https://raw.githubusercontent.com/ysujith728/ysujith728/main/assets/icons/render.svg" width="40" height="40" alt="Render" title="Render" />
  <img src="https://raw.githubusercontent.com/ysujith728/ysujith728/main/assets/icons/wireshark.svg" width="40" height="40" alt="Wireshark" title="Wireshark" />
</p>
<p align="center">
  <code>Git</code> &bull;
  <code>GitHub</code> &bull;
  <code>GitHub Actions</code> &bull;
  <code>Docker</code> &bull;
  <code>AWS</code> &bull;
  <code>Vercel</code> &bull;
  <code>Render</code> &bull;
  <code>Linux</code> &bull;
  <code>Ubuntu</code> &bull;
  <code>Windows</code> &bull;
  <code>Wireshark</code> &bull;
  <code>TCP/IP Sockets</code>
</p>

---

### 🔌 Hardware, IDEs & AI-Native Tools
<p align="center">
  <img src="https://skillicons.dev/icons?i=arduino,figma,postman,vscode,idea,eclipse&theme=dark&perline=6" height="40" alt="Tools & Hardware" />
  <img src="https://raw.githubusercontent.com/ysujith728/ysujith728/main/assets/icons/cursor.svg" width="40" height="40" alt="Cursor" title="Cursor" />
</p>
<p align="center">
  <code>Arduino</code> &bull;
  <code>Figma</code> &bull;
  <code>Postman</code> &bull;
  <code>VS Code</code> &bull;
  <code>IntelliJ IDEA</code> &bull;
  <code>Eclipse</code> &bull;
  <code>Cursor</code> &bull;
  <code>Google Antigravity</code> &bull;
  <code>Model Context Protocol (MCP)</code>
</p>

<!-- ================================================================= -->
<!-- FEATURED PROJECTS                                                 -->
<!-- ================================================================= -->



## 📊 GitHub Analytics & Activity

<div align="center">

  <!-- 3D Isometric Commit City Contribution Skyline (auto-updated daily via GitHub Actions) -->
  <p align="center">
    <a href="https://github.com/ysujith728">
      <img
        src="./assets/contribution-animation.svg?v=2"
        alt="3D Isometric Commit City Contribution Skyline"
        width="100%"
      />
    </a>
  </p>

  <p align="center">
    <a href="https://github.com/ysujith728"><img src="https://github-profile-summary-cards.vercel.app/api/cards/profile-details?username=ysujith728&theme=tokyonight" alt="GitHub Profile Overview" width="66%" /></a>
    <a href="https://github.com/ysujith728"><img src="https://github-profile-summary-cards.vercel.app/api/cards/repos-per-language?username=ysujith728&theme=tokyonight" alt="Repositories per Language" width="32%" /></a>
  </p>
  <p align="center">
    <a href="https://github.com/ysujith728"><img src="https://streak-stats.demolab.com/?user=ysujith728&theme=tokyonight&hide_border=true&background=0d1117&ring=00f2fe&fire=4facfe&currStreakLabel=00f2fe" alt="GitHub Contribution Streak" width="495" /></a>
  </p>

</div>

<!-- ================================================================= -->
<!-- EDUCATION                                                         -->
<!-- ================================================================= -->

## 🎓 Education

<table width="100%">
<tr>
<td bgcolor="#090d16" style="border: 1px solid #1e293b; border-radius: 10px; padding: 18px 24px;">

### 🏛️ Amrita Vishwa Vidyapeetham
**Bachelor of Technology (B.Tech) — Computer Science & Engineering**
- **Core Coursework:** Data Structures & Algorithms, Object-Oriented Programming (Java), Operating Systems & Concurrency, Database Management Systems, Computer Networks, Natural Language Processing, Machine Learning, Systems Programming.
- **Academic Focus:** Scalable Distributed Backend Systems, Autonomous Agentic AI, Information Retrieval & SLAM.

</td>
</tr>
</table>

<!-- ================================================================= -->
<!-- DEVELOPER PHILOSOPHY                                              -->
<!-- ================================================================= -->

## 💡 Developer Philosophy

<table width="100%">
<tr>
<td bgcolor="#090d16" style="border: 1px solid #1e293b; border-radius: 10px; padding: 18px 24px;">

```bash
┌──(sujith㉿engineering-core)-[~/core]
└─$ cat philosophy.txt

[01] BUILD REAL THINGS
     Software is validated by execution, not by speculation. Write code that runs.

[02] UNDERSTAND THE MECHANICS
     Never be satisfied with high-level abstractions alone. Understand how the memory,
     the database engine, the network sockets, and the LLM inference loops function underneath.

[03] ARCHITECT FOR RESILIENCE
     Systems fail at the seams. Validate inputs, calibrate confidence gates, handle
     concurrency cleanly, and design modular state machines.

[04] CONTINUOUS ITERATION
     Build → Measure → Learn → Refactor → Ship.
```

</td>
</tr>
</table>

<!-- ================================================================= -->
<!-- CONNECT WITH ME                                                   -->
<!-- ================================================================= -->

## 📫 Connect With Me

<p align="center">
  Looking to collaborate on agentic AI systems, scalable backend architectures, or open-source software? Let's connect.
</p>

<p align="center">
  <a href="https://www.linkedin.com/in/sri-sai-sujith-yalahmanchi-3bb826217" target="_blank">
    <img height="24" src="https://img.shields.io/badge/LinkedIn-Sri%20Sai%20Sujith-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white" alt="LinkedIn" />
  </a>
  <a href="https://github.com/ysujith728" target="_blank">
    <img height="24" src="https://img.shields.io/badge/GitHub-ysujith728-181717?style=for-the-badge&logo=github&logoColor=white" alt="GitHub" />
  </a>
  <a href="mailto:yalahmanchi.sujith@gmail.com">
    <img height="24" src="https://img.shields.io/badge/Email-yalahmanchi.sujith%40gmail.com-EA4335?style=for-the-badge&logo=gmail&logoColor=white" alt="Email" />
  </a>
</p>

<!-- ================================================================= -->
<!-- FOOTER                                                            -->
<!-- ================================================================= -->

<div align="center">
  <hr style="border: 0; height: 1px; background: #1e293b;">
  <p align="center">
    <sub>⚡ <i>Engineered with curiosity, precision, and clean code &bull; <b>Sri Sai Sujith</b> &bull; Always building. Always learning.</i> ⚡</sub>
  </p>
</div>
