"""
Retrieval Agent
Handles vector search and recipe retrieval from ChromaDB
"""

from sentence_transformers import SentenceTransformer
import chromadb
import os
from .base_agent import BaseAgent

class RetrievalAgent(BaseAgent):
    """Agent responsible for semantic search and retrieval"""
    
    def __init__(self, recipes_df):
        """
        Initialize retrieval agent with vector database
        
        Args:
            recipes_df: Pandas DataFrame with recipe data
        """
        super().__init__("Retrieval")
        
        self.recipes = recipes_df
        self.embedder = None
        self.collection = None
        
        self._setup_embedder()
        self._setup_vector_db()
    
    def _setup_embedder(self):
        """Initialize sentence embedding model"""
        self.log_info("Loading embedding model...")
        try:
            self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
            self.log_info("✅ Embedding model loaded")
        except Exception as e:
            self.log_error(f"Failed to load embedder: {e}", exc_info=True)
            raise
    
    def _setup_vector_db(self):
        """Setup ChromaDB vector database"""
        db_paths = ["../data/processed/chroma_db", "data/processed/chroma_db"]
        
        db_path = None
        for path in db_paths:
            parent = os.path.dirname(path)
            if os.path.exists(parent):
                db_path = path
                break
        
        if db_path is None:
            db_path = "../data/processed/chroma_db"
        
        # Try to load existing database
        if os.path.exists(db_path) and os.path.isdir(db_path):
            self.log_info("Loading existing vector database...")
            chroma_client = chromadb.PersistentClient(path=db_path)
            try:
                self.collection = chroma_client.get_collection("recipes")
                self.log_info(f"✅ Loaded {self.collection.count()} indexed recipes")
                return
            except:
                self.log_warning("Existing database not found, creating new one...")
        
        # Create new database
        self._create_vector_db(db_path)
    
    def _create_vector_db(self, db_path):
        """Create new vector database from recipes"""
        self.log_info("Creating new vector database...")
        os.makedirs(db_path, exist_ok=True)
        
        chroma_client = chromadb.PersistentClient(path=db_path)
        
        try:
            chroma_client.delete_collection("recipes")
        except:
            pass
        
        self.collection = chroma_client.create_collection("recipes")
        
        # Index sample of recipes
        sample_size = min(5000, len(self.recipes))
        sample_recipes = self.recipes.head(sample_size)
        
        self.log_info(f"Creating embeddings for {sample_size} recipes...")
        
        # Create recipe texts
        recipe_texts = []
        for _, row in sample_recipes.iterrows():
            ingredients_str = ', '.join(row['ingredients_clean'][:8])
            text = f"{row['name']}. Ingredients: {ingredients_str}. Cuisine: {row['cuisine']}. Difficulty: {row['difficulty_level']}"
            recipe_texts.append(text)
        
        # Generate embeddings
        embeddings = self.embedder.encode(recipe_texts, show_progress_bar=True)
        
        self.log_info("Indexing recipes in vector database...")
        
        # Add to collection in batches
        batch_size = 100
        for i in range(0, len(sample_recipes), batch_size):
            batch_end = min(i + batch_size, len(sample_recipes))
            batch_recipes = sample_recipes.iloc[i:batch_end]
            
            self.collection.add(
                embeddings=embeddings[i:batch_end].tolist(),
                documents=recipe_texts[i:batch_end],
                ids=[str(idx) for idx in batch_recipes['id'].values],
                metadatas=[
                    {
                        'name': row['name'],
                        'cuisine': row['cuisine'],
                        'rating': float(row['avg_rating']),
                        'difficulty': row['difficulty_level'],
                        'time': int(row['minutes'])
                    }
                    for _, row in batch_recipes.iterrows()
                ]
            )
        
        self.log_info(f"✅ Indexed {len(sample_recipes)} recipes")
    
    def process(self, query, n_results=10, max_time='any', difficulty='any'):
        """
        Search for recipes matching query with filters
        
        Args:
            query (str): Search query (ingredients)
            n_results (int): Number of results to return
            max_time (str): Maximum cooking time filter
            difficulty (str): Difficulty level filter
            
        Returns:
            dict: Search results with ids, metadatas, documents
        """
        self.log_debug(f"Searching for: '{query}' (n={n_results})")
        
        try:
            # Encode query
            query_embedding = self.embedder.encode(query)
            
            # Search vector database
            results = self.collection.query(
                query_embeddings=[query_embedding.tolist()],
                n_results=n_results * 3  # Get more to filter
            )
            
            # Apply filters
            filtered_results = self._apply_filters(
                results, 
                max_time=max_time, 
                difficulty=difficulty,
                target_count=n_results
            )
            
            self.log_info(f"Found {len(filtered_results['ids'][0])} matching recipes")
            
            return filtered_results
            
        except Exception as e:
            self.log_error(f"Search failed: {e}", exc_info=True)
            return {'ids': [[]], 'metadatas': [[]], 'documents': [[]]}
    
    def _apply_filters(self, results, max_time='any', difficulty='any', target_count=10):
        """
        Apply time and difficulty filters to search results
        
        Args:
            results (dict): Raw search results from ChromaDB
            max_time (str): Maximum cooking time
            difficulty (str): Difficulty level
            target_count (int): Target number of results
            
        Returns:
            dict: Filtered results
        """
        filtered_ids = []
        filtered_metadatas = []
        filtered_documents = []
        
        for i in range(len(results['ids'][0])):
            metadata = results['metadatas'][0][i]
            
            # Time filter
            if max_time != 'any':
                if metadata['time'] > int(max_time):
                    continue
            
            # Difficulty filter
            if difficulty != 'any':
                if metadata['difficulty'] != difficulty:
                    continue
            
            # Add to filtered results
            filtered_ids.append(results['ids'][0][i])
            filtered_metadatas.append(metadata)
            filtered_documents.append(results['documents'][0][i])
            
            # Stop when we have enough
            if len(filtered_ids) >= target_count:
                break
        
        self.log_debug(f"Filtered to {len(filtered_ids)} results")
        
        return {
            'ids': [filtered_ids],
            'metadatas': [filtered_metadatas],
            'documents': [filtered_documents]
        }