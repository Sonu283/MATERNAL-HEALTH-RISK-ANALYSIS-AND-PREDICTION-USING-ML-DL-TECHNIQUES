# 🩺 Maternal Health Risk Analysis and Prediction using ML/DL Techniques

> **A multi-model intelligent framework combining Machine Learning (ML) and Deep Learning (DL) for holistic maternal health risk analysis and prediction.**

---

## 📘 Abstract

Anthropometry of maternal health is an important task in reducing complications during pregnancy and ensuring safe deliveries.  
This research proposes a **multi-model architecture** that integrates both **Machine Learning (ML)** and **Deep Learning (DL)** approaches for **holistic maternal health risk analysis**.

The system utilizes multiple datasets—clinical and imaging—to assess maternal health risk from varied dimensions.  
A **Random Forest classifier** trained on the **UCI Maternal Health Risk Dataset** achieved **0.84 accuracy** (Precision: Low = 0.90, Mid = 0.8944, High = 0.9744; Recall: Low = 0.80, Mid = 0.86, High = 0.90).  
The **DeepLabV3+ model** on the **PSFHS dataset** achieved **0.9923 accuracy**, while **ResNet18** on the **JNU-IFM dataset** achieved **0.87 accuracy** (Precision: None = 0.77, OnlySP = 0.68, OnlyHead = 0.86, SP+Head = 0.92).  
Additionally, **ResNet18** processed **FPUS23** dataset with **0.98 accuracy**, demonstrating near-perfect detection of fetal parameters (AC, BPD, FL, NO).

The system is deployed with **FastAPI (backend)** and **Next.js + Tailwind CSS (frontend)**, offering an interactive, scalable, and clinically useful real-time decision-support system in maternal healthcare.

---

## 🔑 Keywords
`Maternal Health` · `Deep Learning` · `Machine Learning` · `Ultrasound Segmentation` · `ResNet18` · `DeepLabV3+` · `Random Forest` · `FastAPI` · `Next.js` · `Tailwind CSS`

---

## 🩸 Introduction

Maternal health remains a critical global concern, as pregnancy complications contribute to thousands of preventable deaths annually.  
Traditional evaluations are **subjective, time-consuming,** and **lack scalability**. The integration of **AI techniques**—Machine Learning and Deep Learning—has opened pathways for **precise, fast, and automated** maternal risk prediction.

This research presents a **multi-model AI framework** combining **segmentation, orientation detection, and clinical risk classification** across **four complementary datasets**:
- **PSFHS** for fetal head–pubic symphysis segmentation  
- **FPUS23** for ultrasound plane orientation  
- **JNU-IFM** for fetal monitoring  
- **UCI Maternal Health Risk Dataset** for structured clinical analysis  

Unlike existing approaches focusing on individual aspects, this work **integrates imaging and clinical data** to provide a **comprehensive maternal health assessment**.

---

## 🧬 Datasets Overview

| **Dataset** | **Type** | **Data Size** | **Purpose** |
|--------------|-----------|---------------|--------------|
| **PSFHS (Pubic Symphysis–Fetal Head Segmentation)** | Ultrasound images with segmentation masks | 1,358+ images | Segmentation of fetal head and pubic symphysis |
| **FPUS23 (Fetal Plane Ultrasound Structure 2023)** | Ultrasound plane images | 5,265 images | Orientation and anatomical structure detection |
| **JNU-IFM (Jinan University – Intelligent Fetal Monitoring)** | Ultrasound video frames | 1,245 labeled frames | Frame classification and fetal monitoring |
| **UCI Maternal Health Risk Dataset** | Structured clinical data | 1,014 records | Maternal risk prediction (Low, Medium, High) |

---

## 🧹 Data Preprocessing & Visualization

Each dataset underwent **specific preprocessing steps** to enhance consistency and model performance:

- **PSFHS:** Resized to `256x256`, normalized, augmented (flip, rotation, elastic transforms).  
- **FPUS23:** Normalized and resized for orientation detection.  
- **JNU-IFM:** Grayscale conversion, normalization, and frame labeling.  
- **UCI Dataset:** Cleaned, missing values handled, normalized, and categorical encoding applied.  

**Visualization Insights:**
- PSFHS showed **pixel class imbalance** (fetal head < symphysis < background).  
- JNU-IFM exhibited **imbalanced frame classes**, with more “SP+Head” frames.  
- FPUS23 dataset had **balanced ultrasound plane classes**.  
- UCI dataset reflected **dominantly low-risk patients**, with fewer mid/high-risk samples.

---

## ⚙️ Methodology

The framework integrates **ML and DL models** across four datasets for complementary tasks:

1. **Segmentation (PSFHS):**  
   - Model: `DeepLabV3+`  
   - Task: Segment fetal head and pubic symphysis  

2. **Orientation Detection (FPUS23):**  
   - Model: `ResNet18`  
   - Task: Detect anatomical planes (AC, BPD, FL, NO)  

3. **Frame Classification (JNU-IFM):**  
   - Model: `ResNet18`  
   - Task: Identify fetal orientation and structure (None, OnlySP, OnlyHead, SP+Head)  

4. **Clinical Risk Prediction (UCI Dataset):**  
   - Models: `Random Forest`, `Logistic Regression`, `XGBoost`  
   - Task: Predict maternal health risk (Low, Medium, High)  

5. **Integration:**  
   Combined outputs are fused into a **single explainable risk score**, served through **FastAPI backend** and visualized in a **Next.js/TailwindCSS clinician dashboard**.

---

## 🧠 Model Evaluation Metrics

