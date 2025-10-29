import { GoogleGenerativeAI } from '@google/generative-ai';

const apiKey = process.env.VITE_GEMINI_API_KEY;
if (!apiKey) {
  console.error('VITE_GEMINI_API_KEY not set');
  process.exit(1);
}

const genAI = new GoogleGenerativeAI(apiKey);

console.log('📋 Checking available models...\n');

try {
  // Try to list models
  const response = await fetch(
    `https://generativelanguage.googleapis.com/v1beta/models?key=${apiKey}`
  );
  
  const data = await response.json();
  
  if (data.models) {
    console.log(`✅ Found ${data.models.length} models:\n`);
    
    // Filter for imagen models
    const imagenModels = data.models.filter(m => 
      m.name.toLowerCase().includes('imagen')
    );
    
    if (imagenModels.length > 0) {
      console.log('🎨 IMAGEN MODELS:');
      imagenModels.forEach(m => {
        console.log(`  - ${m.name}`);
        console.log(`    Supports: ${m.supportedGenerationMethods?.join(', ')}`);
      });
    } else {
      console.log('❌ NO IMAGEN MODELS FOUND in v1beta');
    }
    
    console.log('\n📝 All available models:');
    data.models.slice(0, 10).forEach(m => {
      console.log(`  - ${m.name} (${m.supportedGenerationMethods?.join(', ')})`);
    });
    
  } else {
    console.log('❌ No models returned');
    console.log('Response:', JSON.stringify(data, null, 2));
  }
} catch (error) {
  console.error('❌ Error:', error.message);
}
