#!/usr/bin/env python3
"""
Training Pipeline Setup for Urban Civic Issue Prioritization System
Creates the infrastructure for training custom AI models on municipal data.
"""

import os
import json
import pandas as pd
from pathlib import Path
from datetime import datetime
import shutil

def create_training_directory_structure():
    """Create directory structure for model training."""
    
    print("📁 Creating training directory structure...")
    
    directories = [
        "training/",
        "training/data/",
        "training/data/raw/",
        "training/data/processed/",
        "training/data/annotations/",
        "training/models/",
        "training/models/nlp/",
        "training/models/vision/",
        "training/models/speech/",
        "training/scripts/",
        "training/configs/",
        "training/logs/",
        "training/evaluation/",
        "training/datasets/",
        "training/datasets/text/",
        "training/datasets/images/",
        "training/datasets/audio/",
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"✅ Created {directory}")

def create_data_collection_templates():
    """Create templates for data collection and annotation."""
    
    print("📋 Creating data collection templates...")
    
    # Text complaint annotation template
    text_annotation_template = {
        "complaint_id": "COMP_2024_001",
        "text": "Large pothole on Main Street causing car damage",
        "category": "road_maintenance",
        "urgency_level": "high",
        "severity_score": 0.8,
        "location_sensitive": True,
        "keywords": ["pothole", "damage", "road"],
        "sentiment": "negative",
        "annotator": "municipal_officer_1",
        "annotation_date": "2024-01-15",
        "verified": True
    }
    
    with open("training/data/annotations/text_annotation_template.json", "w") as f:
        json.dump(text_annotation_template, f, indent=2)
    
    # Image annotation template
    image_annotation_template = {
        "image_id": "IMG_2024_001",
        "image_path": "images/potholes/pothole_main_st_001.jpg",
        "category": "pothole",
        "severity": "high",
        "damage_level": 0.85,
        "location": "Main Street",
        "weather_conditions": "dry",
        "image_quality": "good",
        "bounding_boxes": [
            {
                "x": 100,
                "y": 150,
                "width": 200,
                "height": 180,
                "label": "pothole"
            }
        ],
        "annotator": "vision_specialist_1",
        "annotation_date": "2024-01-15",
        "verified": True
    }
    
    with open("training/data/annotations/image_annotation_template.json", "w") as f:
        json.dump(image_annotation_template, f, indent=2)
    
    # Audio annotation template
    audio_annotation_template = {
        "audio_id": "AUD_2024_001",
        "audio_path": "audio/complaints/water_leak_complaint_001.wav",
        "transcription": "There's a major water leak on Oak Avenue flooding the street",
        "category": "water_issues",
        "urgency_keywords": ["major", "flooding"],
        "urgency_level": "high",
        "audio_quality": "good",
        "speaker_emotion": "concerned",
        "background_noise": "low",
        "duration_seconds": 45,
        "annotator": "speech_specialist_1",
        "annotation_date": "2024-01-15",
        "verified": True
    }
    
    with open("training/data/annotations/audio_annotation_template.json", "w") as f:
        json.dump(audio_annotation_template, f, indent=2)
    
    print("✅ Created annotation templates")

