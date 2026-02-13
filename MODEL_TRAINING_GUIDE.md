# 🧠 AI Model Training Guide - Urban Civic Issue Prioritization System

## 🎯 **Your Question is Spot On!**

You're absolutely correct! The current system uses **pre-trained models** from Hugging Face, but for a real civic system, you need **custom-trained models** on your specific municipal data. Here's the complete training strategy:

## 📊 **Current Model Status**

### **What's Currently Implemented:**
```python
# Pre-trained models (NOT trained on civic data)
sentiment_analyzer = pipeline("sentiment-analysis", model="cardiffnlp/twitter-roberta-base-sentiment-latest")
text_classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")
image_classifier = pipeline("image-classification", model="google/vit-base-patch16-224")
```

### **The Problem:**
- ❌ **Generic models** not trained on civic complaints
- ❌ **No municipal-specific vocabulary**
- ❌ **No civic issue categories**
- ❌ **No local context understanding**

### **The Solution:**
- ✅ **Train custom models** on municipal complaint data
- ✅ **Fine-tune** existing models for civic domain
- ✅ **Create civic-specific datasets**
- ✅ **Implement continuous learning**

## 🏗️ **Model Training Architecture**

### **1. Data Collection Strategy**

#### **Text Data Sources:**
```python
# Municipal complaint datasets
civic_text_sources = {
    "historical_complaints": "Past 5 years of complaints",
    "311_service_data": "311 call center transcripts",
    "social_media": "Twitter/Facebook civic complaints",
    "municipal_reports": "Official incident reports",
    "citizen_feedback": "Survey responses and feedback"
}
```

#### **Image Data Sources:**
```python
# Civic issue image datasets
civic_image_sources = {
    "pothole_images": "Road damage photos",
    "infrastructure_damage": "Building, bridge, utility damage",
    "waste_management": "Garbage, recycling issues",
    "public_spaces": "Parks, sidewalks, lighting",
    "emergency_situations": "Flooding, accidents, hazards"
}
```

#### **Voice Data Sources:**
```python
# Audio complaint datasets
civic_voice_sources = {
    "311_call_recordings": "Emergency and non-emergency calls",
    "public_meetings": "City council, community meetings",
    "voice_complaints": "Citizen voice messages",
    "emergency_calls": "Police, fire, medical calls"
}
```

### **2. Custom Dataset Creation**

#### **Text Classification Dataset:**
```python
# civic_complaints_dataset.py
import pandas as pd
from datasets import Dataset
from sklearn.model_selection import train_test_split

class CivicComplaintDataset:
    def __init__(self):
        self.categories = [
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
        ]
        
        self.urgency_levels = ["low", "medium", "high", "critical"]
    
    def create_training_data(self):
        """Create labeled training dataset from municipal records."""
        
        # Example training data structure
        training_data = [
            {
                "text": "Large pothole on Main Street causing car damage",
                "category": "road_maintenance",
                "urgency": "high",
                "severity_score": 0.8,
                "location_sensitive": True
            },
            {
                "text": "Garbage not collected for 3 weeks, smell is terrible",
                "category": "garbage_collection", 
                "urgency": "medium",
                "severity_score": 0.6,
                "location_sensitive": False
            },
            {
                "text": "Water main burst flooding the street emergency",
                "category": "water_issues",
                "urgency": "critical", 
                "severity_score": 0.95,
                "location_sensitive": True
            }
            # ... thousands more examples
        ]
        
        return Dataset.from_list(training_data)
    
    def prepare_for_training(self, dataset):
        """Prepare dataset for model training."""
        
        # Split into train/validation/test
        train_data, temp_data = train_test_split(dataset, test_size=0.3, random_state=42)
        val_data, test_data = train_test_split(temp_data, test_size=0.5, random_state=42)
        
        return {
            "train": train_data,
            "validation": val_data, 
            "test": test_data
        }
```

### **3. Custom NLP Model Training**

