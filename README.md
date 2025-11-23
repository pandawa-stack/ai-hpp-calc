# AI HPP Calculator

AI HPP Calculator is a rule-based accounting tool designed to calculate **HPP (Harga Pokok Produksi / COGS)** per batch and per portion. It helps business owners and accountants analyze production cost, margin health, and top cost contributors.

## 🔍 Key Features
- Dynamic ingredient table with yield per batch  
- Automatic HPP calculation per portion  
- Suggested selling price based on margin target  
- Margin health analysis (danger, thin, healthy, strong)  
- Top 3 cost contributors detection  
- Excel import & export (operational ready)  
- Modular code structure following AI Agent template  

## 📂 Project Structure
```
ai-hpp-calc/
│── app.py
│── requirements.txt
│── README.md
│── ROADMAP.md
│
├── src/
│   ├── core/
│   │   └── hpp_engine.py      
│   ├── io/
│   │   └── loaders.py         
│   └── utils/
│       └── __init__.py
```

## 🚀 How to Run
```bash
pip install -r requirements.txt
streamlit run app.py
```

## 📦 Excel Template
Download via sidebar in the app (`⬇️ Download Excel template`).  
Includes:
- Ingredient name  
- Qty per batch  
- Unit  
- Price per unit  

## 🧠 Why This Is an AI Agent?
Although it does **not use GPT**, it performs **decision reasoning**:
- Margin health evaluation  
- Detects pricing issues  
- Shows cost contributors  
- Suggests corrective action  
➡ This is **Rule-Based AI** — still valid as an AI Agent.

## 🤖 Next Levels (Agentic Ready)
- Variant support (paha atas, dada, sayap, etc.)
- Supplier price comparison API
- Batch-to-batch cost tracking
- AI explainer using OpenAI GPT

---

### 💡 Built for Real Operations  
Part of **Pandawa Stack** — practical AI tools for business.