def create_training_configs():
    """Create configuration files for model training."""
    
    print("⚙️ Creating training configurations...")
    
    # NLP training config
    nlp_config = {
        "model_name": "bert-base-uncased",
        "task": "text_classification",
        "num_labels": 10,
        "categories": [
            "road_maintenance",
            "garbage_collection", 
            "water_issues",
            "street_lighting",
            "drainage_problems",
            "noise_complaint",
            "traffic_issues",
            "park_maintenance",
            "building_violations",
            "emergency_services"
        ],
        "training_params": {
            "learning_rate": 2e-5,
            "batch_size": 16,
            "epochs": 3,
            "warmup_steps": 500,
            "weight_decay": 0.01,
            "max_length": 512
        },
        "data_paths": {
            "train": "training/datasets/text/train.csv",
            "validation": "training/datasets/text/val.csv",
            "test": "training/datasets/text/test.csv"
        },
        "output_dir": "training/models/nlp/civic_classifier",
        "evaluation_metrics": ["accuracy", "f1", "precision", "recall"]
    }
    
    with open("training/configs/nlp_config.json", "w") as f:
        json.dump(nlp_config, f, indent=2)
    
    # Vision training config
    vision_config = {
        "model_name": "resnet50",
        "task": "image_classification",
        "num_classes": 10,
        "categories": [
            "pothole",
            "broken_streetlight",
            "garbage_overflow",
            "water_leak",
            "damaged_sidewalk",
            "graffiti",
            "fallen_tree",
            "flooding",
            "building_damage",
            "traffic_sign_damage"
        ],
        "training_params": {
            "learning_rate": 0.001,
            "batch_size": 32,
            "epochs": 10,
            "image_size": 224,
            "augmentation": True
        },
        "data_paths": {
            "train_dir": "training/datasets/images/train/",
            "val_dir": "training/datasets/images/val/",
            "test_dir": "training/datasets/images/test/"
        },
        "output_dir": "training/models/vision/civic_vision_classifier",
        "evaluation_metrics": ["accuracy", "top5_accuracy", "confusion_matrix"]
    }
    
    with open("training/configs/vision_config.json", "w") as f:
        json.dump(vision_config, f, indent=2)
    
    # Speech training config
    speech_config = {
        "model_name": "facebook/wav2vec2-base-960h",
        "task": "speech_recognition",
        "civic_vocabulary": [
            "pothole", "streetlight", "garbage", "water", "leak", "broken",
            "emergency", "urgent", "dangerous", "repair", "fix", "maintenance",
            "road", "sidewalk", "traffic", "noise", "complaint", "issue",
            "flooding", "drainage", "sewer", "park", "playground", "graffiti"
        ],
        "training_params": {
            "learning_rate": 1e-4,
            "batch_size": 8,
            "epochs": 3,
            "warmup_steps": 1000,
            "weight_decay": 0.005
        },
        "data_paths": {
            "train_dir": "training/datasets/audio/train/",
            "val_dir": "training/datasets/audio/val/",
            "annotations": "training/datasets/audio/transcriptions.csv"
        },
        "output_dir": "training/models/speech/civic_speech_recognizer",
        "evaluation_metrics": ["wer", "cer", "bleu"]
    }
    
    with open("training/configs/speech_config.json", "w") as f:
        json.dump(speech_config, f, indent=2)
    
    print("✅ Created training configurations")