#### **Fine-tuning BERT for Civic Classification:**
```python
# train_civic_classifier.py
from transformers import (
    AutoTokenizer, AutoModelForSequenceClassification,
    TrainingArguments, Trainer, DataCollatorWithPadding
)
import torch
from datasets import Dataset
import numpy as np
from sklearn.metrics import accuracy_score, precision_recall_fscore_support

class CivicTextClassifier:
    def __init__(self, model_name="bert-base-uncased"):
        self.model_name = model_name
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = None
        
        # Civic-specific categories
        self.id2label = {
            0: "road_maintenance",
            1: "garbage_collection",
            2: "water_issues", 
            3: "street_lighting",
            4: "drainage_problems",
            5: "noise_complaint",
            6: "traffic_issues",
            7: "park_maintenance",
            8: "building_violations",
            9: "emergency_services"
        }
        
        self.label2id = {v: k for k, v in self.id2label.items()}
    
    def prepare_model(self):
        """Initialize model for training."""
        self.model = AutoModelForSequenceClassification.from_pretrained(
            self.model_name,
            num_labels=len(self.id2label),
            id2label=self.id2label,
            label2id=self.label2id
        )
    
    def tokenize_data(self, examples):
        """Tokenize text data for training."""
        return self.tokenizer(
            examples["text"],
            truncation=True,
            padding=True,
            max_length=512
        )
    
    def compute_metrics(self, eval_pred):
        """Compute training metrics."""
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
    
    def train_model(self, train_dataset, val_dataset, output_dir="./civic_classifier"):
        """Train the civic complaint classifier."""
        
        # Tokenize datasets
        train_dataset = train_dataset.map(self.tokenize_data, batched=True)
        val_dataset = val_dataset.map(self.tokenize_data, batched=True)
        
        # Training arguments
        training_args = TrainingArguments(
            output_dir=output_dir,
            learning_rate=2e-5,
            per_device_train_batch_size=16,
            per_device_eval_batch_size=16,
            num_train_epochs=3,
            weight_decay=0.01,
            evaluation_strategy="epoch",
            save_strategy="epoch",
            load_best_model_at_end=True,
            push_to_hub=False,
            logging_dir='./logs',
            logging_steps=100,
            warmup_steps=500,
            save_total_limit=2,
            metric_for_best_model="f1",
            greater_is_better=True
        )
        
        # Data collator
        data_collator = DataCollatorWithPadding(tokenizer=self.tokenizer)
        
        # Initialize trainer
        trainer = Trainer(
            model=self.model,
            args=training_args,
            train_dataset=train_dataset,
            eval_dataset=val_dataset,
            tokenizer=self.tokenizer,
            data_collator=data_collator,
            compute_metrics=self.compute_metrics,
        )
        
        # Train the model
        print("🚀 Starting training...")
        trainer.train()
        
        # Save the model
        trainer.save_model()
        self.tokenizer.save_pretrained(output_dir)
        
        print(f"✅ Model saved to {output_dir}")
        
        return trainer

# Usage example
def train_civic_nlp_model():
    """Train custom NLP model for civic complaints."""
    
    # 1. Create dataset
    dataset_creator = CivicComplaintDataset()
    raw_dataset = dataset_creator.create_training_data()
    datasets = dataset_creator.prepare_for_training(raw_dataset)
    
    # 2. Initialize classifier
    classifier = CivicTextClassifier()
    classifier.prepare_model()
    
    # 3. Train model
    trainer = classifier.train_model(
        datasets["train"], 
        datasets["validation"]
    )
    
    # 4. Evaluate on test set
    test_results = trainer.evaluate(datasets["test"])
    print("📊 Test Results:", test_results)
    
    return classifier
```

### **4. Custom Computer Vision Model Training**

