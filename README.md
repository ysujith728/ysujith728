<p align="center">
  <img src="./assets/hero-name.svg" alt="Sri Sai Sujith Yalahmanchi · Full-stack developer, AI engineer and agent builder" width="100%">
</p>

<p align="center">
  <a href="https://github.com/ysujith728"><img src="./assets/github.svg" width="22%" alt="GitHub · ysujith728"></a> &nbsp;
  <a href="https://www.linkedin.com/in/sri-sai-sujith-yalahmanchi-3bb826217"><img src="./assets/linkedin.svg" width="22%" alt="LinkedIn · Sri Sai Sujith Yalahmanchi"></a> &nbsp;
  <a href="mailto:yalahmanchi.sujith@gmail.com"><img src="./assets/email.svg" width="22%" alt="Email Sujith"></a>
</p>

<p align="center">
  <b>B.Tech in Computer Science and Engineering</b><br>
  Amrita Vishwa Vidyapeetham
</p>

I’m **Sri Sai Sujith Yalahmanchi**. I build AI agents, Java backends and interactive web apps. My projects explore how software can make sense of messy data, from millions of taxi trips to a sign glimpsed by a moving robot.

<details>
<summary><samp>sujith@developer-core ~ $ whoami</samp></summary>

<img src="./assets/terminal.svg" width="100%" alt="Sri Sai Sujith Yalahmanchi · Building autonomous agents and full-stack applications">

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

### <img src="./assets/route.svg" width="28" align="absmiddle" alt=""> &nbsp;[NYC Taxi Insight Agent](https://github.com/ysujith728/nyc-taxi-insight-agent)

*Which pickup zone had the most trips, and what does its location code mean?*

I built an agent that can answer both halves of that question. It runs SQL over millions of trips in Parquet files, then searches the data dictionary for definitions. It keeps conversational state so you can ask a follow-up without repeating the filters.

`LangGraph` `DuckDB` `FAISS` `FastAPI` `Groq`

### <img src="./assets/globe.svg" width="28" align="absmiddle" alt=""> &nbsp;[GlobeRadio](https://github.com/ysujith728/GlobeRadio)

Spin a 3D globe, pick a country and tune in to one of **30,000+ radio stations**. I connected the WebGL interface to a Node.js backend that stores favorites and listening history and supports two-factor authentication.

`TypeScript` `React` `Three.js` `Express` `Prisma` `SQLite`

### <img src="./assets/scan.svg" width="28" align="absmiddle" alt=""> &nbsp;[LP-SLAM-TECC](https://github.com/ysujith728/LP-SLAM-TECC)

A sign can tell a robot what a room is for. I combined scene-text recognition with robotic mapping so the robot can read signs, correct OCR errors and attach searchable labels to locations.

`Python` `EasyOCR` `OpenCV` `FAISS` `Sentence Transformers`

### <img src="./assets/shield.svg" width="28" align="absmiddle" alt=""> &nbsp;[SafeRoute-CDS](https://github.com/ysujith728/SafeRoute-CDS)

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

## Technical toolkit

<p align="center">
  <b>Languages</b><br>
  <img src="https://skillicons.dev/icons?i=java,python,c,cpp,ts,js&amp;theme=dark" width="274" alt="Languages">
  <br><sub>Java · Python · C · C++ · TypeScript · JavaScript</sub>
</p>

<p align="center">
  <b>AI &amp; data</b><br>
  <img src="./assets/icons/langgraph.svg" width="40" alt="LangGraph">&nbsp;&nbsp;<img src="./assets/icons/langchain.svg" width="40" alt="LangChain">&nbsp;&nbsp;<img src="./assets/icons/huggingface.svg" width="40" alt="Hugging Face">&nbsp;&nbsp;<img src="./assets/icons/groq.svg" width="40" alt="Groq">&nbsp;&nbsp;<img src="./assets/icons/faiss.svg" width="40" alt="FAISS">&nbsp;&nbsp;<img src="./assets/icons/duckdb.svg" width="40" alt="DuckDB">
  <br><sub>LangGraph · LangChain · Hugging Face · Groq · FAISS · DuckDB</sub>