def create_training_scripts():
    """Create training scripts for each model type."""
    
    print("🔧 Creating training scripts...")
    
    # NLP training script
    nlp_training_script = '''#!/usr/bin/env python3
"""
NLP Model Training Script for Civic Complaint Classification
"""

import json
import pandas as pd
from transformers import (
    AutoTokenizer, AutoModelForSequenceClassification,
    TrainingArguments, Trainer, DataCollatorWithPadding
)
from datasets import Dataset
from sklearn.metrics import accuracy_score, precision_recall_fscore_support
import numpy as np

def load_config():
    """Load training configuration."""
    with open("training/configs/nlp_config.json", "r") as f:
        return json.load(f)

def load_data(config):
    """Load and prepare training data."""
    train_df = pd.read_csv(config["data_paths"]["train"])
    val_df = pd.read_csv(config["data_paths"]["validation"])
    test_df = pd.read_csv(config["data_paths"]["test"])
    
    train_dataset = Dataset.from_pandas(train_df)
    val_dataset = Dataset.from_pandas(val_df)
    test_dataset = Dataset.from_pandas(test_df)
    
    return train_dataset, val_dataset, test_dataset

def tokenize_data(examples, tokenizer):
    """Tokenize text data."""
    return tokenizer(
        examples["text"],
        truncation=True,
        padding=True,
        max_length=512
    )

def compute_metrics(eval_pred):
    """Compute evaluation metrics."""
    predictions, labels = eval_pred
    predictions = np.argmax(predictions, axis=1)
    
    precision, recall, f1, _ = precision_recall_fscore_support(
        labels, predictions, average='weighted'
    )
    accuracy = accuracy_score(labels, predictions)
    
    return {
        'accuracy': accuracy,
        'f1': f1,
        'precision': precision,
        'recall': recall
    }

def main():
    """Main training function."""
    print("🚀 Starting NLP model training...")
    
    # Load configuration
    config = load_config()
    
    # Initialize tokenizer and model
    tokenizer = AutoTokenizer.from_pretrained(config["model_name"])
    model = AutoModelForSequenceClassification.from_pretrained(
        config["model_name"],
        num_labels=config["num_labels"]
    )
    
    # Load data
    train_dataset, val_dataset, test_dataset = load_data(config)
    
    # Tokenize datasets
    train_dataset = train_dataset.map(
        lambda x: tokenize_data(x, tokenizer), 
        batched=True
    )
    val_dataset = val_dataset.map(
        lambda x: tokenize_data(x, tokenizer), 
        batched=True
    )
    
    # Training arguments
    training_args = TrainingArguments(
        output_dir=config["output_dir"],
        learning_rate=config["training_params"]["learning_rate"],
        per_device_train_batch_size=config["training_params"]["batch_size"],
        per_device_eval_batch_size=config["training_params"]["batch_size"],
        num_train_epochs=config["training_params"]["epochs"],
        weight_decay=config["training_params"]["weight_decay"],
        evaluation_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="f1",
        greater_is_better=True,
        logging_dir="training/logs/nlp",
        logging_steps=100,
        warmup_steps=config["training_params"]["warmup_steps"]
    )
    
    # Initialize trainer
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=val_dataset,
        tokenizer=tokenizer,
        data_collator=DataCollatorWithPadding(tokenizer=tokenizer),
        compute_metrics=compute_metrics,
    )
    
    # Train the model
    trainer.train()
    
    # Save the model
    trainer.save_model()
    tokenizer.save_pretrained(config["output_dir"])
    
    # Evaluate on test set
    test_results = trainer.evaluate(test_dataset)
    print("📊 Test Results:", test_results)
    
    # Save results
    with open(f"{config['output_dir']}/test_results.json", "w") as f:
        json.dump(test_results, f, indent=2)
    
    print("✅ NLP model training completed!")

if __name__ == "__main__":
    main()
'''
    
    with open("training/scripts/train_nlp.py", "w") as f:
        f.write(nlp_training_script)
    
    # Make script executable
    os.chmod("training/scripts/train_nlp.py", 0o755)
    
    print("✅ Created training scripts")

