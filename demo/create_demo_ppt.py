"""
demo/create_demo_ppt.py
=======================
Creates a sample PowerPoint presentation about Machine Learning
for testing the presentation assistant system.
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
import os


def create_demo_presentation(output_path: str = "demo/demo_presentation.pptx"):
    """Generate a demo ML presentation for testing."""
    prs = Presentation()
    prs.slide_width = Inches(13.33)
    prs.slide_height = Inches(7.5)

    slides_data = [
        {
            "title": "Introduction to Machine Learning",
            "layout": 0,
            "content": [
                "What is Machine Learning?",
                "• A subset of Artificial Intelligence",
                "• Systems that learn from data automatically",
                "• Three main types: Supervised, Unsupervised, Reinforcement Learning",
                "• Powers modern AI: search, recommendations, speech recognition",
            ],
        },
        {
            "title": "Supervised Learning",
            "layout": 1,
            "content": [
                "Definition: Learning from labeled training data",
                "",
                "Key Algorithms:",
                "• Linear Regression — predict continuous values",
                "• Logistic Regression — binary classification",
                "• Decision Trees — hierarchical if-else rules",
                "• Random Forest — ensemble of decision trees",
                "• Support Vector Machines (SVM)",
                "",
                "Applications: Spam detection, house price prediction, medical diagnosis",
            ],
        },
        {
            "title": "Unsupervised Learning",
            "layout": 1,
            "content": [
                "Definition: Finding hidden patterns in unlabeled data",
                "",
                "Key Algorithms:",
                "• K-Means Clustering — group similar data points",
                "• DBSCAN — density-based clustering",
                "• Principal Component Analysis (PCA) — dimensionality reduction",
                "• Autoencoders — neural network based compression",
                "",
                "Applications: Customer segmentation, anomaly detection, topic modeling",
            ],
        },
        {
            "title": "Neural Networks & Deep Learning",
            "layout": 1,
            "content": [
                "Inspired by the human brain's neural architecture",
                "",
                "Key Concepts:",
                "• Neurons → Layers → Networks",
                "• Input Layer → Hidden Layers → Output Layer",
                "• Activation functions: ReLU, Sigmoid, Softmax",
                "• Backpropagation — learning by adjusting weights",
                "",
                "Architectures:",
                "• CNN — Convolutional Neural Networks (images)",
                "• RNN / LSTM — sequence and time-series data",
                "• Transformers — NLP and attention mechanisms",
            ],
        },
        {
            "title": "Model Evaluation",
            "layout": 1,
            "content": [
                "How do we measure model performance?",
                "",
                "Classification Metrics:",
                "• Accuracy = Correct predictions / Total predictions",
                "• Precision = TP / (TP + FP)",
                "• Recall = TP / (TP + FN)",
                "• F1 Score = Harmonic mean of Precision & Recall",
                "• ROC-AUC — area under the ROC curve",
                "",
                "Regression Metrics: MAE, MSE, RMSE, R²",
            ],
        },
        {
            "title": "Overfitting & Regularization",
            "layout": 1,
            "content": [
                "Overfitting: Model memorizes training data, fails on new data",
                "Underfitting: Model too simple, misses patterns",
                "",
                "Regularization Techniques:",
                "• L1 Regularization (Lasso) — sparse weights",
                "• L2 Regularization (Ridge) — penalize large weights",
                "• Dropout — randomly deactivate neurons during training",
                "• Early stopping — stop training when validation loss rises",
                "• Data augmentation — create more training samples",
            ],
        },
        {
            "title": "Feature Engineering",
            "layout": 1,
            "content": [
                "The process of creating meaningful input features",
                "",
                "Techniques:",
                "• Normalization / Standardization",
                "• One-Hot Encoding for categorical variables",
                "• Feature selection — remove irrelevant features",
                "• Dimensionality reduction (PCA, t-SNE)",
                "• Handling missing values: imputation, deletion",
                "",
                "Good features often matter more than the algorithm choice!",
            ],
        },
        {
            "title": "Real-World ML Pipeline",
            "layout": 1,
            "content": [
                "End-to-end machine learning workflow:",
                "",
                "1. Problem Definition",
                "2. Data Collection & Exploration (EDA)",
                "3. Data Preprocessing & Feature Engineering",
                "4. Model Selection",
                "5. Training & Validation",
                "6. Hyperparameter Tuning",
                "7. Testing & Evaluation",
                "8. Deployment & Monitoring",
                "",
                "Tools: Python, Scikit-learn, TensorFlow, PyTorch, MLflow",
            ],
        },
        {
            "title": "Summary & Key Takeaways",
            "layout": 0,
            "content": [
                "Machine Learning is a powerful data-driven approach",
                "Choose algorithm based on problem type and data",
                "Always evaluate with proper metrics — not just accuracy",
                "Feature engineering is crucial to model performance",
                "Production ML requires monitoring and continuous learning",
                "",
                "Thank you! Questions?",
            ],
        },
    ]

    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)

    for slide_data in slides_data:
        layout_idx = slide_data.get("layout", 1)
        layout = prs.slide_layouts[layout_idx]
        slide = prs.slides.add_slide(layout)

        # Set title
        if slide.shapes.title:
            tf = slide.shapes.title.text_frame
            tf.text = slide_data["title"]
            tf.paragraphs[0].font.size = Pt(28)
            tf.paragraphs[0].font.bold = True
            tf.paragraphs[0].font.color.rgb = RGBColor(0x1A, 0x73, 0xE8)

        # Set body content
        content_lines = slide_data.get("content", [])
        if content_lines and len(slide.placeholders) > 1:
            body = slide.placeholders[1]
            tf = body.text_frame
            tf.word_wrap = True
            tf.clear()

            for i, line in enumerate(content_lines):
                if i == 0:
                    para = tf.paragraphs[0]
                else:
                    para = tf.add_paragraph()
                para.text = line
                para.font.size = Pt(16 if line.startswith("•") else 17)
                para.font.color.rgb = RGBColor(0x33, 0x33, 0x33) if not line.startswith("•") else RGBColor(0x55, 0x55, 0x55)

    prs.save(output_path)
    print(f"✅ Demo presentation saved: {output_path} ({len(slides_data)} slides)")
    return output_path


if __name__ == "__main__":
    create_demo_presentation()