#### **Training Civic Issue Image Classifier:**
```python
# train_civic_vision.py
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms, models
from PIL import Image
import os
from sklearn.metrics import classification_report
import numpy as np

class CivicImageDataset(Dataset):
    def __init__(self, image_dir, annotations_file, transform=None):
        self.image_dir = image_dir
        self.transform = transform
        
        # Load annotations (image_path, category, severity)
        self.annotations = self.load_annotations(annotations_file)
        
        # Civic issue categories
        self.categories = {
            "pothole": 0,
            "broken_streetlight": 1,
            "garbage_overflow": 2,
            "water_leak": 3,
            "damaged_sidewalk": 4,
            "graffiti": 5,
            "fallen_tree": 6,
            "flooding": 7,
            "building_damage": 8,
            "traffic_sign_damage": 9
        }
    
    def load_annotations(self, annotations_file):
        """Load image annotations from CSV file."""
        import pandas as pd
        return pd.read_csv(annotations_file)
    
    def __len__(self):
        return len(self.annotations)
    
    def __getitem__(self, idx):
        img_path = os.path.join(self.image_dir, self.annotations.iloc[idx]['image_path'])
        image = Image.open(img_path).convert('RGB')
        
        category = self.annotations.iloc[idx]['category']
        label = self.categories[category]
        
        if self.transform:
            image = self.transform(image)
        
        return image, label

class CivicVisionClassifier:
    def __init__(self, num_classes=10):
        self.num_classes = num_classes
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Use pre-trained ResNet50 as backbone
        self.model = models.resnet50(pretrained=True)
        
        # Replace final layer for civic categories
        self.model.fc = nn.Linear(self.model.fc.in_features, num_classes)
        self.model = self.model.to(self.device)
        
        # Define transforms
        self.train_transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.RandomHorizontalFlip(),
            transforms.RandomRotation(10),
            transforms.ColorJitter(brightness=0.2, contrast=0.2),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], 
                               std=[0.229, 0.224, 0.225])
        ])
        
        self.val_transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], 
                               std=[0.229, 0.224, 0.225])
        ])
    
    def train_model(self, train_dir, val_dir, train_annotations, val_annotations, 
                   epochs=10, batch_size=32, learning_rate=0.001):
        """Train the civic image classifier."""
        
        # Create datasets
        train_dataset = CivicImageDataset(train_dir, train_annotations, self.train_transform)
        val_dataset = CivicImageDataset(val_dir, val_annotations, self.val_transform)
        
        # Create data loaders
        train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
        val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False)
        
        # Loss function and optimizer
        criterion = nn.CrossEntropyLoss()
        optimizer = torch.optim.Adam(self.model.parameters(), lr=learning_rate)
        scheduler = torch.optim.lr_scheduler.StepLR(optimizer, step_size=7, gamma=0.1)
        
        # Training loop
        best_val_acc = 0.0
        
        for epoch in range(epochs):
            print(f"Epoch {epoch+1}/{epochs}")
            print("-" * 10)
            
            # Training phase
            self.model.train()
            running_loss = 0.0
            running_corrects = 0
            
            for inputs, labels in train_loader:
                inputs = inputs.to(self.device)
                labels = labels.to(self.device)
                
                optimizer.zero_grad()
                
                outputs = self.model(inputs)
                _, preds = torch.max(outputs, 1)
                loss = criterion(outputs, labels)
                
                loss.backward()
                optimizer.step()
                
                running_loss += loss.item() * inputs.size(0)
                running_corrects += torch.sum(preds == labels.data)
            
            epoch_loss = running_loss / len(train_dataset)
            epoch_acc = running_corrects.double() / len(train_dataset)
            
            print(f"Train Loss: {epoch_loss:.4f} Acc: {epoch_acc:.4f}")
            
            # Validation phase
            self.model.eval()
            val_running_loss = 0.0
            val_running_corrects = 0
            
            with torch.no_grad():
                for inputs, labels in val_loader:
                    inputs = inputs.to(self.device)
                    labels = labels.to(self.device)
                    
                    outputs = self.model(inputs)
                    _, preds = torch.max(outputs, 1)
                    loss = criterion(outputs, labels)
                    
                    val_running_loss += loss.item() * inputs.size(0)
                    val_running_corrects += torch.sum(preds == labels.data)
            
            val_epoch_loss = val_running_loss / len(val_dataset)
            val_epoch_acc = val_running_corrects.double() / len(val_dataset)
            
            print(f"Val Loss: {val_epoch_loss:.4f} Acc: {val_epoch_acc:.4f}")
            
            # Save best model
            if val_epoch_acc > best_val_acc:
                best_val_acc = val_epoch_acc
                torch.save(self.model.state_dict(), 'best_civic_vision_model.pth')
            
            scheduler.step()
            print()
        
        print(f"Best val Acc: {best_val_acc:.4f}")
        
        # Load best model
        self.model.load_state_dict(torch.load('best_civic_vision_model.pth'))
        
        return self.model
```

### **5. Voice Processing Model Training**