def create_data_preparation_script():
    """Create script for preparing training data."""
    
    print("📊 Creating data preparation script...")
    
    data_prep_script = '''#!/usr/bin/env python3
"""
Data Preparation Script for Civic AI Model Training
"""

import pandas as pd
import os
import json
from pathlib import Path
from sklearn.model_selection import train_test_split
import shutil

def prepare_text_data():
    """Prepare text classification data."""
    print("📝 Preparing text classification data...")
    
    # Example: Create sample data (replace with real data loading)
    sample_data = [
        {"text": "Large pothole on Main Street causing car damage", "category": "road_maintenance", "urgency": "high"},
        {"text": "Garbage not collected for 3 weeks, smell is terrible", "category": "garbage_collection", "urgency": "medium"},
        {"text": "Water main burst flooding the street emergency", "category": "water_issues", "urgency": "critical"},
        {"text": "Streetlight out on Oak Avenue very dark at night", "category": "street_lighting", "urgency": "medium"},
        {"text": "Storm drain clogged water backing up", "category": "drainage_problems", "urgency": "high"},
        # Add more sample data...
    ]
    
    # Convert to DataFrame
    df = pd.DataFrame(sample_data)
    
    # Create label mapping
    categories = df['category'].unique()
    label_mapping = {cat: idx for idx, cat in enumerate(categories)}
    df['label'] = df['category'].map(label_mapping)
    
    # Split data
    train_df, temp_df = train_test_split(df, test_size=0.3, random_state=42, stratify=df['label'])
    val_df, test_df = train_test_split(temp_df, test_size=0.5, random_state=42, stratify=temp_df['label'])
    
    # Save datasets
    train_df.to_csv("training/datasets/text/train.csv", index=False)
    val_df.to_csv("training/datasets/text/val.csv", index=False)
    test_df.to_csv("training/datasets/text/test.csv", index=False)
    
    # Save label mapping
    with open("training/datasets/text/label_mapping.json", "w") as f:
        json.dump(label_mapping, f, indent=2)
    
    print(f"✅ Created text datasets: {len(train_df)} train, {len(val_df)} val, {len(test_df)} test")

def prepare_image_data():
    """Prepare image classification data."""
    print("🖼️ Preparing image classification data...")
    
    # Create directory structure for images
    image_dirs = [
        "training/datasets/images/train/",
        "training/datasets/images/val/",
        "training/datasets/images/test/"
    ]
    
    categories = [
        "pothole", "broken_streetlight", "garbage_overflow", "water_leak",
        "damaged_sidewalk", "graffiti", "fallen_tree", "flooding",
        "building_damage", "traffic_sign_damage"
    ]
    
    for base_dir in image_dirs:
        for category in categories:
            Path(f"{base_dir}/{category}").mkdir(parents=True, exist_ok=True)
    
    print("✅ Created image dataset structure")
    print("📋 Next steps:")
    print("   1. Collect civic issue images")
    print("   2. Organize images into category folders")
    print("   3. Ensure balanced dataset across categories")

def prepare_audio_data():
    """Prepare audio/speech data."""
    print("🎤 Preparing audio classification data...")
    
    # Create directory structure for audio
    audio_dirs = [
        "training/datasets/audio/train/",
        "training/datasets/audio/val/",
        "training/datasets/audio/test/"
    ]
    
    for directory in audio_dirs:
        Path(directory).mkdir(parents=True, exist_ok=True)
    
    # Create sample transcriptions file
    sample_transcriptions = pd.DataFrame([
        {"audio_file": "complaint_001.wav", "transcription": "There is a large pothole on Main Street", "category": "road_maintenance"},
        {"audio_file": "complaint_002.wav", "transcription": "The garbage has not been collected for weeks", "category": "garbage_collection"},
        {"audio_file": "complaint_003.wav", "transcription": "Water is flooding the street from a broken pipe", "category": "water_issues"},
    ])
    
    sample_transcriptions.to_csv("training/datasets/audio/transcriptions.csv", index=False)
    
    print("✅ Created audio dataset structure")
    print("📋 Next steps:")
    print("   1. Collect civic complaint audio recordings")
    print("   2. Transcribe audio files")
    print("   3. Update transcriptions.csv with all audio files")

def create_data_statistics():
    """Create data statistics and validation reports."""
    print("📊 Creating data statistics...")
    
    stats = {
        "data_preparation_date": pd.Timestamp.now().isoformat(),
        "text_data": {
            "total_samples": 0,
            "categories": [],
            "train_samples": 0,
            "val_samples": 0,
            "test_samples": 0
        },
        "image_data": {
            "total_images": 0,
            "categories": [],
            "train_images": 0,
            "val_images": 0,
            "test_images": 0
        },
        "audio_data": {
            "total_recordings": 0,
            "total_duration_minutes": 0,
            "train_recordings": 0,
            "val_recordings": 0,
            "test_recordings": 0
        }
    }
    
    # Check text data
    if os.path.exists("training/datasets/text/train.csv"):
        train_df = pd.read_csv("training/datasets/text/train.csv")
        val_df = pd.read_csv("training/datasets/text/val.csv")
        test_df = pd.read_csv("training/datasets/text/test.csv")
        
        stats["text_data"]["train_samples"] = len(train_df)
        stats["text_data"]["val_samples"] = len(val_df)
        stats["text_data"]["test_samples"] = len(test_df)
        stats["text_data"]["total_samples"] = len(train_df) + len(val_df) + len(test_df)
        stats["text_data"]["categories"] = train_df['category'].unique().tolist()
    
    # Save statistics
    with open("training/data/data_statistics.json", "w") as f:
        json.dump(stats, f, indent=2)
    
    print("✅ Created data statistics")

def main():
    """Main data preparation function."""
    print("🚀 Starting data preparation...")
    
    prepare_text_data()
    prepare_image_data()
    prepare_audio_data()
    create_data_statistics()
    
    print("\\n🎉 Data preparation completed!")
    print("\\n📋 Next Steps:")
    print("1. Replace sample data with real municipal complaint data")
    print("2. Collect and organize images by category")
    print("3. Collect and transcribe audio recordings")
    print("4. Run training scripts: python training/scripts/train_nlp.py")
    print("5. Evaluate model performance")

if __name__ == "__main__":
    main()
'''
    
    with open("training/scripts/prepare_data.py", "w") as f:
        f.write(data_prep_script)
    
    os.chmod("training/scripts/prepare_data.py", 0o755)
    
    print("✅ Created data preparation script")

