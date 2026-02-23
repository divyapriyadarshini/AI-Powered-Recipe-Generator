import React from 'react';
import { ChefHat } from 'lucide-react';

export default function LandingPage({ onStart }) {
  const foodImages = [
    'https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=400&q=80',
    'https://images.unsplash.com/photo-1565299624946-b28f40a0ae38?w=400&q=80',
    'https://images.unsplash.com/photo-1567620905732-2d1ec7ab7445?w=400&q=80',
    'https://images.unsplash.com/photo-1540189549336-e6e99c3679fe?w=400&q=80',
    'https://images.unsplash.com/photo-1565958011703-44f9829ba187?w=400&q=80',
    'https://images.unsplash.com/photo-1563379926898-05f4575a45d8?w=400&q=80',
    'https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=400&q=80',
    'https://images.unsplash.com/photo-1559181567-c3190ca9959b?w=400&q=80',
    'https://images.unsplash.com/photo-1555939594-58d7cb561ad1?w=400&q=80',
    'https://images.unsplash.com/photo-1574071318508-1cdbab80d002?w=400&q=80',
    'https://images.unsplash.com/photo-1551782450-a2132b4ba21d?w=400&q=80',
    'https://images.unsplash.com/photo-1576402187878-974f70c890a5?w=400&q=80',
    'https://images.unsplash.com/photo-1567620832903-9fc6debc209f?w=400&q=80',
    'https://images.unsplash.com/photo-1455619452474-d2be8b1e70cd?w=400&q=80',
    'https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=400&q=80',
    'https://images.unsplash.com/photo-1547592180-85f173990554?w=400&q=80',
    'https://images.unsplash.com/photo-1476224203421-9ac39bcb3327?w=400&q=80',
    'https://images.unsplash.com/photo-1539136788836-5699e78bfc75?w=400&q=80',
    'https://images.unsplash.com/photo-1498837167922-ddd27525d352?w=400&q=80',
    'https://images.unsplash.com/photo-1585937421612-70a008356fbe?w=400&q=80',
    'https://images.unsplash.com/photo-1606787366850-de6330128bfc?w=400&q=80',
    'https://images.unsplash.com/photo-1484723091739-30a097e8f929?w=400&q=80',
    'https://images.unsplash.com/photo-1529042410759-befb1204b468?w=400&q=80',
    'https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?w=400&q=80',
  ];

  return (
    <div style={{ minHeight: '100vh', position: 'relative', display: 'flex', alignItems: 'center', justifyContent: 'center', overflow: 'hidden', backgroundColor: '#faf8f5', fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif' }}>
      {/* Animated food collage background */}
      <div style={{ position: 'absolute', inset: 0, display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gridTemplateRows: 'repeat(4, 1fr)', gap: 0, opacity: 0.6 }}>
        {foodImages.map((img, i) => (
          <div
            key={i}
            style={{
              backgroundImage: `url(${img})`,
              backgroundSize: 'cover',
              backgroundPosition: 'center',
              transition: 'transform 0.3s ease, opacity 0.3s ease',
              animation: `float 20s ease-in-out infinite`,
              animationDelay: `${i * 0.5}s`
            }}
            onMouseEnter={(e) => {
              e.target.style.transform = 'scale(1.05)';
              e.target.style.opacity = '0.8';
              e.target.style.zIndex = '10';
            }}
            onMouseLeave={(e) => {
              e.target.style.transform = 'scale(1)';
              e.target.style.opacity = '1';
              e.target.style.zIndex = '1';
            }}
          />
        ))}
      </div>

      {/* Overlay gradient - Darker */}
      <div 
        style={{
          position: 'absolute',
          inset: 0,
          zIndex: 10,
          background: 'radial-gradient(circle at center, rgba(250, 248, 245, 0.82) 0%, rgba(250, 248, 245, 0.90) 100%)'
        }}
      />

      {/* Content */}
      <div style={{ position: 'relative', zIndex: 20, textAlign: 'center', maxWidth: '64rem', padding: '0 2.5rem' }}>
        <div 
          style={{ 
            width: '80px', 
            height: '80px', 
            backgroundColor: '#1a2332', 
            borderRadius: '16px', 
            display: 'inline-flex', 
            alignItems: 'center', 
            justifyContent: 'center', 
            marginBottom: '32px',
            boxShadow: '0 10px 30px rgba(26, 35, 50, 0.2)' 
          }}
        >
          <ChefHat style={{ width: '40px', height: '40px', color: 'white' }} />
        </div>

        <h1 
          style={{ 
            fontSize: '4.5rem', 
            fontWeight: 700, 
            marginBottom: '20px', 
            lineHeight: 1.1, 
            color: '#1a2332', 
            letterSpacing: '-0.02em' 
          }}
        >
          Recipe Generator
        </h1>

        <p 
          style={{ 
            fontSize: '1.5rem', 
            marginBottom: '48px', 
            fontWeight: 400, 
            lineHeight: 1.6, 
            color: '#3d4f5c' 
          }}
        >
          Transform your ingredients into delicious recipes with AI-powered cooking assistance. Create, explore, and cook with confidence.
        </p>

        <button
          onClick={onStart}
          style={{
            display: 'inline-block',
            padding: '20px 56px',
            fontSize: '18px',
            fontWeight: 600,
            borderRadius: '12px',
            backgroundColor: '#1a2332',
            color: 'white',
            border: 'none',
            cursor: 'pointer',
            boxShadow: '0 10px 30px rgba(26, 35, 50, 0.3)',
            transition: 'all 0.2s ease'
          }}
          onMouseOver={(e) => {
            e.currentTarget.style.transform = 'translateY(-2px)';
            e.currentTarget.style.boxShadow = '0 15px 40px rgba(26, 35, 50, 0.4)';
          }}
          onMouseOut={(e) => {
            e.currentTarget.style.transform = 'translateY(0)';
            e.currentTarget.style.boxShadow = '0 10px 30px rgba(26, 35, 50, 0.3)';
          }}
        >
          Let's Get Cooking
        </button>

        {/* Features */}
        <div style={{ display: 'flex', gap: '40px', justifyContent: 'center', marginTop: '64px', flexWrap: 'wrap' }}>
          {[
            { icon: '🎯', title: 'Smart Matching', desc: 'AI finds the perfect recipe based on what you have' },
            { icon: '⚡', title: 'Instant Results', desc: 'Get multiple recipe options in seconds' },
            { icon: '💬', title: 'Ask Anything', desc: 'Chat with AI about substitutions and tips' }
          ].map((feature, i) => (
            <div key={i} style={{ textAlign: 'center', maxWidth: '200px' }}>
              <div 
                style={{ 
                  width: '48px', 
                  height: '48px', 
                  borderRadius: '12px', 
                  display: 'flex', 
                  alignItems: 'center', 
                  justifyContent: 'center', 
                  margin: '0 auto 16px', 
                  fontSize: '24px',
                  backgroundColor: 'rgba(26, 35, 50, 0.08)' 
                }}
              >
                {feature.icon}
              </div>
              <h3 style={{ fontSize: '16px', fontWeight: 600, marginBottom: '8px', color: '#1a2332' }}>
                {feature.title}
              </h3>
              <p style={{ fontSize: '14px', lineHeight: 1.6, margin: 0, color: '#3d4f5c' }}>
                {feature.desc}
              </p>
            </div>
          ))}
        </div>
      </div>

      <style>{`
        @keyframes float {
          0%, 100% { transform: translateY(0px) scale(1); }
          50% { transform: translateY(-10px) scale(1.02); }
        }
      `}</style>
    </div>
  );
}