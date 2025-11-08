    def analyze_lullaby_pattern(lyrics):
        themes = extract_themes(lyrics)
        sentiment = analyze_sentiment(lyrics)
        return {
            'themes': themes,
            'sentiment_score': sentiment,
            'cultural_markers': identify_cultural_elements(lyrics)
        }
    
    # Example usage
    result = analyze_lullaby_pattern("Ru con ngủ ngoan, mẹ hát ru con...")
    print(f"Analysis: {result}")
    