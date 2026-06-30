from textblob import TextBlob
import re


class FeedbackCategorizer:
    """
    NLP-based feedback categorizer using TextBlob sentiment analysis
    and keyword matching for better accuracy.
    """

    # Keyword patterns for each category
    BUG_KEYWORDS = [
        "crash", "bug", "error", "broken", "doesn't work", "fail",
        "not working", "issue", "problem", "glitch", "freeze", "exception"
    ]
    
    FEATURE_REQUEST_KEYWORDS = [
        "feature", "add", "implement", "would like", "suggest", "request",
        "it would be great", "please add", "need", "could you", "wish"
    ]
    
    COMPLAINT_KEYWORDS = [
        "angry", "disappointed", "poor", "terrible", "awful", "bad",
        "frustrated", "unhappy", "complain", "annoyed", "slow", "expensive"
    ]
    
    PRAISE_KEYWORDS = [
        "great", "love", "excellent", "awesome", "amazing", "fantastic",
        "wonderful", "good", "appreciate", "thank", "impressed", "perfect"
    ]

    @staticmethod
    def categorize(message: str) -> str:
        """
        Categorize feedback using sentiment analysis and keyword matching.
        
        Args:
            message: The feedback message text
            
        Returns:
            Category: Bug, Feature Request, Complaint, or Praise
        """
        message_lower = message.lower()
        
        # Score each category
        bug_score = FeedbackCategorizer._score_keywords(
            message_lower, FeedbackCategorizer.BUG_KEYWORDS
        )
        feature_score = FeedbackCategorizer._score_keywords(
            message_lower, FeedbackCategorizer.FEATURE_REQUEST_KEYWORDS
        )
        complaint_score = FeedbackCategorizer._score_keywords(
            message_lower, FeedbackCategorizer.COMPLAINT_KEYWORDS
        )
        praise_score = FeedbackCategorizer._score_keywords(
            message_lower, FeedbackCategorizer.PRAISE_KEYWORDS
        )

        # Use sentiment analysis as additional signal
        blob = TextBlob(message)
        polarity = blob.sentiment.polarity
        
        # Boost praise if sentiment is very positive
        if polarity > 0.5:
            praise_score += 2
        # Boost complaint if sentiment is very negative
        elif polarity < -0.5:
            complaint_score += 2

        # Return category with highest score
        scores = {
            "Bug": bug_score,
            "Feature Request": feature_score,
            "Complaint": complaint_score,
            "Praise": praise_score,
        }
        
        return max(scores, key=scores.get)

    @staticmethod
    def _score_keywords(text: str, keywords: list) -> float:
        """Count keyword matches in text."""
        score = 0
        for keyword in keywords:
            # Use word boundaries for more accurate matching
            pattern = r'\b' + re.escape(keyword) + r'\b'
            matches = len(re.findall(pattern, text))
            score += matches
        return score
