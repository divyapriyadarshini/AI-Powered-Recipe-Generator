#  AI-Powered Recipe Generator

Turn ingredients into intelligent recipe recommendations using semantic search, custom ML models, and conversational AI.

---

##  What It Does

Instead of relying on keyword matching, this system understands intent.

- Enter available ingredients  
- Apply optional filters (time, difficulty)  
- Get context-aware recipe recommendations  
- Ask cooking questions in real time  
- Receive intelligent ingredient substitutions  

---

##  How It Works

Built on a modular multi-agent architecture:

- **Coordinator Agent** – Manages workflow  
- **Retrieval Agent** – Performs embedding-based semantic search  
- **Recipe Agent** – Validates and formats results  
- **Intelligence Agent** – Handles similarity ranking, substitutions, and chat  

Embeddings power relevance.  
Vector search powers speed.  
ML models power intelligence.

---

## ⚙️ Tech Stack

**Backend**
- Python
- Flask
- ChromaDB
- SentenceTransformers (all-MiniLM-L6-v2)
- Scikit-learn
- Gemini API

**Frontend**
- React
- Tailwind CSS
- Axios 


---

## 🖥️ Demo

🎥 Demo Video:  

https://drive.google.com/file/d/1iWN0h306MjfmKNhNdN2QstN46KAZh98k/view?usp=sharing

---

## 🛠️ Run Locally

```bash
git clone https://github.com/divyapriyadarshini/AI-Powered-Recipe-Generator.git
cd AI-Powered-Recipe-Generator
```
### Backend
```bash
cd backend
pip install -r requirements.txt
python app.py
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

---

## 🔐 Environment Variables

Create a `.env` file inside `backend/`:

```
GEMINI_API_KEY=your_api_key_here
```

---

##  Roadmap

- Personalised recommendations  
- Pantry tracking  
- Meal planning  
- Image-based ingredient recognition  
- Mobile app  

---

⭐ Built with a focus on scalable AI architecture and real-world usability.