def create_evaluation_scripts():
    """Create model evaluation and testing scripts."""
    
    print("📈 Creating evaluation scripts...")
    
    evaluation_script = '''#!/usr/bin/env python3
"""
Model Evaluation Script for Civic AI Models
"""

import json
import pandas as pd
import numpy as np
from sklearn.metrics import classification_report, confusion_matrix
import matplotlib.pyplot as plt
import seaborn as sns
from transformers import AutoTokenizer, AutoModelForSequenceClassification, pipeline
import torch

def evaluate_nlp_model():
    """Evaluate the trained NLP model."""
    print("📊 Evaluating NLP model...")
    
    # Load model
    model_path = "training/models/nlp/civic_classifier"
    if not os.path.exists(model_path):
        print("❌ NLP model not found. Train the model first.")
        return
    
    tokenizer = AutoTokenizer.from_pretrained(model_path)
    model = AutoModelForSequenceClassification.from_pretrained(model_path)
    classifier = pipeline("text-classification", model=model, tokenizer=tokenizer)
    
    # Load test data
    test_df = pd.read_csv("training/datasets/text/test.csv")
    
    # Make predictions
    predictions = []
    for text in test_df['text']:
        result = classifier(text)
        predictions.append(result[0]['label'])
    
    # Calculate metrics
    report = classification_report(test_df['category'], predictions, output_dict=True)
    
    # Save results
    with open("training/evaluation/nlp_evaluation_results.json", "w") as f:
        json.dump(report, f, indent=2)
    
    print("✅ NLP evaluation completed")
    print(f"📊 Accuracy: {report['accuracy']:.3f}")
    
    return report

def create_confusion_matrix(y_true, y_pred, categories, model_type):
    """Create and save confusion matrix."""
    cm = confusion_matrix(y_true, y_pred)
    
    plt.figure(figsize=(10, 8))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
                xticklabels=categories, yticklabels=categories)
    plt.title(f'{model_type} Model - Confusion Matrix')
    plt.ylabel('True Label')
    plt.xlabel('Predicted Label')
    plt.tight_layout()
    plt.savefig(f'training/evaluation/{model_type.lower()}_confusion_matrix.png')
    plt.close()

def generate_evaluation_report():
    """Generate comprehensive evaluation report."""
    print("📋 Generating evaluation report...")
    
    report = {
        "evaluation_date": pd.Timestamp.now().isoformat(),
        "models_evaluated": [],
        "summary": {},
        "recommendations": []
    }
    
    # Evaluate NLP model if available
    if os.path.exists("training/models/nlp/civic_classifier"):
        nlp_results = evaluate_nlp_model()
        report["models_evaluated"].append("nlp_classifier")
        report["summary"]["nlp"] = {
            "accuracy": nlp_results["accuracy"],
            "macro_f1": nlp_results["macro avg"]["f1-score"],
            "weighted_f1": nlp_results["weighted avg"]["f1-score"]
        }
    
    # Add recommendations based on results
    if "nlp" in report["summary"]:
        if report["summary"]["nlp"]["accuracy"] < 0.8:
            report["recommendations"].append("NLP model accuracy below 80% - consider more training data")
        if report["summary"]["nlp"]["macro_f1"] < 0.75:
            report["recommendations"].append("Unbalanced performance across categories - balance dataset")
    
    # Save comprehensive report
    with open("training/evaluation/comprehensive_evaluation_report.json", "w") as f:
        json.dump(report, f, indent=2)
    
    print("✅ Evaluation report generated")
    return report

def main():
    """Main evaluation function."""
    print("🚀 Starting model evaluation...")
    
    # Create evaluation directory
    os.makedirs("training/evaluation", exist_ok=True)
    
    # Run evaluations
    report = generate_evaluation_report()
    
    print("\\n🎉 Evaluation completed!")
    print("\\n📊 Results Summary:")
    for model, metrics in report["summary"].items():
        print(f"  {model.upper()}:")
        for metric, value in metrics.items():
            print(f"    {metric}: {value:.3f}")
    
    if report["recommendations"]:
        print("\\n💡 Recommendations:")
        for rec in report["recommendations"]:
            print(f"  • {rec}")

if __name__ == "__main__":
    main()
'''
    
    with open("training/scripts/evaluate_models.py", "w") as f:
        f.write(evaluation_script)
    
    os.chmod("training/scripts/evaluate_models.py", 0o755)
    
    print("✅ Created evaluation scripts")

