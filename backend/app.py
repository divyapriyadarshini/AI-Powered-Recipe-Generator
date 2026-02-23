from flask import Flask, request, jsonify, Response
from flask_cors import CORS
import pandas as pd
import pickle
import json
import time
import os
from dotenv import load_dotenv

# Import utilities
from utils.logger import setup_logger
from utils.cache import RecipeCache

# Import NEW agent system
from agents import AgentCoordinator

# Load environment variables
load_dotenv()

# Setup logger
logger = setup_logger('recipe_api')

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*", "allow_headers": "*", "methods": ["GET", "POST", "OPTIONS"]}})

# Global variables
coordinator = None
recipes_df = None
recipe_cache = RecipeCache(max_size=100, ttl=3600)

def load_data():
    """Load preprocessed recipe data"""
    global recipes_df, coordinator
    
    logger.info("🚀 Starting Recipe AI Backend...")
    
    pkl_paths = [
        '../data/processed/recipes_clean.pkl',
        'data/processed/recipes_clean.pkl'
    ]
    
    pkl_path = None
    for path in pkl_paths:
        if os.path.exists(path):
            pkl_path = path
            break
    
    if pkl_path is None:
        logger.error("❗ recipes_clean.pkl not found!")
        return False
    
    logger.info("📦 Loading preprocessed recipes...")
    start_time = time.time()
    
    with open(pkl_path, 'rb') as f:
        recipes_df = pd.read_pickle(f)
    
    load_time = time.time() - start_time
    logger.info(f"✅ Loaded {len(recipes_df):,} recipes in {load_time:.2f}s")
    
    logger.info("🧠 Initializing Agent Coordinator...")
    agent_start = time.time()
    coordinator = AgentCoordinator(recipes_df)
    agent_time = time.time() - agent_start
    logger.info(f"🎉 Coordinator ready in {agent_time:.2f}s")
    
    logger.info("✨ Backend fully initialized!")
    return True

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint with system stats"""
    cache_stats = recipe_cache.get_stats()
    agent_stats = coordinator.get_stats() if coordinator else {}
    
    return jsonify({
        'status': 'healthy',
        'message': 'Recipe AI Backend is running 🟢',
        'cache': cache_stats,
        'agents': agent_stats,
        'recipes_loaded': len(recipes_df) if recipes_df is not None else 0
    })

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get dataset statistics"""
    if recipes_df is None:
        return jsonify({'error': 'Data not loaded'}), 500
    
    all_ingredients = set()
    for ing_list in recipes_df['ingredients_clean']:
        all_ingredients.update(ing_list)
    
    cuisine_dist = recipes_df['cuisine'].value_counts().head(5).to_dict()
    
    stats = {
        'total_recipes': len(recipes_df),
        'avg_rating': round(recipes_df['avg_rating'].mean(), 2),
        'total_ingredients': len(all_ingredients),
        'cuisines': cuisine_dist,
        'avg_time': round(recipes_df['minutes'].mean(), 1),
        'difficulty_distribution': recipes_df['difficulty_level'].value_counts().to_dict()
    }
    
    return jsonify(stats)

