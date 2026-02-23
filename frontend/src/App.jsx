import React, { useState } from 'react';
import LandingPage from './LandingPage';
import RecipeGenerator from './RecipeGenerator';

export default function App() {
  const [showApp, setShowApp] = useState(false);

  if (!showApp) {
    return <LandingPage onStart={() => setShowApp(true)} />;
  }

  return <RecipeGenerator />;
}