def create_readme():
    """Create README for the training pipeline."""
    
    print("📖 Creating training README...")
    
    readme_content = '''# 🧠 AI Model Training Pipeline

## Overview

This directory contains the complete training pipeline for custom AI models in the Urban Civic Issue Prioritization System.

## 🗂️ Directory Structure

```
training/
├── data/                    # Raw and processed data
│   ├── raw/                # Original municipal data
│   ├── processed/          # Cleaned and preprocessed data
│   └── annotations/        # Annotation templates and guidelines
├── datasets/               # Training datasets
│   ├── text/              # Text classification data
│   ├── images/            # Image classification data
│   └── audio/             # Speech recognition data
├── models/                # Trained models
│   ├── nlp/               # NLP models
│   ├── vision/            # Computer vision models
│   └── speech/            # Speech recognition models
├── scripts/               # Training and evaluation scripts
├── configs/               # Configuration files
├── logs/                  # Training logs
└── evaluation/            # Model evaluation results
```

## 🚀 Quick Start

### 1. Prepare Data
```bash
# Run data preparation script
python training/scripts/prepare_data.py
```

### 2. Train Models
```bash
# Train NLP classifier
python training/scripts/train_nlp.py

# Train vision classifier (after collecting images)
python training/scripts/train_vision.py

# Train speech recognizer (after collecting audio)
python training/scripts/train_speech.py
```

### 3. Evaluate Models
```bash
# Evaluate all trained models
python training/scripts/evaluate_models.py
```

## 📊 Data Requirements

### Text Data
- **Minimum**: 1,000 labeled complaints per category
- **Recommended**: 5,000+ labeled complaints per category
- **Format**: CSV with columns: text, category, urgency, severity

### Image Data
- **Minimum**: 500 images per category
- **Recommended**: 2,000+ images per category
- **Format**: JPG/PNG images organized in category folders
- **Resolution**: 224x224 pixels minimum

### Audio Data
- **Minimum**: 100 hours of transcribed audio
- **Recommended**: 500+ hours of transcribed audio
- **Format**: WAV files with corresponding transcriptions
- **Quality**: 16kHz sampling rate, clear speech

## 🎯 Model Performance Targets

### NLP Classifier
- **Accuracy**: >85%
- **F1-Score**: >0.80
- **Processing Time**: <100ms per complaint

### Vision Classifier
- **Accuracy**: >90%
- **Top-5 Accuracy**: >95%
- **Processing Time**: <200ms per image

### Speech Recognizer
- **Word Error Rate (WER)**: <10%
- **Character Error Rate (CER)**: <5%
- **Processing Time**: <1s per minute of audio

## 🔄 Continuous Learning

The system supports continuous learning through:

1. **Feedback Collection**: Real-world performance feedback
2. **Automated Retraining**: Triggered by performance thresholds
3. **A/B Testing**: Compare model versions
4. **Performance Monitoring**: Real-time accuracy tracking

## 📈 Training Timeline

| Phase | Duration | Activities |
|-------|----------|------------|
| Data Collection | 2-4 weeks | Gather and annotate municipal data |
| Data Preparation | 1 week | Clean, process, and split datasets |
| Model Training | 2-3 weeks | Train and fine-tune models |
| Evaluation | 1 week | Test models and generate reports |
| Integration | 1 week | Deploy models to production system |

## 💡 Best Practices

### Data Quality
- Ensure balanced datasets across all categories
- Use multiple annotators for quality control
- Validate annotations with domain experts
- Regular data quality audits

### Training Process
- Use cross-validation for robust evaluation
- Monitor for overfitting during training
- Save model checkpoints regularly
- Document all hyperparameter choices

### Model Deployment
- A/B test new models before full deployment
- Monitor performance degradation
- Maintain model versioning
- Plan rollback procedures

## 🛠️ Troubleshooting

### Common Issues

**Low Model Accuracy**
- Check data quality and balance
- Increase training data size
- Adjust hyperparameters
- Consider data augmentation

**Overfitting**
- Reduce model complexity
- Add regularization
- Increase validation data
- Use early stopping

**Slow Training**
- Use GPU acceleration
- Reduce batch size
- Optimize data loading
- Consider model pruning

## 📞 Support

For training pipeline support:
- Check logs in `training/logs/`
- Review evaluation reports in `training/evaluation/`
- Consult configuration files in `training/configs/`

## 🔗 Resources

- [Hugging Face Transformers Documentation](https://huggingface.co/docs/transformers/)
- [PyTorch Training Tutorials](https://pytorch.org/tutorials/)
- [Scikit-learn Model Evaluation](https://scikit-learn.org/stable/modules/model_evaluation.html)
'''
    
    with open("training/README.md", "w") as f:
        f.write(readme_content)
    
    print("✅ Created training README")

def main():
    """Main function to set up the training pipeline."""
    
    print("🧠 Urban Civic AI Model Training Pipeline Setup")
    print("=" * 60)
    
    # Create all components
    create_training_directory_structure()
    create_data_collection_templates()
    create_training_configs()
    create_training_scripts()
    create_data_preparation_script()
    create_evaluation_scripts()
    create_readme()
    
    print("\n🎉 Training pipeline setup completed!")
    print("\n📋 Next Steps:")
    print("1. Collect municipal complaint data (text, images, audio)")
    print("2. Annotate data using the provided templates")
    print("3. Run: python training/scripts/prepare_data.py")
    print("4. Run: python training/scripts/train_nlp.py")
    print("5. Run: python training/scripts/evaluate_models.py")
    print("\n📖 See training/README.md for detailed instructions")
    print("\n🎯 Goal: Train custom models on your municipal data for 85%+ accuracy")

if __name__ == "__main__":
    main()