import pandas as pd
import numpy as np
import re
from collections import Counter
import pickle
import os
import ast

class RecipeNLGPreprocessor:
    def __init__(self):
        self.recipes = None
        
    def load_data(self, dataset_path):
        """Load RecipeNLG dataset"""
        print("📥 Loading RecipeNLG dataset...")
        self.recipes = pd.read_csv(dataset_path)
        print(f"✅ Loaded {len(self.recipes):,} recipes")
        return self
    
    def clean_recipes(self):
        """Clean and preprocess recipes"""
        print("\n🧹 Cleaning recipes...")
        
        initial_count = len(self.recipes)
        
        # Remove recipes with missing critical data
        self.recipes = self.recipes.dropna(subset=['title', 'ingredients', 'directions'])
        print(f"   Removed {initial_count - len(self.recipes):,} recipes with missing data")
        
        # Parse ingredients (they're already in list format in RecipeNLG)
        self.recipes['ingredients_clean'] = self.recipes['ingredients'].apply(
            self.parse_ingredients
        )
        
        # Parse directions/steps
        self.recipes['steps'] = self.recipes['directions'].apply(
            self.parse_steps
        )
        
        # Count ingredients and steps
        self.recipes['n_ingredients'] = self.recipes['ingredients_clean'].apply(len)
        self.recipes['n_steps'] = self.recipes['steps'].apply(len)
        
        # Filter unrealistic recipes
        before_filter = len(self.recipes)
        self.recipes = self.recipes[
            (self.recipes['n_steps'] >= 2) &
            (self.recipes['n_steps'] < 30) &
            (self.recipes['n_ingredients'] >= 3) &
            (self.recipes['n_ingredients'] < 30)
        ]
        print(f"   Filtered out {before_filter - len(self.recipes):,} unrealistic recipes")
        
        # Rename title to name for consistency
        self.recipes['name'] = self.recipes['title']
        
        # Create synthetic ratings (RecipeNLG doesn't have ratings)
        # Base it on NER (named entities) count - more entities = more popular/detailed
        if 'NER' in self.recipes.columns:
            self.recipes['rating_count'] = self.recipes['NER'].apply(
                lambda x: len(ast.literal_eval(x)) if pd.notna(x) else 1
            )
            self.recipes['avg_rating'] = np.random.uniform(3.5, 4.8, len(self.recipes))
        else:
            self.recipes['avg_rating'] = 4.0
            self.recipes['rating_count'] = 10
        
        print(f"✅ Cleaned recipes: {len(self.recipes):,}")
        return self
    
    def parse_ingredients(self, ing_str):
        """Parse and clean ingredient list"""
        try:
            # RecipeNLG ingredients are in string format like "['item1', 'item2']"
            if isinstance(ing_str, str):
                ing_list = ast.literal_eval(ing_str)
            else:
                ing_list = ing_str
            
            cleaned = []
            for ing in ing_list:
                # Remove measurements and numbers
                ing = re.sub(r'\d+\.?\d*\s*(cup|tablespoon|teaspoon|oz|lb|g|kg|ml|l)s?', '', ing, flags=re.IGNORECASE)
                ing = re.sub(r'\d+\.?\d*', '', ing)
                
                # Remove special characters
                ing = re.sub(r'[^\w\s]', ' ', ing)
                ing = ing.lower().strip()
                
                # Remove common words
                stop_words = {'cup', 'tablespoon', 'teaspoon', 'ounce', 'pound', 'to', 'taste', 'fresh', 'chopped', 'diced'}
                words = [w for w in ing.split() if w not in stop_words and len(w) > 2]
                ing = ' '.join(words)
                
                if len(ing) > 2:
                    cleaned.append(ing)
            
            return cleaned[:20]  # Max 20 ingredients
            
        except:
            return []
    
    def parse_steps(self, steps_str):
        """Parse cooking steps"""
        try:
            if isinstance(steps_str, str):
                steps_list = ast.literal_eval(steps_str)
            else:
                steps_list = steps_str
            
            # Clean and limit to 15 steps
            cleaned_steps = []
            for step in steps_list[:15]:
                step = step.strip()
                if len(step) > 10:  # Ignore very short steps
                    cleaned_steps.append(step)
            
            return cleaned_steps
            
        except:
            return []
    
    def estimate_time(self):
        """Estimate cooking time based on steps and ingredients"""
        print("\n⏱️  Estimating cooking times...")
        
        # Simple heuristic: 5 min per ingredient + 3 min per step + base 10 min
        self.recipes['minutes'] = (
            self.recipes['n_ingredients'] * 5 +
            self.recipes['n_steps'] * 3 +
            10
        ).clip(10, 300)  # Between 10 min and 5 hours
        
        return self
    
    def create_features(self):
        """Engineer features"""
        print("\n🔧 Creating features...")
        
        # Difficulty score
        self.recipes['difficulty_score'] = (
            (self.recipes['n_steps'] / 15) * 0.5 +
            (self.recipes['n_ingredients'] / 15) * 0.3 +
            (self.recipes['minutes'] / 120) * 0.2
        ).clip(0, 1)
        
        # Categorize difficulty
        self.recipes['difficulty_level'] = pd.cut(
            self.recipes['difficulty_score'],
            bins=[0, 0.35, 0.65, 1.0],
            labels=['Easy', 'Medium', 'Hard']
        )
        
        # Detect cuisine from title and ingredients
        self.recipes['cuisine'] = self.recipes.apply(
            lambda row: self.detect_cuisine(row['name'], row['ingredients_clean']),
            axis=1
        )
        
        # Synthetic nutrition (RecipeNLG doesn't have nutrition data)
        # Estimate based on ingredients
        self.recipes['calories'] = self.recipes['n_ingredients'].apply(
            lambda x: np.random.randint(200, 600) + x * 30
        )
        self.recipes['protein'] = self.recipes['calories'] / 25
        self.recipes['fat'] = self.recipes['calories'] / 35
        self.recipes['carbs'] = self.recipes['calories'] / 20
        self.recipes['sugar'] = np.random.randint(5, 30, len(self.recipes))
        self.recipes['sodium'] = np.random.randint(200, 800, len(self.recipes))
        self.recipes['saturated_fat'] = self.recipes['fat'] * 0.3
        
        # Health score (lower calories, higher protein = better)
        self.recipes['health_score'] = (
            (1 - np.clip(self.recipes['calories'] / 800, 0, 1)) * 0.4 +
            np.clip(self.recipes['protein'] / 40, 0, 1) * 0.3 +
            (1 - np.clip(self.recipes['fat'] / 50, 0, 1)) * 0.3
        ).clip(0, 1)
        
        print(f"✅ Created features successfully")
        return self
    
    def detect_cuisine(self, name, ingredients):
        """Detect cuisine type"""
        text = (name + ' ' + ' '.join(ingredients)).lower()
        
        cuisine_keywords = {
            'italian': ['pasta', 'italian', 'parmesan', 'mozzarella', 'basil', 'tomato sauce'],
            'mexican': ['mexican', 'taco', 'burrito', 'salsa', 'tortilla', 'cilantro', 'jalapeño'],
            'asian': ['asian', 'chinese', 'soy sauce', 'ginger', 'sesame', 'rice vinegar', 'wok'],
            'indian': ['indian', 'curry', 'garam masala', 'turmeric', 'cumin', 'coriander'],
            'american': ['american', 'bbq', 'burger', 'bacon', 'cheddar', 'ranch']
        }
        
        for cuisine, keywords in cuisine_keywords.items():
            if any(kw in text for kw in keywords):
                return cuisine
        
        return 'other'
    
    def analyze_ingredients(self):
        """Analyze ingredient patterns"""
        print("\n📊 Analyzing ingredients...")
        
        all_ingredients = []
        for ing_list in self.recipes['ingredients_clean']:
            all_ingredients.extend(ing_list)
        
        ingredient_freq = Counter(all_ingredients)
        print(f"\n   Top 15 most common ingredients:")
        for ing, count in ingredient_freq.most_common(15):
            print(f"      • {ing}: {count:,}")
        
        return ingredient_freq
    
    def save_processed_data(self, output_dir='data/processed'):
        """Save cleaned dataset"""
        print(f"\n💾 Saving processed data...")
        
        os.makedirs(output_dir, exist_ok=True)
        
        # Select important columns (create 'id' from index)
        self.recipes['id'] = self.recipes.index
        
        columns_to_save = [
            'id', 'name', 'minutes',
            'n_steps', 'steps',
            'ingredients_clean', 'n_ingredients',
            'calories', 'fat', 'sugar', 'sodium', 'protein', 'carbs',
            'avg_rating', 'rating_count',
            'difficulty_score', 'difficulty_level', 'cuisine', 'health_score'
        ]
        
        # Save as CSV
        csv_path = os.path.join(output_dir, 'recipes_clean.csv')
        self.recipes[columns_to_save].to_csv(csv_path, index=False)
        print(f"   ✅ Saved CSV: {csv_path}")
        
        # Save as pickle (faster loading)
        pkl_path = os.path.join(output_dir, 'recipes_clean.pkl')
        with open(pkl_path, 'wb') as f:
            pickle.dump(self.recipes[columns_to_save], f)
        print(f"   ✅ Saved Pickle: {pkl_path}")
        
        return self
    
    def generate_statistics(self):
        """Generate preprocessing statistics"""
        print("\n" + "="*60)
        print("📈 PREPROCESSING STATISTICS")
        print("="*60)
        
        stats = {
            'Total Recipes': f"{len(self.recipes):,}",
            'Avg Ingredients per Recipe': f"{self.recipes['n_ingredients'].mean():.1f}",
            'Avg Steps per Recipe': f"{self.recipes['n_steps'].mean():.1f}",
            'Avg Cooking Time (min)': f"{self.recipes['minutes'].mean():.1f}",
            'Avg Rating': f"{self.recipes['avg_rating'].mean():.2f}",
            'Total Unique Ingredients': f"{len(set(ing for ings in self.recipes['ingredients_clean'] for ing in ings)):,}"
        }
        
        for key, value in stats.items():
            print(f"   {key:.<40} {value}")
        
        print(f"\n📊 Cuisine Distribution:")
        cuisine_dist = self.recipes['cuisine'].value_counts()
        for cuisine, count in cuisine_dist.items():
            print(f"   {cuisine.capitalize():.<40} {count:,} ({count/len(self.recipes)*100:.1f}%)")
        
        print(f"\n📊 Difficulty Distribution:")
        diff_dist = self.recipes['difficulty_level'].value_counts()
        for diff, count in diff_dist.items():
            print(f"   {diff:.<40} {count:,} ({count/len(self.recipes)*100:.1f}%)")
        
        print("="*60)
        return stats


if __name__ == "__main__":
    print("🚀 Starting RecipeNLG Data Preprocessing...\n")
    
    processor = RecipeNLGPreprocessor()
    
    # Check for dataset file
    dataset_paths = [
        'data/full_dataset.csv',
        '../data/full_dataset.csv',
        'data/dataset.csv',
        '../data/dataset.csv'
    ]
    
    dataset_path = None
    for path in dataset_paths:
        if os.path.exists(path):
            dataset_path = path
            break
    
    if not dataset_path:
        print("❌ Error: RecipeNLG dataset not found!")
        print(f"   Looked in: {dataset_paths}")
        print("\n   Download from: https://recipenlg.cs.put.poznan.pl/")
        print("   Place as: data/full_dataset.csv")
        exit(1)
    
    processor.load_data(dataset_path)
    processor.clean_recipes()
    processor.estimate_time()
    processor.create_features()
    processor.analyze_ingredients()
    processor.save_processed_data()
    processor.generate_statistics()
    
    print("\n✨ Preprocessing complete! Ready to run the backend.")
    print("   Run: python app.py")