@app.route('/api/generate', methods=['POST', 'OPTIONS'])
def generate_recipe():
    """Generate recipe with Server-Sent Events for streaming"""
    if request.method == 'OPTIONS':
        return '', 204
    
    if coordinator is None:
        return jsonify({'error': 'Coordinator not initialized'}), 500
    
    data = request.json
    ingredients = data.get('ingredients', '')
    max_time = data.get('max_time', 'any')
    difficulty = data.get('difficulty', 'any')
    
    if not ingredients:
        return jsonify({'error': 'No ingredients provided'}), 400
    
    logger.info(f"📝 Generate request: '{ingredients}'")
    
    # Check cache first
    cached_result = recipe_cache.get(ingredients, max_time, difficulty)
    if cached_result:
        logger.info("⚡ Cache HIT")
        
        def serve_cached():
            yield f"data: {json.dumps({'status': 'analyzing', 'message': 'Analyzing your ingredients... 🔍'})}\n\n"
            time.sleep(0.3)
            yield f"data: {json.dumps({'status': 'complete', 'result': cached_result})}\n\n"
        
        response = Response(serve_cached(), mimetype='text/event-stream')
        response.headers['Cache-Control'] = 'no-cache'
        response.headers['X-Accel-Buffering'] = 'no'
        return response
    
    logger.info("🗂️ Cache MISS — processing")
    
    def generate():
        """Stream the generation process"""
        try:
            yield f"data: {json.dumps({'status': 'analyzing', 'message': 'Analyzing your ingredients... 🧪'})}\n\n"
            time.sleep(0.5)
            
            yield f"data: {json.dumps({'status': 'searching', 'message': 'Searching recipes... 🔍'})}\n\n"
            time.sleep(0.5)
            
            yield f"data: {json.dumps({'status': 'generating', 'message': 'Finding best match... 🍳'})}\n\n"
            time.sleep(0.5)
            
            generation_start = time.time()
            result = coordinator.generate_recipes(ingredients, max_time, difficulty)
            generation_time = time.time() - generation_start
            
            if 'error' in result:
                logger.error(f"❗ Generation failed: {result['error']}")
                yield f"data: {json.dumps({'status': 'error', 'message': result['error']})}\n\n"
            else:
                recipe_cache.set(ingredients, result, max_time, difficulty)
                logger.info(f"🍽️ Recipe generated in {generation_time:.2f}s: {result['recipe_name']}")
                yield f"data: {json.dumps({'status': 'complete', 'result': result})}\n\n"
        
        except Exception as e:
            logger.error(f"❗ Generation error: {e}", exc_info=True)
            yield f"data: {json.dumps({'status': 'error', 'message': f'Error: {str(e)}'})}\n\n"
    
    response = Response(generate(), mimetype='text/event-stream')
    response.headers['Cache-Control'] = 'no-cache'
    response.headers['X-Accel-Buffering'] = 'no'
    return response