#### **Custom Speech Recognition for Civic Domain:**
```python
# train_civic_speech.py
import torch
import torchaudio
from transformers import Wav2Vec2ForCTC, Wav2Vec2Tokenizer, Wav2Vec2Processor
from datasets import Dataset, load_metric
import pandas as pd
import numpy as np

class CivicSpeechDataset:
    def __init__(self, audio_dir, transcriptions_file):
        self.audio_dir = audio_dir
        self.transcriptions = pd.read_csv(transcriptions_file)
        
        # Civic-specific vocabulary
        self.civic_vocabulary = [
            "pothole", "streetlight", "garbage", "water", "leak", "broken",
            "emergency", "urgent", "dangerous", "repair", "fix", "maintenance",
            "road", "sidewalk", "traffic", "noise", "complaint", "issue",
            "flooding", "drainage", "sewer", "park", "playground", "graffiti"
        ]
    
    def prepare_dataset(self):
        """Prepare audio dataset for training."""
        
        def load_audio(batch):
            speech_array, sampling_rate = torchaudio.load(
                f"{self.audio_dir}/{batch['audio_file']}"
            )
            
            # Resample to 16kHz if needed
            if sampling_rate != 16000:
                resampler = torchaudio.transforms.Resample(sampling_rate, 16000)
                speech_array = resampler(speech_array)
            
            batch["speech"] = speech_array.squeeze().numpy()
            batch["sampling_rate"] = 16000
            
            return batch
        
        # Create dataset
        dataset = Dataset.from_pandas(self.transcriptions)
        dataset = dataset.map(load_audio, remove_columns=["audio_file"])
        
        return dataset

class CivicSpeechRecognizer:
    def __init__(self, model_name="facebook/wav2vec2-base-960h"):
        self.model_name = model_name
        self.processor = Wav2Vec2Processor.from_pretrained(model_name)
        self.model = Wav2Vec2ForCTC.from_pretrained(model_name)
        
        # Add civic vocabulary to tokenizer
        self.add_civic_vocabulary()
    
    def add_civic_vocabulary(self):
        """Add civic-specific vocabulary to the tokenizer."""
        civic_vocab = [
            "pothole", "streetlight", "garbage", "emergency", "urgent",
            "repair", "maintenance", "flooding", "drainage", "complaint"
        ]
        
        # This would require retraining the tokenizer with civic vocabulary
        # For now, we'll fine-tune the existing model
        pass
    
    def train_model(self, train_dataset, val_dataset, output_dir="./civic_speech_model"):
        """Fine-tune speech recognition model for civic domain."""
        
        from transformers import TrainingArguments, Trainer
        
        def prepare_dataset(batch):
            # Process audio
            audio = batch["speech"]
            
            # Tokenize transcription
            batch["input_values"] = self.processor(
                audio, sampling_rate=16000
            ).input_values[0]
            
            with self.processor.as_target_processor():
                batch["labels"] = self.processor(batch["transcription"]).input_ids
            
            return batch
        
        # Prepare datasets
        train_dataset = train_dataset.map(prepare_dataset, remove_columns=train_dataset.column_names)
        val_dataset = val_dataset.map(prepare_dataset, remove_columns=val_dataset.column_names)
        
        # Training arguments
        training_args = TrainingArguments(
            output_dir=output_dir,
            group_by_length=True,
            per_device_train_batch_size=8,
            per_device_eval_batch_size=8,
            evaluation_strategy="steps",
            num_train_epochs=3,
            fp16=True,
            save_steps=500,
            eval_steps=500,
            logging_steps=500,
            learning_rate=1e-4,
            weight_decay=0.005,
            warmup_steps=1000,
            save_total_limit=2,
        )
        
        # Initialize trainer
        trainer = Trainer(
            model=self.model,
            data_collator=self.data_collator,
            args=training_args,
            compute_metrics=self.compute_metrics,
            train_dataset=train_dataset,
            eval_dataset=val_dataset,
            tokenizer=self.processor.feature_extractor,
        )
        
        # Train
        trainer.train()
        trainer.save_model()
        
        return trainer
```

## 🔄 **Continuous Learning Implementation**

### **Feedback-Based Model Improvement:**
```python
# continuous_learning.py
class ContinuousLearningSystem:
    def __init__(self):
        self.feedback_threshold = 100  # Retrain after 100 feedback samples
        self.accuracy_threshold = 0.85  # Retrain if accuracy drops below 85%
    
    async def collect_feedback_for_training(self):
        """Collect feedback data for model retraining."""
        
        # Get feedback from the feedback system
        feedback_data = await self.get_recent_feedback()
        
        # Filter high-quality feedback
        training_samples = []
        for feedback in feedback_data:
            if feedback["confidence"] > 0.8 and feedback["verified"]:
                training_samples.append({
                    "text": feedback["original_text"],
                    "true_category": feedback["correct_category"],
                    "predicted_category": feedback["predicted_category"],
                    "correction_needed": feedback["accuracy_rating"] == "incorrect"
                })
        
        return training_samples
    
    async def retrain_models_if_needed(self):
        """Check if models need retraining and trigger if necessary."""
        
        # Check model performance
        current_accuracy = await self.evaluate_current_models()
        feedback_count = await self.get_feedback_count()
        
        if (current_accuracy < self.accuracy_threshold or 
            feedback_count > self.feedback_threshold):
            
            print("🔄 Triggering model retraining...")
            await self.trigger_model_retraining()
    
    async def trigger_model_retraining(self):
        """Trigger automated model retraining pipeline."""
        
        # 1. Collect new training data
        new_data = await self.collect_feedback_for_training()
        
        # 2. Combine with existing training data
        combined_data = await self.merge_with_existing_data(new_data)
        
        # 3. Retrain models
        await self.retrain_nlp_model(combined_data)
        await self.retrain_vision_model(combined_data)
        
        # 4. Validate new models
        validation_results = await self.validate_new_models()
        
        # 5. Deploy if validation passes
        if validation_results["accuracy"] > self.accuracy_threshold:
            await self.deploy_new_models()
            print("✅ New models deployed successfully!")
        else:
            print("❌ New models failed validation, keeping existing models")
```

