    def analyze_sentiment(lyrics):
        # Vietnamese lullaby sentiment analysis
        words = lyrics.lower().split()
        positive_words = ['ngoan', 'yêu', 'ru', 'ngủ']
        score = sum(1 for word in words if word in positive_words) / len(words)
        return score
    
    result = analyze_sentiment("Ru con ngủ ngoan, mẹ yêu con")
    print(f"Sentiment: {result}")
    