Evaluation metrics include **Accuracy, Precision, Recall, and F1-Score**:

\[
Accuracy = \frac{TP + TN}{TP + TN + FP + FN}
\]
\[
Precision = \frac{TP}{TP + FP}
\]
\[
Recall = \frac{TP}{TP + FN}
\]
\[
F1 = \frac{2 \times Precision \times Recall}{Precision + Recall}
\]

---

## 📊 Results Summary

| **Dataset – Model** | **Accuracy** | **Precision** | **Recall** | **F1-Score** |
|----------------------|---------------|----------------|-------------|---------------|
| **UCI – Random Forest** | 0.84 | Low=0.90, Mid=0.8944, High=0.9744 | Low=0.80, Mid=0.86, High=0.90 | Low=0.85, Mid=0.81, High=0.90 |
| **PSFHS – DeepLabV3+** | 0.9923 | Head=0.9744, Symphysis=0.8944 | Background=0.9939 | High IoU, balanced precision-recall |
| **JNU-IFM – ResNet18** | 0.87 | None=0.77, OnlySP=0.68, OnlyHead=0.86, SP+Head=0.92 | None=0.63, OnlySP=0.62, OnlyHead=0.90, SP+Head=0.95 | Moderate F1, robust classification |
| **FPUS23 – ResNet18** | 0.98 | AC=1.00, BPD=0.97, FL=0.99, NO=0.97 | AC=1.00, BPD=1.00, FL=0.98, NO=0.96 | Consistent 0.96–1.00 |

---

## 📈 Visual Results (Summary)

- **DeepLabV3+:** Segmentation nearly perfect (IoU ≈ 0.99)  
- **ResNet18 (FPUS23):** Accurate plane classification (98%)  
- **ResNet18 (JNU-IFM):** Moderate recall due to ambiguous frames  
- **Random Forest:** Strong high-risk detection, misclassifies between low and mid-risk  

---

## 🖥️ System Deployment

**Backend:**  
- Built using **FastAPI**  
- Exposes endpoints for all trained models  
- Handles inference requests and integrates clinical + imaging data  

**Frontend:**  
- Developed using **Next.js** and **Tailwind CSS**  
- Provides **interactive, real-time dashboards** for clinicians  
- Displays segmentation maps, risk levels, and ultrasound interpretations  

---

## 💡 Discussion

This project showcases the potential of **hybrid AI models** in maternal healthcare.  
By fusing ML-based structured data prediction and DL-based imaging analysis, the framework achieves **robust, accurate, and explainable** maternal risk predictions.

The integrated system, when deployed, can:
- Automate segmentation, orientation, and classification tasks  
- Assist clinicians in **real-time monitoring and decision support**  
- Enhance early risk detection for **positive maternal-fetal outcomes**  

---

## ⚠️ Limitations

- Relatively small dataset sizes for some imaging datasets  
- Limited clinical features in the UCI dataset  
- Computationally intensive inference for large-scale deployment  
- Ultrasound data quality inconsistency and noise  

---

## 🔭 Future Scope

- Integration with **real-time ultrasound devices**  
- Expansion to include **more maternal attributes** (e.g., BMI, hemoglobin)  
- Development of **Explainable AI (XAI)** for clinician transparency  
- Deployment on **cloud platforms (AWS/GCP)** for scalable healthcare use  

---

## 👩‍💻 Technologies Used

- **Machine Learning:** Random Forest, XGBoost, Logistic Regression  
- **Deep Learning:** DeepLabV3+, ResNet18 (PyTorch, TensorFlow)  
- **Data Science Tools:** Pandas, NumPy, Scikit-learn, OpenCV  
- **Visualization:** Matplotlib, Seaborn  
- **Backend:** FastAPI, Uvicorn  
- **Frontend:** Next.js, Tailwind CSS  
- **Deployment:** Render / Localhost  

---

## 🧰 Installation & Setup

### 1️⃣ Clone the Repository
```
git clone https://github.com/<your-username>/Maternal-Health-Risk-Analysis.git
cd Maternal-Health-Risk-Analysis
```

###2️⃣ Setup Backend (FastAPI)
```
cd backend
uvicorn main:app --reload host 0.0.0.0 port 8000
```

3️⃣ Setup Frontend (Next.js)
```
cd frontend
npm install
npm run dev
```
4️⃣ Open Application

Visit → http://localhost:3000

👨‍💻 Authors
Name	Role	Affiliation
Sonu Pandit	ML/DL Integration, Backend & Frontend Developer	Marwadi University
Yasin Thara Dataset Research, Model Evaluation & Frontend Developer	Marwadi University
Saurav Patra	Dataset Research & Model Evaluation	Marwadi University
🏥 Conclusion

This research developed a multi-model ML/DL framework that integrates ultrasound imaging and clinical data for maternal health risk analysis.
It achieves high accuracy and clinical relevance, demonstrating the feasibility of AI-assisted maternal risk assessment.

The framework, when validated clinically and scaled further, can serve as a decision-support system aiding obstetricians in early detection, risk mitigation, and improved maternal outcomes.

📚 References

UCI Maternal Health Risk Dataset (University of California Irvine)

PSFHS Dataset – Pubic Symphysis–Fetal Head Segmentation

FPUS23 – Fetal Plane Ultrasound Structure 2023 Dataset

JNU-IFM – Intelligent Fetal Monitoring Dataset

Frontiers in Artificial Intelligence, 2023

Related literature on DeepLabV3+, ResNet18, and ensemble ML for maternal health analysis

⭐ If you found this project useful, please give it a star on GitHub!