</p>

<p align="center">
  <b>Backend</b><br>
  <img src="https://skillicons.dev/icons?i=spring,fastapi,nodejs,express,hibernate,prisma&amp;theme=dark" width="274" alt="Backend">
  <br><sub>Spring Boot · FastAPI · Node.js · Express · Hibernate · Prisma</sub>
</p>

<p align="center">
  <b>Frontend</b><br>
  <img src="https://skillicons.dev/icons?i=react,nextjs,vite,tailwind,threejs,redux&amp;theme=dark" width="274" alt="Frontend">
  <br><sub>React · Next.js · Vite · Tailwind CSS · Three.js · Redux</sub>
</p>

<details>
<summary><b>More languages, infrastructure and tools</b></summary>

- **Languages and web** · SQL, Haskell, MATLAB, Bash, HTML5, CSS3, WebGL, Framer Motion, shadcn/ui
- **APIs and identity** · REST, GraphQL, JPA, Flask, Uvicorn, JWT, TOTP
- **Storage** · PostgreSQL, MySQL, MongoDB, SQLite, Supabase, Redis, DynamoDB, Parquet
- **Machine learning** · PyTorch, TensorFlow, scikit-learn, OpenCV, Pandas, NumPy, Streamlit, EasyOCR, QLoRA, Sentence Transformers
- **Cloud and systems** · Git, GitHub Actions, Docker, AWS, Vercel, Render, Linux, Ubuntu, Windows, Wireshark, TCP/IP
- **Developer tools** · Arduino, Figma, Postman, VS Code, IntelliJ IDEA, Eclipse, Cursor, Google Antigravity, Model Context Protocol (MCP)

</details>

## GitHub activity

<p align="center">
  <a href="https://github.com/ysujith728"><img src="./assets/contribution-animation.svg" width="100%" alt="Commit City · my GitHub contributions as an animated skyline"></a>
</p>

<p align="center">
  <a href="https://github.com/ysujith728"><img src="https://github-profile-summary-cards.vercel.app/api/cards/profile-details?username=ysujith728&amp;theme=tokyonight" width="100%" alt="GitHub activity and contribution history"></a>
</p>
<p align="center">
  <a href="https://github.com/ysujith728?tab=repositories"><img src="https://github-profile-summary-cards.vercel.app/api/cards/repos-per-language?username=ysujith728&amp;theme=tokyonight" width="40%" alt="Repositories by primary language"></a>
  <a href="https://github.com/ysujith728"><img src="https://streak-stats.demolab.com/?user=ysujith728&amp;theme=tokyonight&amp;hide_border=true&amp;background=1a1b27&amp;ring=6ef4e0&amp;fire=b59bff&amp;currStreakLabel=6ef4e0" width="58%" alt="Total contributions, current streak and longest streak"></a>
</p>

## Education and interests

I’m studying **Computer Science and Engineering at Amrita Vishwa Vidyapeetham**. My coursework spans algorithms, object-oriented programming in Java, operating systems, databases, networks, natural language processing and machine learning.

I like tracing what happens beneath an API call. That curiosity has taken me from POSIX threads and interprocess communication in C to network quality of service, Arduino robots and distributed systems.

<details>
<summary><b>How I work</b></summary>

1. Build one complete path from input to output.
2. Trace the request through memory, sockets, database queries and model inference.
3. Test what happens with invalid input, concurrent requests and missing evidence.
4. Measure, refactor and ship the next version.

</details>

## Get in touch

I’m open to collaborations on AI agents, Java backends and open-source tools. Send me a repository or a problem you’re working on.

<p align="center">
  <a href="mailto:yalahmanchi.sujith@gmail.com"><b>yalahmanchi.sujith@gmail.com</b></a><br>
  <a href="https://www.linkedin.com/in/sri-sai-sujith-yalahmanchi-3bb826217">LinkedIn</a> &nbsp; · &nbsp; <a href="https://github.com/ysujith728">GitHub</a>
</p>

<p align="center"><sub>Sri Sai Sujith Yalahmanchi &nbsp; · &nbsp; Always building. Always learning.</sub></p>