@app.route('/api/ask', methods=['POST', 'OPTIONS'])
def ask_question():
    """Answer questions about a recipe"""
    if request.method == 'OPTIONS':
        return '', 204
    
    if coordinator is None:
        return jsonify({'error': 'Coordinator not initialized'}), 500
    
    try:
        data = request.json
        question = data.get('question', '')
        recipe_id = data.get('recipe_id')
        
        if not question or not recipe_id:
            return jsonify({'error': 'Question and recipe_id required'}), 400
        
        logger.info(f"💬 Question for recipe {recipe_id}")
        
        start_time = time.time()
        answer = coordinator.answer_question(recipe_id, question)
        answer_time = time.time() - start_time
        
        logger.info(f"🧠 Answer generated in {answer_time:.2f}s")
        
        return jsonify({'answer': answer})
        
    except Exception as e:
        logger.error(f"❗ Ask error: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500

@app.route('/api/search', methods=['POST'])
def search_recipes():
    """Search recipes by ingredients"""
    if coordinator is None:
        return jsonify({'error': 'Coordinator not initialized'}), 500
    
    data = request.json
    query = data.get('query', '')
    n_results = data.get('n_results', 5)
    
    if not query:
        return jsonify({'error': 'No query provided'}), 400
    
    logger.info(f"🔎 Search: '{query}'")
    
    try:
        results = coordinator.search_recipes(query, n_results)
        
        formatted_results = []
        for i in range(len(results['ids'][0])):
            recipe_id = int(results['ids'][0][i])
            recipe = recipes_df[recipes_df['id'] == recipe_id].iloc[0]
            
            formatted_results.append({
                'id': recipe_id,
                'name': recipe['name'],
                'rating': float(recipe['avg_rating']),
                'difficulty': recipe['difficulty_level'],
                'time': int(recipe['minutes']),
                'cuisine': recipe['cuisine']
            })
        
        logger.info(f"📚 Found {len(formatted_results)} results")
        return jsonify({'results': formatted_results})
    
    except Exception as e:
        logger.error(f"❗ Search error: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500

@app.route('/api/recipe/<int:recipe_id>', methods=['GET'])
def get_recipe(recipe_id):
    """Get specific recipe by ID"""
    if recipes_df is None:
        return jsonify({'error': 'Data not loaded'}), 500
    
    recipe = recipes_df[recipes_df['id'] == recipe_id]
    
    if recipe.empty:
        return jsonify({'error': 'Recipe not found'}), 404
    
    recipe = recipe.iloc[0]
    
    result = {
        'id': int(recipe['id']),
        'name': recipe['name'],
        'ingredients': recipe['ingredients_clean'][:15],
        'steps': recipe['steps'][:8],
        'nutrition': {
            'calories': int(recipe['calories']),
            'protein': int(recipe['protein']),
            'fat': int(recipe['fat']),
            'carbs': int(recipe['carbs']),
            'health_score': float(recipe['health_score'])
        },
        'difficulty': recipe['difficulty_level'],
        'time': int(recipe['minutes']),
        'rating': float(recipe['avg_rating']),
        'cuisine': recipe['cuisine']
    }
    
    return jsonify(result)

@app.route('/api/cache/stats', methods=['GET'])
def cache_stats():
    """Get cache statistics"""
    stats = recipe_cache.get_stats()
    logger.info(f"📊 Cache stats: {stats}")
    return jsonify(stats)

@app.route('/api/cache/clear', methods=['POST'])
def clear_cache():
    """Clear the cache"""
    old_size = len(recipe_cache)
    recipe_cache.clear()
    logger.info(f"🧹 Cache cleared ({old_size} items removed)")
    return jsonify({'message': f'Cache cleared ({old_size} items removed)'})

@app.route('/api/agents/stats', methods=['GET'])
def agent_stats():
    """Get agent statistics (NEW)"""
    if coordinator is None:
        return jsonify({'error': 'Coordinator not initialized'}), 500
    
    stats = coordinator.get_stats()
    return jsonify(stats)

@app.route('/api/similar/<int:recipe_id>', methods=['GET'])
def get_similar_recipes(recipe_id):
    """Get similar recipes using ML recommender"""
    if coordinator is None:
        return jsonify({'error': 'Coordinator not initialized'}), 500
    
    n_recommendations = request.args.get('n', default=5, type=int)
    
    logger.info(f"🔁 Similar recipes request for {recipe_id}")
    
    try:
        similar = coordinator.get_similar_recipes(recipe_id, n_recommendations)
        
        logger.info(f"👍 Found {len(similar)} similar recipes")
        return jsonify({'similar_recipes': similar})
        
    except Exception as e:
        logger.error(f"❗ Error: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500

@app.route('/api/substitute', methods=['POST'])
def find_substitutes():
    """Find ingredient substitutes using ML model"""
    if coordinator is None:
        return jsonify({'error': 'Coordinator not initialized'}), 500
    
    data = request.json
    ingredient = data.get('ingredient', '')
    recipe_ingredients = data.get('recipe_ingredients', [])
    n_substitutes = data.get('n', 5)
    
    if not ingredient:
        return jsonify({'error': 'No ingredient provided'}), 400
    
    logger.info(f"🔄 Substitution request: {ingredient}")
    
    try:
        substitutes = coordinator.find_substitutes(
            ingredient,
            recipe_ingredients=recipe_ingredients,
            n_substitutes=n_substitutes
        )
        
        logger.info(f"🍥 Found {len(substitutes)} substitutes")
        return jsonify({'substitutes': substitutes})
        
    except Exception as e:
        logger.error(f"❗ Error: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500

@app.route('/api/ml/stats', methods=['GET'])
def ml_stats():
    """Get ML model statistics"""
    if coordinator is None:
        return jsonify({'error': 'Coordinator not initialized'}), 500
    
    stats = coordinator.get_stats()
    ml_stats = {
        'recommender': stats.get('ml_recommender', {}),
        'substitution': stats.get('ml_substitution', {})
    }
    
    return jsonify(ml_stats)

if __name__ == '__main__':
    if load_data():
        logger.info("=" * 60)
        logger.info("🌐 Backend running at http://127.0.0.1:5000")
        logger.info("📍 API Endpoints:")
        logger.info("   • GET  /api/health          → Health check")
        logger.info("   • GET  /api/stats           → Dataset statistics")
        logger.info("   • POST /api/generate        → Generate recipes")
        logger.info("   • POST /api/ask             → Recipe Q&A")
        logger.info("   • POST /api/search          → Search recipes")
        logger.info("   • GET  /api/recipe/<id>     → Recipe by ID")
        logger.info("   • GET  /api/similar/<id>    → Similar recipes")
        logger.info("   • POST /api/substitute      → Ingredient substitutes")
        logger.info("   • GET  /api/ml/stats        → ML stats")
        logger.info("   • GET  /api/cache/stats     → Cache stats")
        logger.info("   • POST /api/cache/clear     → Clear cache")
        logger.info("   • GET  /api/agents/stats    → Agent stats")
        logger.info("=" * 60)
        
        app.run(debug=False, port=5000, host='127.0.0.1', threaded=True)
    else:
        print("❗ Failed to start backend.")
