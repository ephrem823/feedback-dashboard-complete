from textblob import TextBlob
import re


class FeedbackCategorizer:
    """
    Reads a feedback message and decides which of the four categories
    it belongs to: Bug, Feature Request, Complaint, or Praise.

    The approach is a two-step hybrid. First we count keyword matches —
    each category has its own word list. Then we run the message through
    TextBlob's sentiment analyzer and use the tone of the message to
    break ties or boost the right category when keywords alone aren't enough.
    """

    # Words that strongly suggest the customer found a technical problem.
    BUG_KEYWORDS = [
        "crash", "bug", "error", "broken", "doesn't work", "fail",
        "not working", "issue", "problem", "glitch", "freeze", "exception"
    ]

    # Words that suggest the customer wants something new added.
    FEATURE_REQUEST_KEYWORDS = [
        "feature", "add", "implement", "would like", "suggest", "request",
        "it would be great", "please add", "need", "could you", "wish"
    ]

    # Words that suggest the customer is unhappy with the experience.
    COMPLAINT_KEYWORDS = [
        "angry", "disappointed", "poor", "terrible", "awful", "bad",
        "frustrated", "unhappy", "complain", "annoyed", "slow", "expensive"
    ]

    # Words that suggest the customer is happy and wants to say so.
    PRAISE_KEYWORDS = [
        "great", "love", "excellent", "awesome", "amazing", "fantastic",
        "wonderful", "good", "appreciate", "thank", "impressed", "perfect"
    ]

    @staticmethod
    def categorize(message: str) -> str:
        """
        Takes a raw feedback message and returns the best-fit category.

        The process:
        1. Count how many keywords from each category appear in the message.
        2. Ask TextBlob how positive or negative the overall tone is.
        3. If the tone is strongly positive, nudge the Praise score up.
           If it's strongly negative, nudge the Complaint score up.
        4. Return whichever category scored highest.
        5. If nothing matched at all, default to Complaint — a safe fallback
           since unrecognized negative messages are more likely complaints.
        """
        message_lower = message.lower()

        bug_score = FeedbackCategorizer._score_keywords(message_lower, FeedbackCategorizer.BUG_KEYWORDS)
        feature_score = FeedbackCategorizer._score_keywords(message_lower, FeedbackCategorizer.FEATURE_REQUEST_KEYWORDS)
        complaint_score = FeedbackCategorizer._score_keywords(message_lower, FeedbackCategorizer.COMPLAINT_KEYWORDS)
        praise_score = FeedbackCategorizer._score_keywords(message_lower, FeedbackCategorizer.PRAISE_KEYWORDS)

        # TextBlob gives us a polarity score from -1.0 (very negative) to +1.0 (very positive).
        # We only apply a boost at the extremes — mild sentiment doesn't change anything.
        polarity = TextBlob(message).sentiment.polarity

        if polarity > 0.5:
            praise_score += 2
        elif polarity < -0.5:
            complaint_score += 2

        scores = {
            "Bug": bug_score,
            "Feature Request": feature_score,
            "Complaint": complaint_score,
            "Praise": praise_score,
        }

        # If the message was too vague or unusual to match anything, default to Complaint.
        if max(scores.values()) == 0:
            return "Complaint"

        return max(scores, key=scores.get)

    @staticmethod
    def _score_keywords(text: str, keywords: list) -> float:
        """
        Counts how many times any of the given keywords appear in the text.
        We use word boundaries so "add" doesn't accidentally match "address",
        and multi-word phrases like "would like" are matched as a whole unit.
        """
        score = 0
        for keyword in keywords:
            pattern = r'\b' + re.escape(keyword) + r'\b'
            score += len(re.findall(pattern, text))
        return score