## 📈 **Model Performance Monitoring**

### **Real-time Model Evaluation:**
```python
# model_monitoring.py
class ModelPerformanceMonitor:
    def __init__(self):
        self.performance_metrics = {
            "nlp_accuracy": [],
            "vision_accuracy": [],
            "speech_accuracy": [],
            "overall_confidence": [],
            "processing_time": []
        }
    
    async def track_prediction_performance(self, prediction_result):
        """Track individual prediction performance."""
        
        # Log prediction metrics
        metrics = {
            "timestamp": datetime.utcnow(),
            "model_type": prediction_result["model_type"],
            "confidence": prediction_result["confidence"],
            "processing_time": prediction_result["processing_time"],
            "prediction": prediction_result["prediction"]
        }
        
        # Store in monitoring database
        await self.store_prediction_metrics(metrics)
        
        # Check for performance degradation
        await self.check_performance_alerts(metrics)
    
    async def generate_model_performance_report(self):
        """Generate comprehensive model performance report."""
        
        report = {
            "report_date": datetime.utcnow(),
            "models_evaluated": ["nlp_classifier", "vision_classifier", "speech_recognizer"],
            "performance_summary": {
                "nlp_model": {
                    "accuracy": await self.calculate_model_accuracy("nlp"),
                    "avg_confidence": await self.calculate_avg_confidence("nlp"),
                    "processing_time": await self.calculate_avg_processing_time("nlp")
                },
                "vision_model": {
                    "accuracy": await self.calculate_model_accuracy("vision"),
                    "avg_confidence": await self.calculate_avg_confidence("vision"),
                    "processing_time": await self.calculate_avg_processing_time("vision")
                },
                "speech_model": {
                    "accuracy": await self.calculate_model_accuracy("speech"),
                    "avg_confidence": await self.calculate_avg_confidence("speech"),
                    "processing_time": await self.calculate_avg_processing_time("speech")
                }
            },
            "recommendations": await self.generate_improvement_recommendations()
        }
        
        return report
```

## 🎯 **Implementation Roadmap**

### **Phase 1: Data Collection (Weeks 1-4)**
1. **Collect historical municipal data**
2. **Set up data annotation pipeline**
3. **Create training datasets**
4. **Establish data quality standards**

### **Phase 2: Model Training (Weeks 5-8)**
1. **Train custom NLP classifier**
2. **Train civic image classifier**
3. **Fine-tune speech recognition**
4. **Validate model performance**

### **Phase 3: Integration (Weeks 9-10)**
1. **Replace pre-trained models with custom models**
2. **Implement continuous learning pipeline**
3. **Set up model monitoring**
4. **Deploy and test**

### **Phase 4: Optimization (Weeks 11-12)**
1. **Collect real-world feedback**
2. **Retrain models with new data**
3. **Optimize performance**
4. **Scale deployment**

## 💡 **Key Takeaways**

### **Current State:**
- ✅ **System architecture is solid**
- ✅ **Pre-trained models work for demo**
- ❌ **Models not trained on civic data**
- ❌ **No domain-specific optimization**

### **What You Need:**
1. **Municipal complaint datasets** (text, images, audio)
2. **Data annotation team** (to label training data)
3. **GPU resources** (for model training)
4. **Domain expertise** (civic issue categorization)

### **Training Timeline:**
- **Data Collection**: 2-4 weeks
- **Model Training**: 2-4 weeks  
- **Integration & Testing**: 1-2 weeks
- **Total**: 5-10 weeks for custom models

Your question highlights the most important aspect of building a real AI system - **custom training on domain-specific data**. The current system provides an excellent foundation, but custom-trained models will make it truly effective for municipal use!