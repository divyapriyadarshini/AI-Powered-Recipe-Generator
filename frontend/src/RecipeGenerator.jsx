import React, { useState, useEffect, useRef } from 'react';
import { Search, Plus, X, Loader2, AlertCircle, Clock, Star, ChefHat, Send, Shuffle, MessageCircle } from 'lucide-react';

export default function RecipeGenerator() {
  const [ingredients, setIngredients] = useState([]);
  const [inputValue, setInputValue] = useState('');
  const [generating, setGenerating] = useState(false);
  const [currentStatus, setCurrentStatus] = useState('');
  const [recipe, setRecipe] = useState(null);
  const [stats, setStats] = useState(null);
  const [error, setError] = useState('');
  const [maxTime, setMaxTime] = useState('any');
  const [difficulty, setDifficulty] = useState('any');
  const [question, setQuestion] = useState('');
  const [chatMessages, setChatMessages] = useState([]);
  const [askingQuestion, setAskingQuestion] = useState(false);
  const [allRecipes, setAllRecipes] = useState([]);
  const [currentRecipeIndex, setCurrentRecipeIndex] = useState(0);
  const [similarRecipes, setSimilarRecipes] = useState([]);
  const [showSimilar, setShowSimilar] = useState(false);
  const [loadingSimilar, setLoadingSimilar] = useState(false);
  const [substitutes, setSubstitutes] = useState({});
  const [selectedIngredient, setSelectedIngredient] = useState(null);
  const [loadingSubstitutes, setLoadingSubstitutes] = useState(false);
  const [loadingRecipe, setLoadingRecipe] = useState(false);
  const [chatOpen, setChatOpen] = useState(false);
  
  const chatMessagesEndRef = useRef(null);
  const errorTimeoutRef = useRef(null);

  const API_URL = 'http://127.0.0.1:5000/api';

  const popularIngredients = [
    'chicken', 'rice', 'tomato', 'onion', 'garlic', 'pasta', 
    'cheese', 'potato', 'egg', 'butter', 'flour', 'milk',
    'beef', 'carrot', 'spinach', 'mushroom'
  ];

  // Auto-scroll chat to bottom
  useEffect(() => {
    if (chatMessagesEndRef.current) {
      chatMessagesEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [chatMessages]);

  // Auto-dismiss errors after 5 seconds
  useEffect(() => {
    if (error) {
      if (errorTimeoutRef.current) {
        clearTimeout(errorTimeoutRef.current);
      }
      errorTimeoutRef.current = setTimeout(() => {
        setError('');
      }, 5000);
    }
    return () => {
      if (errorTimeoutRef.current) {
        clearTimeout(errorTimeoutRef.current);
      }
    };
  }, [error]);

  useEffect(() => {
    document.title = 'Recipe Generator';
    
    // Load stats from cache or fetch
    const cachedStats = localStorage.getItem('recipeStats');
    const cacheTime = localStorage.getItem('recipeStatsTime');
    const now = Date.now();
    
    if (cachedStats && cacheTime && (now - parseInt(cacheTime)) < 3600000) { // 1 hour cache
      setStats(JSON.parse(cachedStats));
    } else {
      fetch(`${API_URL}/stats`)
        .then(res => res.json())
        .then(data => {
          setStats(data);
          localStorage.setItem('recipeStats', JSON.stringify(data));
          localStorage.setItem('recipeStatsTime', now.toString());
        })
        .catch(err => console.error('Error loading stats:', err));
    }

    const handleKeyDown = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'g') {
        e.preventDefault();
        if (ingredients.length > 0) generateRecipe();
      }
      if (e.key === 'Escape' && chatOpen) {
        setChatOpen(false);
      }
    };
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [ingredients, chatOpen]);

  const addIngredient = (ing) => {
    const trimmed = ing?.toLowerCase().trim();
    if (trimmed && !ingredients.includes(trimmed)) {
      if (trimmed.length < 2) {
        setError('Ingredient name must be at least 2 characters');
        return;
      }
      setIngredients([...ingredients, trimmed]);
      setInputValue('');
      setError('');
    } else if (ingredients.includes(trimmed)) {
      setError('Ingredient already added');
    }
  };

  const removeIngredient = (ing) => {
    setIngredients(ingredients.filter(i => i !== ing));
  };

  const clearAllIngredients = () => {
    setIngredients([]);
    setError('');
  };

  const addRandomIngredients = () => {
    const available = popularIngredients.filter(ing => !ingredients.includes(ing));
    const random = available.sort(() => 0.5 - Math.random()).slice(0, 3);
    setIngredients([...ingredients, ...random]);
  };

  const generateRecipe = async () => {
    if (ingredients.length === 0) {
      setError('Please add at least one ingredient');
      return;
    }

    setGenerating(true);
    setRecipe(null);
    setError('');
    setChatMessages([]);
    setSimilarRecipes([]);
    setShowSimilar(false);
    setSubstitutes({});
    setSelectedIngredient(null);
    
    try {
      const response = await fetch(`${API_URL}/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          ingredients: ingredients.join(', '),
          max_time: maxTime,
          difficulty: difficulty
        })
      });

      const reader = response.body.getReader();
      const decoder = new TextDecoder();

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = JSON.parse(line.slice(6));
            
            if (data.status === 'complete') {
              const recipesArray = [data.result];
              if (data.result.alternatives && Array.isArray(data.result.alternatives)) {
                recipesArray.push(...data.result.alternatives);
              }
              
              setRecipe(data.result);
              setAllRecipes(recipesArray);
              setCurrentRecipeIndex(0);
              setCurrentStatus('');
            } else if (data.status === 'error') {
              setError(data.message);
              setCurrentStatus('');
            } else {
              setCurrentStatus(data.message);
            }
          }
        }
      }
    } catch (err) {
      setError('Connection error. Make sure the backend is running.');
      console.error('Error:', err);
    } finally {
      setGenerating(false);
    }
  };

  const askChatQuestion = async () => {
    if (!question.trim() || !recipe || !recipe.recipe_id) return;

    const userQuestion = question;
    setQuestion('');
    setChatMessages(prev => [...prev, { type: 'user', text: userQuestion }]);
    setAskingQuestion(true);

    try {
      const response = await fetch(`${API_URL}/ask`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          recipe_id: recipe.recipe_id,
          question: userQuestion
        })
      });

      const data = await response.json();
      setChatMessages(prev => [...prev, { 
        type: 'ai', 
        text: data.answer || data.error || 'No response received' 
      }]);
    } catch (err) {
      setChatMessages(prev => [...prev, { 
        type: 'ai', 
        text: `Error: ${err.message}. Unable to connect.` 
      }]);
    } finally {
      setAskingQuestion(false);
    }
  };

  const loadAlternativeRecipe = (index) => {
    if (allRecipes && allRecipes[index]) {
      setRecipe(allRecipes[index]);
      setCurrentRecipeIndex(index);
      setChatMessages([]);
      setSimilarRecipes([]);
      setShowSimilar(false);
      setSubstitutes({});
      setSelectedIngredient(null);
    }
  };

  const fetchSimilarRecipes = async (recipeId) => {
    setLoadingSimilar(true);
    try {
      const response = await fetch(`${API_URL}/similar/${recipeId}?n=5`);
      const data = await response.json();
      if (data.similar_recipes) {
        setSimilarRecipes(data.similar_recipes);
        setShowSimilar(true);
      }
    } catch (err) {
      console.error('Error:', err);
    } finally {
      setLoadingSimilar(false);
    }
  };

  const fetchSubstitute = async (ingredient) => {
    setLoadingSubstitutes(true);
    setSelectedIngredient(ingredient);
    
    try {
      const response = await fetch(`${API_URL}/substitute`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ingredient: ingredient,
          recipe_ingredients: recipe.ingredients,
          n: 5
        })
      });
      
      const data = await response.json();
      if (data.substitutes) {
        setSubstitutes({ ...substitutes, [ingredient]: data.substitutes });
      }
    } catch (err) {
      console.error('Error:', err);
    } finally {
      setLoadingSubstitutes(false);
    }
  };

  const loadSimilarRecipe = async (recipeId) => {
    setError('');
    setLoadingRecipe(true);
    
    try {
      const response = await fetch(`${API_URL}/recipe/${recipeId}`);
      if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
      
      const data = await response.json();
      
      let formattedInstructions = '';
      if (Array.isArray(data.steps)) {
        formattedInstructions = data.steps.map((step, i) => `${i + 1}. ${step}`).join('\n');
      } else if (typeof data.steps === 'string') {
        formattedInstructions = data.steps;
      } else if (data.instructions) {
        formattedInstructions = data.instructions;
      }
      
      const formattedRecipe = {
        recipe_id: data.id || recipeId,
        recipe_name: data.name,
        ingredients: Array.isArray(data.ingredients) ? data.ingredients : [],
        instructions: formattedInstructions,
        nutrition: data.nutrition || { calories: 0, protein: 0, fat: 0, carbs: 0 },
        difficulty: data.difficulty || 'Medium',
        estimated_time: data.time || 30,
        rating: data.rating || 0,
        cuisine: data.cuisine || 'Various'
      };
      
      setRecipe(formattedRecipe);
      setAllRecipes([formattedRecipe]);
      setCurrentRecipeIndex(0);
      setChatMessages([]);
      setSimilarRecipes([]);
      setShowSimilar(false);
      setSubstitutes({});
      setSelectedIngredient(null);
      
    } catch (err) {
      setError(`Failed to load recipe: ${err.message}`);
    } finally {
      setLoadingRecipe(false);
    }
  };

  return (
    <div style={{ minHeight: '100vh', backgroundColor: '#faf8f5', fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif' }}>
      {/* Header - Redesigned */}
      <header style={{ 
        position: 'sticky', 
        top: 0, 
        zIndex: 40, 
        background: 'linear-gradient(135deg, rgba(250, 248, 245, 0.95) 0%, rgba(245, 242, 235, 0.95) 100%)',
        backdropFilter: 'blur(12px)', 
        borderBottom: '1px solid rgba(26, 35, 50, 0.08)',
        boxShadow: '0 1px 3px rgba(0,0,0,0.03)'
      }} role="banner">
        <div style={{ maxWidth: '1600px', margin: '0 auto', padding: '24px 32px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '20px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
            <div 
              style={{ 
                width: '52px', 
                height: '52px', 
                background: 'linear-gradient(135deg, #1a2332 0%, #2a3744 100%)',
                borderRadius: '14px', 
                display: 'flex', 
                alignItems: 'center', 
                justifyContent: 'center',
                boxShadow: '0 4px 12px rgba(26, 35, 50, 0.15), 0 0 0 3px rgba(26, 35, 50, 0.05)',
                animation: 'logoGlow 3s ease-in-out infinite',
                cursor: 'pointer',
                transition: 'transform 0.2s ease'
              }} 
              aria-label="Recipe Generator Logo"
              onMouseEnter={(e) => e.currentTarget.style.transform = 'scale(1.05) rotate(5deg)'}
              onMouseLeave={(e) => e.currentTarget.style.transform = 'scale(1) rotate(0deg)'}
            >
              <ChefHat style={{ width: '28px', height: '28px', color: 'white' }} aria-hidden="true" />
            </div>
            <div>
              <h1 style={{ 
                fontSize: '28px', 
                fontWeight: 700, 
                background: 'linear-gradient(135deg, #1a2332 0%, #334155 100%)',
                WebkitBackgroundClip: 'text',
                WebkitTextFillColor: 'transparent',
                backgroundClip: 'text',
                margin: 0, 
                letterSpacing: '-0.02em',
                lineHeight: 1.2
              }}>
                Recipe Generator
              </h1>
              <p style={{ 
                fontSize: '14px', 
                color: '#64748b', 
                margin: '4px 0 0 0',
                fontWeight: 500,
                letterSpacing: '0.01em'
              }}>
                Your AI sous chef • 2M+ recipes at your fingertips
              </p>
            </div>
          </div>
          
          {stats && (
            <div className="stats-display" style={{ display: 'flex', gap: '16px', alignItems: 'center' }} role="status" aria-label="Statistics">
              {/* Recipes Stat Card */}
              <div style={{
                display: 'flex',
                alignItems: 'center',
                gap: '12px',
                padding: '12px 20px',
                background: 'linear-gradient(135deg, rgba(139, 115, 85, 0.08) 0%, rgba(139, 115, 85, 0.04) 100%)',
                border: '1px solid rgba(139, 115, 85, 0.15)',
                borderRadius: '12px',
                transition: 'all 0.2s ease',
                cursor: 'default'
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.transform = 'translateY(-2px)';
                e.currentTarget.style.boxShadow = '0 4px 12px rgba(139, 115, 85, 0.1)';
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.transform = 'translateY(0)';
                e.currentTarget.style.boxShadow = 'none';
              }}
              >
                <div style={{
                  width: '36px',
                  height: '36px',
                  background: 'linear-gradient(135deg, #8b7355 0%, #9d8366 100%)',
                  borderRadius: '10px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  boxShadow: '0 2px 8px rgba(139, 115, 85, 0.2)'
                }}>
                  <ChefHat style={{ width: '20px', height: '20px', color: 'white' }} />
                </div>
                <div>
                  <div style={{ fontSize: '20px', fontWeight: 700, color: '#1a2332', lineHeight: 1 }}>
                    {stats.total_recipes?.toLocaleString()}
                  </div>
                  <div style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em', marginTop: '2px', fontWeight: 600 }}>
                    Recipes
                  </div>
                </div>
              </div>

              {/* Rating Stat Card */}
              <div style={{
                display: 'flex',
                alignItems: 'center',
                gap: '12px',
                padding: '12px 20px',
                background: 'linear-gradient(135deg, rgba(251, 191, 36, 0.12) 0%, rgba(251, 191, 36, 0.05) 100%)',
                border: '1px solid rgba(251, 191, 36, 0.2)',
                borderRadius: '12px',
                transition: 'all 0.2s ease',
                cursor: 'default'
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.transform = 'translateY(-2px)';
                e.currentTarget.style.boxShadow = '0 4px 12px rgba(251, 191, 36, 0.15)';
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.transform = 'translateY(0)';
                e.currentTarget.style.boxShadow = 'none';
              }}
              >
                <div style={{
                  width: '36px',
                  height: '36px',
                  background: 'linear-gradient(135deg, #fbbf24 0%, #f59e0b 100%)',
                  borderRadius: '10px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  boxShadow: '0 2px 8px rgba(251, 191, 36, 0.3)'
                }}>
                  <Star style={{ width: '20px', height: '20px', color: 'white', fill: 'white' }} />
                </div>
                <div>
                  <div style={{ fontSize: '20px', fontWeight: 700, color: '#1a2332', lineHeight: 1 }}>
                    {stats.avg_rating}<span style={{ fontSize: '14px', color: '#64748b' }}>/5</span>
                  </div>
                  <div style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em', marginTop: '2px', fontWeight: 600 }}>
                    Rating
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </header>

      {/* Main Layout */}
      <div className="main-layout" style={{ maxWidth: '1600px', margin: '0 auto', padding: '32px 24px', display: 'flex', gap: '32px', height: 'calc(100vh - 180px)' }}>
        {/* Left Panel - With scrollable area */}
        <div className="left-panel" style={{ width: '380px', flexShrink: 0, minWidth: 0, overflowY: 'auto' }}>
          <div style={{ backgroundColor: '#faf9f5', border: '1px solid rgba(26, 35, 50, 0.12)', borderRadius: '16px', padding: '28px 20px', minHeight: '100%', boxShadow: '0 1px 3px rgba(0,0,0,0.05)', display: 'flex', flexDirection: 'column' }}>
            
            {/* Header with counter */}
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '24px' }}>
              <h2 style={{ fontSize: '20px', fontWeight: 600, color: '#1a2332', margin: 0 }}>Ingredients</h2>
              {ingredients.length > 0 && (
                <span style={{ fontSize: '13px', fontWeight: 500, color: '#3d4f5c', backgroundColor: 'rgba(26, 35, 50, 0.08)', padding: '6px 12px', borderRadius: '20px' }} aria-label={`${ingredients.length} ingredients selected`}>
                  {ingredients.length} selected
                </span>
              )}
            </div>

            {/* Error Message with close button */}
            {error && (
              <div style={{ 
                marginBottom: '20px', 
                padding: '14px 16px', 
                backgroundColor: '#fef2f2', 
                border: '1px solid #fecaca', 
                borderRadius: '10px', 
                display: 'flex', 
                gap: '10px',
                alignItems: 'center',
                animation: 'slideIn 0.3s ease-out'
              }} role="alert" aria-live="assertive">
                <AlertCircle style={{ width: '16px', height: '16px', color: '#dc2626', flexShrink: 0 }} aria-hidden="true" />
                <p style={{ fontSize: '13px', color: '#dc2626', margin: 0, lineHeight: 1.4, flex: 1 }}>{error}</p>
                <button
                  onClick={() => setError('')}
                  style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#dc2626', padding: '4px' }}
                  aria-label="Dismiss error"
                >
                  <X style={{ width: '14px', height: '14px' }} />
                </button>
              </div>
            )}

            {/* Input Section */}
            <div style={{ display: 'flex', gap: '10px', marginBottom: '24px' }}>
              <input
                type="text"
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                onKeyPress={(e) => {
                  if (e.key === 'Enter') {
                    e.preventDefault();
                    addIngredient(inputValue);
                  }
                }}
                placeholder="Queries or Add Ingredients ..."
                aria-label="Add any queries or ingredient"
                style={{ 
                  flex: 1, 
                  padding: '14px 16px',
                  border: '2px solid rgba(26, 35, 50, 0.15)', 
                  borderRadius: '10px', 
                  fontSize: '15px', 
                  outline: 'none', 
                  color: '#1a2332', 
                  backgroundColor: '#faf8f5',
                  transition: 'border-color 0.2s ease'
                }}
                onFocus={(e) => e.target.style.borderColor = '#1a2332'}
                onBlur={(e) => e.target.style.borderColor = 'rgba(26, 35, 50, 0.15)'}
              />
              <button
                onClick={() => addIngredient(inputValue)}
                disabled={!inputValue.trim()}
                aria-label="Add ingredient to list"
                style={{ 
                  backgroundColor: inputValue.trim() ? '#1a2332' : 'rgba(26, 35, 50, 0.3)', 
                  color: 'white', 
                  padding: '14px 24px', 
                  borderRadius: '10px', 
                  border: 'none', 
                  fontSize: '15px', 
                  fontWeight: 500, 
                  cursor: inputValue.trim() ? 'pointer' : 'not-allowed',
                  transition: 'background-color 0.2s ease'
                }}
              >
                Add
              </button>
            </div>

            {/* Selected Ingredients - Scrollable with max height */}
            {ingredients.length > 0 ? (
              <div style={{ marginBottom: '28px', animation: 'fadeIn 0.3s ease-out' }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '16px' }}>
                  <p style={{ fontSize: '12px', textTransform: 'uppercase', letterSpacing: '0.05em', color: '#3d4f5c', fontWeight: 600, margin: 0 }}>Selected</p>
                  <div style={{ display: 'flex', gap: '8px' }}>
                    <button
                      onClick={clearAllIngredients}
                      aria-label="Clear all ingredients"
                      style={{ fontSize: '12px', color: '#3d4f5c', backgroundColor: 'transparent', border: '1px solid rgba(26, 35, 50, 0.15)', padding: '6px 12px', borderRadius: '6px', cursor: 'pointer' }}
                    >
                      Clear All
                    </button>
                    {ingredients.length < 8 && (
                      <button
                        onClick={addRandomIngredients}
                        aria-label="Add random ingredients"
                        style={{ fontSize: '12px', color: '#3d4f5c', backgroundColor: 'transparent', border: '1px solid rgba(26, 35, 50, 0.15)', padding: '6px 12px', borderRadius: '6px', cursor: 'pointer' }}
                      >
                        + Random
                      </button>
                    )}
                  </div>
                </div>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '12px', maxHeight: '200px', overflowY: 'auto', paddingRight: '4px' }}>
                  {ingredients.map((ing, i) => (
                    <span key={i} style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', padding: '10px 14px', backgroundColor: 'rgba(26, 35, 50, 0.06)', color: '#1a2332', border: '1px solid rgba(26, 35, 50, 0.12)', borderRadius: '10px', fontSize: '14px', animation: 'fadeInUp 0.2s ease-out' }}>
                      {ing}
                      <X 
                        onClick={() => removeIngredient(ing)} 
                        onKeyPress={(e) => e.key === 'Enter' && removeIngredient(ing)}
                        tabIndex={0}
                        role="button"
                        aria-label={`Remove ${ing}`}
                        style={{ width: '16px', height: '16px', color: '#3d4f5c', cursor: 'pointer' }} 
                      />
                    </span>
                  ))}
                </div>
              </div>
            ) : (
              <div style={{ marginBottom: '28px', padding: '20px', textAlign: 'center', backgroundColor: 'rgba(26, 35, 50, 0.03)', borderRadius: '10px', border: '1px dashed rgba(26, 35, 50, 0.15)' }}>
                <p style={{ fontSize: '13px', color: '#3d4f5c', margin: 0 }}>No ingredients selected yet</p>
              </div>
            )}

            {/* Suggestions */}
            <div style={{ marginBottom: '28px' }}>
              <p style={{ fontSize: '12px', textTransform: 'uppercase', letterSpacing: '0.05em', color: '#3d4f5c', fontWeight: 600, marginBottom: '16px' }}>Suggestions</p>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                {popularIngredients.filter(ing => !ingredients.includes(ing)).slice(0, 8).map((ing, i) => (
                  <button
                    key={i}
                    onClick={() => addIngredient(ing)}
                    style={{ padding: '10px 14px', backgroundColor: 'white', border: '1px solid rgba(26, 35, 50, 0.15)', color: '#3d4f5c', borderRadius: '8px', fontSize: '14px', cursor: 'pointer', transition: 'all 0.2s ease' }}
                    onMouseEnter={(e) => e.target.style.backgroundColor = 'rgba(26, 35, 50, 0.04)'}
                    onMouseLeave={(e) => e.target.style.backgroundColor = 'white'}
                  >
                    {ing}
                  </button>
                ))}
              </div>
            </div>

            {/* Filters */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px', marginBottom: '28px' }}>
              <div>
                <label style={{ display: 'block', fontSize: '12px', textTransform: 'uppercase', letterSpacing: '0.05em', color: '#3d4f5c', fontWeight: 600, marginBottom: '8px' }}>Max Time</label>
                <select
                  value={maxTime}
                  onChange={(e) => setMaxTime(e.target.value)}
                  style={{ width: '100%', padding: '12px 14px', border: '1px solid rgba(26, 35, 50, 0.15)', borderRadius: '8px', fontSize: '14px', outline: 'none', color: '#1a2332', backgroundColor: '#faf8f5' }}
                >
                  <option value="any">Any time</option>
                  <option value="30">Under 30 min</option>
                  <option value="60">Under 1 hour</option>
                  <option value="120">Under 2 hours</option>
                </select>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '12px', textTransform: 'uppercase', letterSpacing: '0.05em', color: '#3d4f5c', fontWeight: 600, marginBottom: '8px' }}>Difficulty</label>
                <select
                  value={difficulty}
                  onChange={(e) => setDifficulty(e.target.value)}
                  style={{ width: '100%', padding: '12px 14px', border: '1px solid rgba(26, 35, 50, 0.15)', borderRadius: '8px', fontSize: '14px', outline: 'none', color: '#1a2332', backgroundColor: '#faf8f5' }}
                >
                  <option value="any">Any difficulty</option>
                  <option value="Easy">Easy</option>
                  <option value="Medium">Medium</option>
                  <option value="Hard">Hard</option>
                </select>
              </div>
            </div>

            {/* Generate Button - Better overflow handling */}
            <div style={{ marginTop: 'auto', paddingTop: '16px' }}>
              <button
                onClick={generateRecipe}
                disabled={ingredients.length === 0 || generating}
                style={{ 
                  width: '100%', 
                  backgroundColor: '#1a2332', 
                  color: 'white', 
                  padding: '16px 20px',
                  borderRadius: '12px', 
                  border: 'none', 
                  fontSize: '16px', 
                  fontWeight: 600, 
                  cursor: ingredients.length === 0 || generating ? 'not-allowed' : 'pointer', 
                  opacity: ingredients.length === 0 || generating ? 0.5 : 1, 
                  display: 'flex', 
                  alignItems: 'center', 
                  justifyContent: 'center', 
                  gap: '12px',
                  minHeight: '56px',
                  maxHeight: '56px',
                  overflow: 'hidden'
                }}
              >
                {generating ? (
                  <>
                    <Loader2 style={{ width: '20px', height: '20px', animation: 'spin 1s linear infinite', flexShrink: 0 }} />
                    <span style={{ whiteSpace: 'nowrap' }}>Generating...</span>
                  </>
                ) : (
                  'Generate Recipe'
                )}
              </button>
              <div style={{ fontSize: '11px', color: 'rgba(61, 79, 92, 0.6)', textAlign: 'center', marginTop: '12px' }}>
                Press Enter to add • Ctrl+G to generate
              </div>
            </div>
          </div>
        </div>

        {/* Right Panel */}
        <div className="right-panel" style={{ flex: 1, overflowY: 'auto' }}>
          {!recipe && !generating && (
            <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', backgroundColor: '#faf9f5', border: '1px solid rgba(26, 35, 50, 0.12)', borderRadius: '16px', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
              <div style={{ textAlign: 'center', padding: '40px' }}>
                <div style={{ width: '80px', height: '80px', backgroundColor: 'rgba(26, 35, 50, 0.06)', borderRadius: '16px', display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 24px' }}>
                  <ChefHat style={{ width: '40px', height: '40px', color: 'rgba(26, 35, 50, 0.3)' }} />
                </div>
                <h3 style={{ fontSize: '20px', fontWeight: 600, color: '#1a2332', marginBottom: '8px' }}>What's in your kitchen?</h3>
                <p style={{ fontSize: '14px', color: '#3d4f5c', margin: 0, lineHeight: 1.5 }}>
                  Add some ingredients and I'll find the perfect recipe for you
                </p>
              </div>
            </div>
          )}

          {generating && (
            <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', backgroundColor: '#faf9f5', border: '1px solid rgba(26, 35, 50, 0.12)', borderRadius: '16px', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
              <div style={{ textAlign: 'center' }}>
                <div style={{ position: 'relative', width: '64px', height: '64px', margin: '0 auto 20px' }}>
                  <Loader2 style={{ width: '64px', height: '64px', color: '#1a2332', animation: 'spin 1s linear infinite' }} />
                </div>
                <h3 style={{ fontSize: '20px', fontWeight: 600, color: '#1a2332', marginBottom: '8px' }}>Generating Recipe</h3>
                <p style={{ fontSize: '14px', color: '#3d4f5c', margin: 0 }}>{currentStatus}</p>
              </div>
            </div>
          )}

          {recipe && !generating && (
            <div style={{ backgroundColor: '#faf9f5', border: '1px solid rgba(26, 35, 50, 0.12)', borderRadius: '16px', overflow: 'hidden', position: 'relative', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
              {loadingRecipe && (
                <div style={{ position: 'absolute', inset: 0, backgroundColor: 'rgba(255, 255, 255, 0.95)', zIndex: 50, display: 'flex', alignItems: 'center', justifyContent: 'center', borderRadius: '16px' }}>
                  <div style={{ textAlign: 'center' }}>
                    <Loader2 style={{ width: '40px', height: '40px', color: '#1a2332', margin: '0 auto 12px', animation: 'spin 1s linear infinite' }} />
                    <p style={{ fontSize: '14px', color: '#3d4f5c', margin: 0 }}>Loading recipe...</p>
                  </div>
                </div>
              )}
              
              {/* Recipe Header - Better contrast #334155 */}
              <div style={{ padding: '24px 32px', backgroundColor: '#334155' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '16px' }}>
                  <h2 style={{ fontSize: '24px', fontWeight: 600, color: 'white', margin: 0, flex: 1, lineHeight: 1.3 }}>{recipe.recipe_name}</h2>
                  {allRecipes.length > 1 && (
                    <button
                      onClick={() => loadAlternativeRecipe((currentRecipeIndex + 1) % allRecipes.length)}
                      aria-label={`View alternative recipe ${currentRecipeIndex + 2} of ${allRecipes.length}`}
                      style={{ backgroundColor: 'rgba(255, 255, 255, 0.15)', color: 'white', border: '2px solid rgba(255, 255, 255, 0.25)', padding: '8px 12px', borderRadius: '8px', fontSize: '14px', fontWeight: 500, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '8px' }}
                    >
                      <Shuffle style={{ width: '16px', height: '16px' }} aria-hidden="true" />
                      <span>Alt {currentRecipeIndex + 1}/{allRecipes.length}</span>
                    </button>
                  )}
                </div>
                <div style={{ display: 'flex', gap: '16px', fontSize: '14px', color: 'rgba(255, 255, 255, 0.9)' }} role="list" aria-label="Recipe details">
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <Star style={{ width: '16px', height: '16px' }} aria-hidden="true" />
                    <span>{recipe.rating}/5</span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <Clock style={{ width: '16px', height: '16px' }} aria-hidden="true" />
                    <span>{recipe.estimated_time} min</span>
                  </div>
                  <div>{recipe.difficulty}</div>
                  <div>{recipe.cuisine}</div>
                </div>
              </div>

              {/* Recipe Content */}
              <div style={{ padding: '32px' }}>
                {/* Ingredients */}
                <div style={{ marginBottom: '40px' }}>
                  <h3 style={{ fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.05em', color: '#3d4f5c', fontWeight: 600, marginBottom: '20px' }}>Ingredients</h3>
                  {recipe.ingredients.map((ing, i) => (
                    <div key={i} style={{ borderBottom: '1px solid rgba(26, 35, 50, 0.08)', paddingTop: '12px', paddingBottom: '12px' }}>
                      <div 
                        style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }} 
                        onMouseEnter={(e) => {
                          const button = e.currentTarget.querySelector('button');
                          if (button) button.style.opacity = 1;
                        }}
                        onMouseLeave={(e) => {
                          const button = e.currentTarget.querySelector('button');
                          if (button) button.style.opacity = 0;
                        }}
                      >
                        <span style={{ color: '#1a2332' }}>{ing}</span>
                        <button
                          onClick={() => fetchSubstitute(ing)}
                          disabled={loadingSubstitutes && selectedIngredient === ing}
                          style={{ fontSize: '12px', fontWeight: 500, color: '#3d4f5c', background: 'none', border: 'none', cursor: 'pointer', opacity: 0, transition: 'opacity 0.2s' }}
                        >
                          {loadingSubstitutes && selectedIngredient === ing ? (
                            <Loader2 style={{ width: '12px', height: '12px', animation: 'spin 1s linear infinite' }} />
                          ) : (
                            'Find substitute'
                          )}
                        </button>
                      </div>
                      {substitutes[ing] && (
                        <div style={{ marginLeft: '16px', marginTop: '8px', padding: '12px', backgroundColor: 'rgba(139, 115, 85, 0.06)', border: '1px solid rgba(139, 115, 85, 0.15)', borderRadius: '8px' }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                            <span style={{ fontSize: '12px', color: '#3d4f5c', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em' }}>Substitutes</span>
                            <button
                              onClick={(e) => {
                                e.stopPropagation();
                                setSubstitutes({ ...substitutes, [ing]: null });
                              }}
                              style={{ background: 'rgba(26, 35, 50, 0.08)', border: 'none', cursor: 'pointer', color: '#3d4f5c', padding: '6px', borderRadius: '6px', display: 'flex', alignItems: 'center', transition: 'background 0.2s' }}
                              aria-label="Close substitutes"
                              onMouseEnter={(e) => e.currentTarget.style.background = 'rgba(26, 35, 50, 0.15)'}
                              onMouseLeave={(e) => e.currentTarget.style.background = 'rgba(26, 35, 50, 0.08)'}
                            >
                              <X style={{ width: '14px', height: '14px' }} />
                            </button>
                          </div>
                          {substitutes[ing].map((sub, idx) => (
                            <div key={idx} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '14px', padding: '8px 12px', backgroundColor: 'rgba(26, 35, 50, 0.04)', borderRadius: '8px', marginBottom: '4px' }}>
                              <span style={{ color: '#1a2332' }}>{sub.ingredient}</span>
                              <span style={{ fontSize: '12px', color: '#3d4f5c' }}>{Math.round(sub.similarity_score * 100)}%</span>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                </div>

                {/* Nutrition */}
                <div style={{ marginBottom: '40px' }}>
                  <h3 style={{ fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.05em', color: '#3d4f5c', fontWeight: 600, marginBottom: '20px' }}>Nutrition</h3>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px' }}>
                    {[
                      { label: 'Calories', value: recipe.nutrition.calories },
                      { label: 'Protein', value: `${recipe.nutrition.protein}g` },
                      { label: 'Fat', value: `${recipe.nutrition.fat}g` },
                      { label: 'Carbs', value: `${recipe.nutrition.carbs}g` }
                    ].map((item, i) => (
                      <div key={i} style={{ textAlign: 'center', padding: '16px', backgroundColor: 'rgba(139, 115, 85, 0.08)', border: '1px solid rgba(139, 115, 85, 0.15)', borderRadius: '8px' }}>
                        <div style={{ fontSize: '12px', color: '#3d4f5c', marginBottom: '6px' }}>{item.label}</div>
                        <div style={{ fontSize: '20px', fontWeight: 600, color: '#1a2332' }}>{item.value}</div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Instructions */}
                <div style={{ marginBottom: '40px' }}>
                  <h3 style={{ fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.05em', color: '#3d4f5c', fontWeight: 600, marginBottom: '20px' }}>Instructions</h3>
                  <div style={{ whiteSpace: 'pre-line', lineHeight: 1.7, fontSize: '16px', color: '#1a2332' }}>
                    {recipe.instructions}
                  </div>
                </div>

                {/* Similar Recipes */}
                <div style={{ paddingTop: '24px', borderTop: '1px solid rgba(26, 35, 50, 0.12)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '20px' }}>
                    <h3 style={{ fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.05em', color: '#3d4f5c', fontWeight: 600 }}>Similar Recipes</h3>
                    {!showSimilar && (
                      <button
                        onClick={() => fetchSimilarRecipes(recipe.recipe_id)}
                        disabled={loadingSimilar}
                        style={{ fontSize: '14px', fontWeight: 500, color: '#3d4f5c', background: 'none', border: 'none', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '8px' }}
                      >
                        {loadingSimilar ? (
                          <>
                            <Loader2 style={{ width: '16px', height: '16px', animation: 'spin 1s linear infinite' }} />
                            Loading...
                          </>
                        ) : (
                          <>
                            <Search style={{ width: '16px', height: '16px' }} />
                            Find similar
                          </>
                        )}
                      </button>
                    )}
                  </div>
                  
                  {showSimilar && similarRecipes.length > 0 && (
                    <div>
                      {similarRecipes.map((similar, idx) => (
                        <div
                          key={idx}
                          onClick={() => loadSimilarRecipe(similar.recipe_id || similar.id)}
                          style={{ padding: '16px', border: '1px solid rgba(26, 35, 50, 0.12)', backgroundColor: 'rgba(250, 248, 245, 0.5)', borderRadius: '8px', marginBottom: '12px', cursor: 'pointer', transition: 'all 0.2s', transform: 'translateY(0)' }}
                          onMouseEnter={(e) => {
                            e.currentTarget.style.backgroundColor = 'rgba(26, 35, 50, 0.04)';
                            e.currentTarget.style.transform = 'translateY(-2px)';
                            e.currentTarget.style.boxShadow = '0 4px 12px rgba(0,0,0,0.08)';
                          }}
                          onMouseLeave={(e) => {
                            e.currentTarget.style.backgroundColor = 'rgba(250, 248, 245, 0.5)';
                            e.currentTarget.style.transform = 'translateY(0)';
                            e.currentTarget.style.boxShadow = 'none';
                          }}
                        >
                          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                            <div style={{ flex: 1 }}>
                              <h4 style={{ fontWeight: 500, color: '#1a2332', marginBottom: '8px', margin: 0 }}>{similar.recipe_name || similar.name}</h4>
                              <p style={{ fontSize: '14px', color: '#3d4f5c', margin: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                {similar.ingredients?.slice(0, 3).join(', ')}
                              </p>
                            </div>
                            <div style={{ textAlign: 'right', marginLeft: '16px' }}>
                              <div style={{ fontSize: '14px', fontWeight: 600, color: '#8b7355' }}>
                                {Math.round((similar.similarity_score || similar.similarity || 0) * 100)}%
                              </div>
                              <div style={{ fontSize: '12px', color: '#3d4f5c' }}>match</div>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Floating Chat Button */}
      {recipe && (
        <>
          <button
            onClick={() => setChatOpen(!chatOpen)}
            style={{ position: 'fixed', bottom: '24px', right: '24px', width: '64px', height: '64px', backgroundColor: '#1a2332', color: 'white', borderRadius: '50%', border: 'none', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 50, boxShadow: '0 8px 32px rgba(0,0,0,0.12)', transition: 'all 0.2s' }}
            onMouseEnter={(e) => {
              e.currentTarget.style.transform = 'scale(1.05)';
              e.currentTarget.style.boxShadow = '0 12px 40px rgba(0,0,0,0.18)';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.transform = 'scale(1)';
              e.currentTarget.style.boxShadow = '0 8px 32px rgba(0,0,0,0.12)';
            }}
          >
            {chatOpen ? <X style={{ width: '24px', height: '24px' }} /> : <MessageCircle style={{ width: '24px', height: '24px' }} />}
          </button>

          {/* Chat Panel with shadow */}
          {chatOpen && (
            <div className="chat-panel" style={{ position: 'fixed', bottom: '96px', right: '24px', width: '450px', height: '500px', backgroundColor: '#faf9f5', border: '1px solid rgba(26, 35, 50, 0.12)', borderRadius: '16px', zIndex: 50, display: 'flex', flexDirection: 'column', boxShadow: '0 20px 60px rgba(0,0,0,0.15)' }} role="dialog" aria-label="Recipe chat assistant">
              <div style={{ padding: '16px', borderBottom: '1px solid rgba(26, 35, 50, 0.08)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div>
                    <h3 style={{ fontWeight: 600, color: '#1a2332', margin: 0 }}>Ask about this recipe</h3>
                    <p style={{ fontSize: '12px', color: '#3d4f5c', margin: '4px 0 0 0' }}>{recipe.recipe_name}</p>
                  </div>
                  <button
                    onClick={() => setChatOpen(false)}
                    style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#3d4f5c', padding: '4px' }}
                  >
                    <X style={{ width: '20px', height: '20px' }} />
                  </button>
                </div>
              </div>

              <div style={{ flex: 1, overflowY: 'auto', padding: '16px' }}>
                {chatMessages.length === 0 && (
                  <div style={{ textAlign: 'center', fontSize: '14px', color: '#3d4f5c', padding: '32px 0' }}>
                    <p style={{ margin: 0 }}>Ask anything about this recipe</p>
                    <p style={{ fontSize: '12px', margin: '8px 0 0 0' }}>e.g., "Can I substitute butter?"</p>
                    <p style={{ fontSize: '11px', margin: '8px 0 0 0', color: 'rgba(61, 79, 92, 0.6)' }}>Press Esc to close</p>
                  </div>
                )}
                {chatMessages.map((msg, i) => (
                  <div key={i} style={{ textAlign: msg.type === 'user' ? 'right' : 'left', marginBottom: '12px' }}>
                    <div 
                      style={{
                        display: 'inline-block',
                        padding: '10px 16px',
                        borderRadius: '8px',
                        fontSize: '14px',
                        maxWidth: '85%',
                        backgroundColor: msg.type === 'user' ? '#1a2332' : 'rgba(26, 35, 50, 0.06)',
                        color: msg.type === 'user' ? 'white' : '#1a2332',
                        lineHeight: 1.5
                      }}
                    >
                      {msg.text}
                    </div>
                  </div>
                ))}
                <div ref={chatMessagesEndRef} />
              </div>

              <div style={{ padding: '16px', borderTop: '1px solid rgba(26, 35, 50, 0.08)' }}>
                <div style={{ display: 'flex', gap: '8px' }}>
                  <input
                    type="text"
                    value={question}
                    onChange={(e) => setQuestion(e.target.value)}
                    onKeyPress={(e) => e.key === 'Enter' && askChatQuestion()}
                    placeholder="Type your question..."
                    disabled={askingQuestion}
                    style={{ flex: 1, padding: '10px 16px', border: '1px solid rgba(26, 35, 50, 0.15)', borderRadius: '8px', fontSize: '14px', outline: 'none', color: '#1a2332', backgroundColor: '#faf8f5' }}
                  />
                  <button
                    onClick={askChatQuestion}
                    disabled={!question.trim() || askingQuestion}
                    style={{ backgroundColor: '#1a2332', color: 'white', border: 'none', padding: '10px 16px', borderRadius: '8px', cursor: question.trim() && !askingQuestion ? 'pointer' : 'not-allowed', opacity: !question.trim() || askingQuestion ? 0.5 : 1 }}
                  >
                    {askingQuestion ? <Loader2 style={{ width: '16px', height: '16px', animation: 'spin 1s linear infinite' }} /> : <Send style={{ width: '16px', height: '16px' }} />}
                  </button>
                </div>
              </div>
            </div>
          )}
        </>
      )}

      <style>{`
        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
        
        @keyframes fadeIn {
          from { opacity: 0; }
          to { opacity: 1; }
        }
        
        @keyframes fadeInUp {
          from { 
            opacity: 0;
            transform: translateY(10px);
          }
          to { 
            opacity: 1;
            transform: translateY(0);
          }
        }
        
        @keyframes slideIn {
          from {
            opacity: 0;
            transform: translateX(-20px);
          }
          to {
            opacity: 1;
            transform: translateX(0);
          }
        }
        
        /* Mobile Responsive Styles */
        @media (max-width: 1024px) {
          /* Stack panels vertically on tablets */
          .main-layout {
            flex-direction: column !important;
            height: auto !important;
          }
          
          .left-panel {
            width: 100% !important;
            margin-bottom: 24px;
          }
          
          .right-panel {
            height: auto !important;
            min-height: 500px;
          }
        }
        
        @media (max-width: 768px) {
          /* Full mobile layout */
          .header-content {
            flex-direction: column !important;
            align-items: flex-start !important;
          }
          
          .stats-display {
            width: 100%;
            justify-content: flex-start !important;
          }
          
          .chat-panel {
            width: 100vw !important;
            height: 100vh !important;
            bottom: 0 !important;
            right: 0 !important;
            border-radius: 0 !important;
          }
          
          .nutrition-grid {
            grid-template-columns: repeat(2, 1fr) !important;
          }
        }
        
        /* Accessibility - Focus styles */
        button:focus-visible, 
        input:focus-visible,
        [tabindex="0"]:focus-visible {
          outline: 3px solid #1a2332;
          outline-offset: 2px;
        }
        
        /* Better scrollbar styling */
        ::-webkit-scrollbar {
          width: 8px;
          height: 8px;
        }
        
        ::-webkit-scrollbar-track {
          background: rgba(26, 35, 50, 0.05);
          border-radius: 4px;
        }
        
        ::-webkit-scrollbar-thumb {
          background: rgba(26, 35, 50, 0.2);
          border-radius: 4px;
        }
        
        ::-webkit-scrollbar-thumb:hover {
          background: rgba(26, 35, 50, 0.3);
        }
      `}</style>
    </div>
  );
}