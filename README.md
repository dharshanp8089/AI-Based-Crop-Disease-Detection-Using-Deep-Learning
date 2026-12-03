# 🌱 AI-Based Crop Disease Detection Using Deep Learning

## 📌 Project Overview

AI-Based Crop Disease Detection Using Deep Learning is an Artificial Intelligence and Machine Learning project designed to identify crop diseases from images of plant leaves.

The system uses a Convolutional Neural Network (CNN) to analyse uploaded leaf images and predict the most likely disease category.

The main objective is to help farmers identify possible crop diseases at an early stage and provide basic disease information and preventive recommendations.

## 🎯 Problem Statement

Crop diseases are one of the major challenges in agriculture. Farmers may find it difficult to identify diseases at an early stage through visual inspection alone.

Manual identification can take time and may require consultation with agricultural experts.

Therefore, an AI-based solution is proposed to analyse crop leaf images and identify possible diseases automatically.

## 💡 Proposed Solution

This project develops a deep learning-based crop disease detection system.

Users can upload a photograph of a crop leaf through a simple web application. The trained CNN model processes the image and predicts the most likely disease.

The application displays:
- Predicted crop disease
- Prediction confidence score
- Basic disease information
- Preventive recommendations

## 🌾 Real-World Example

Suppose a farmer notices brown spots on tomato plant leaves.

The farmer opens the application and uploads a photograph of the affected leaf.

The CNN model analyses the image and may predict **Tomato Early Blight**.

The application then displays the predicted disease, confidence score and basic preventive guidance.

This helps the farmer understand the possible problem and seek appropriate agricultural advice.

## 🎯 Project Objectives

1. Develop an AI-based crop disease detection system.
2. Identify crop diseases using leaf images.
3. Apply CNN-based deep learning for image classification.
4. Display disease predictions with confidence scores.
5. Provide basic disease information and preventive recommendations.
6. Develop a user-friendly web application.
7. Evaluate the model using standard classification metrics.

## 🧠 Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| TensorFlow / Keras | Deep learning model development |
| CNN | Crop disease image classification |
| OpenCV | Image processing |
| NumPy | Numerical operations |
| Pandas | Dataset handling |
| Matplotlib | Data visualization |
| Scikit-learn | Model evaluation |
| Streamlit | Web application development |

## 📂 Dataset

The project will initially use the PlantVillage dataset, which contains labelled images of healthy and diseased plant leaves.

Dataset reference:

https://github.com/spMohanty/PlantVillage-Dataset

Initial implementation will focus on tomato leaf diseases.

The dataset will be organized into separate disease categories for model training and evaluation.

**Important:** Dataset images and their labels must be split into training, validation and testing sets without overlap.

## ⚙️ Project Workflow

1. Dataset collection
2. Image preprocessing
3. Data augmentation
4. Training and validation split
5. CNN model development
6. Model training
7. Model evaluation
8. Disease prediction
9. Streamlit application development

## 🏗️ Project Modules

### Module 1: Dataset Collection
Collect healthy and diseased crop leaf images from a public dataset.

### Module 2: Image Preprocessing
Resize images, normalize pixel values and prepare images for training.

### Module 3: CNN Model Development
Build and train a Convolutional Neural Network to identify disease patterns.

### Module 4: Model Evaluation
Evaluate the trained model using accuracy, precision, recall, F1-score and confusion matrix.

### Module 5: Disease Prediction
Accept a new leaf image and predict its most likely disease category.

### Module 6: Web Application
Build a Streamlit interface for image upload and displaying prediction results.

### Module 7: Disease Information
Display basic information and preventive recommendations for the predicted disease.

## 📊 Model Evaluation

The model will be evaluated using:

- Accuracy
- Precision
- Recall
- F1-score
- Confusion Matrix

Actual evaluation results will be added after model training and testing.

## 🚀 Installation and Execution

### 1. Clone the repository

```bash
git clone https://github.com/YOUR-USERNAME/AI-Based-Crop-Disease-Detection.git
```

### 2. Navigate to the project folder

```bash
cd AI-Based-Crop-Disease-Detection
```

### 3. Create a virtual environment

```bash
python -m venv venv
```

### 4. Activate the environment

Windows:

```bash
venv\Scripts\activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Prepare the dataset

Download the PlantVillage dataset and organize it according to the folder structure expected by the training script.

### 7. Train the model

```bash
python src/train_model.py
```

### 8. Evaluate the model

```bash
python src/evaluate_model.py
```

### 9. Run the web application

```bash
streamlit run app.py
```

## 📸 Application Features

- Upload crop leaf images
- Automatic disease prediction
- Confidence score display
- Disease information
- Preventive recommendations
- User-friendly interface

## 🔬 Expected Outcome

The expected outcome is a working web application that identifies selected crop leaf diseases from uploaded images using a trained deep learning model.

The application aims to support early disease identification and improve access to basic crop disease information.

## ⚠️ Limitations

- Initial implementation focuses on selected crop diseases.
- Prediction quality depends on dataset quality and image conditions.
- Laboratory dataset performance may differ from real-world field performance.
- The prediction is not a substitute for professional agricultural diagnosis.

## 🔮 Future Enhancements

- Support for multiple crops such as rice, potato and chilli.
- Collect and train using real-world farm images.
- Add multilingual support for farmers.
- Develop an Android mobile application.
- Add weather and environmental information.
- Integrate expert-verified disease management recommendations.
- Explore explainable AI techniques such as Grad-CAM.

## 👨‍💻 Project Information

**Project Title:** AI-Based Crop Disease Detection Using Deep Learning

**Domain:** Artificial Intelligence and Machine Learning

**Programming Language:** Python

**Model:** Convolutional Neural Network (CNN)

**Application:** Streamlit

**Project Type:** Academic Mini Project

## 📚 References

1. PlantVillage Dataset: https://github.com/spMohanty/PlantVillage-Dataset
2. Mohanty et al. (2016), Using Deep Learning for Image-Based Plant Disease Detection: https://doi.org/10.3389/fpls.2016.01419
3. TensorFlow Documentation: https://www.tensorflow.org/
4. Streamlit Documentation: https://docs.streamlit.io/

## 📄 License

This project is intended for educational and research purposes. Dataset usage must follow the applicable dataset license and attribution requirements.

---

**AI-Based Crop Disease Detection Using Deep Learning**  
*Using Artificial Intelligence to support smarter agriculture.*
